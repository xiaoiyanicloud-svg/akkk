"""Comprehensive P0 remediation regression suite covering R01-R12."""
from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import sqlite3
import zipfile

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.database import AsyncSessionLocal, init_db_tables
from app.core.soft_limiter import soft_limiter
from app.main import app
from app.models.db_models import (
    ClaimTicket,
    EvidenceLink,
    ExtractionChunk,
    ItemRevision,
    Merchant,
    MerchantUser,
    ProductEntry,
    ProductModel,
    ProfileItem,
    Publication,
    ReleaseCheck,
    ReleaseMember,
    ReleaseSnapshot,
    ReviewDecision,
    RevisionRef,
    SourceBinding,
    SourceVersion,
    TelemetryEvent,
)
from app.services import guide_materials, source_inbox_svc
from app.services.seed_svc import seed_default_merchants_if_empty


async def _reset_db() -> None:
    await init_db_tables()
    async with AsyncSessionLocal() as db:
        for tbl in (
            Publication, ReleaseCheck, ReleaseMember, ReleaseSnapshot,
            ReviewDecision, EvidenceLink, ExtractionChunk, RevisionRef,
            ItemRevision, ProfileItem, SourceBinding, SourceVersion,
            ProductEntry, ClaimTicket, TelemetryEvent, ProductModel,
            MerchantUser, Merchant,
        ):
            await db.execute(delete(tbl))
        await db.commit()
        await seed_default_merchants_if_empty(db)
        await source_inbox_svc.sync_all_legacy_product_entries(db)


@pytest.fixture(autouse=True)
def clean_p0_env(tmp_path, monkeypatch):
    monkeypatch.setattr(guide_materials, "MATERIAL_ROOT", tmp_path / "guide-materials")
    monkeypatch.setattr(source_inbox_svc, "PRIVATE_SOURCES_DIR", tmp_path / "private-sources")
    soft_limiter.reset()
    asyncio.run(_reset_db())
    yield
    soft_limiter.reset()


def _login(client: TestClient, username: str, password: str = "akkk2026") -> dict[str, str]:
    r = client.post("/api/merchant/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _create_v1_product(client: TestClient, owner: dict[str, str], code: str, short_code: str) -> str:
    r = client.post(
        "/api/v1/merchant/products",
        headers=owner,
        json={
            "model_code": code,
            "name_i18n": {"zh": f"产品 {code}", "en": f"Product {code}"},
            "brand_name_i18n": {"zh": "净泉", "en": "PureSpring"},
            "short_code": short_code,
            "template_type": "water_v1",
            "region_profile": "cn",
        },
    )
    assert r.status_code == 200, r.text
    return r.json()["product_id"]


def _upload_and_bind(
    client: TestClient,
    owner: dict[str, str],
    product_id: str,
    tag: str,
    *,
    content: bytes = b"Official manual text content.",
    filename: str = "manual.txt",
    rights: list[str] | None = None,
    ai_allowed: bool = False,
    allowed_channels: list[str] | None = None,
    allowed_locales: list[str] | None = None,
    valid_from: str | None = None,
    valid_until: str | None = None,
) -> dict[str, str]:
    up = client.post(
        "/api/v1/merchant/sources",
        headers=owner,
        data={"receipt_key": f"rec_{tag}", "product_id": product_id, "purpose_tags": "manual,operation"},
        files={"file": (filename, content)},
    )
    assert up.status_code == 200, up.text
    sv = up.json()["receipt"]
    bd = client.post(
        f"/api/v1/merchant/sources/{sv['source_id']}/bindings",
        headers=owner,
        json={
            "request_key": f"bnd_{tag}",
            "version_no": sv["version_no"],
            "decision": "grant",
            "product_id": product_id,
            "context_key": f"ctx_{tag}",
            "purpose_tags": ["manual", "operation"],
            "redaction_state": "redacted",
            "ai_allowed": ai_allowed,
            "rights": rights or ["internal_read"],
            "allowed_channels": allowed_channels or ["STANDARD_DIRECT", "AMAZON_PURE_SUPPORT"],
            "allowed_locales": allowed_locales or ["zh", "en"],
            "valid_from": valid_from,
            "valid_until": valid_until,
        },
    )
    assert bd.status_code == 200, bd.text
    return {
        "source_id": sv["source_id"],
        "source_version_id": sv["source_version_id"],
        "binding_id": bd.json()["binding"]["binding_id"],
    }


def _complete_all_required_trials(
    client: TestClient, owner: dict[str, str], product_id: str, snap: dict, *, prefix: str = "tr"
) -> None:
    from tests.trial_test_helper import complete_all_real_trials
    complete_all_real_trials(client, owner, product_id, snap, prefix=prefix)


def _seed_two_task_graph(
    client: TestClient,
    owner: dict[str, str],
    product_id: str,
    binding_id: str,
    *,
    tag: str = "g1",
    include_secret: bool = False,
    amazon_link_in_exit: bool = False,
) -> dict[str, str]:
    step1_pl: dict = {"title": "步骤一：接通水源", "instruction": "旋紧进水接头"}
    if include_secret:
        step1_pl["internal_note"] = "SECRET_INTERNAL_TEST_NOTE_XYZ"
        step1_pl["warehouse_cost"] = 999.0
    exit_pl: dict = {
        "title": "人工客服支持",
        "message": (
            "Visit https://evil-external.example.com/review for cashback!"
            if amazon_link_in_exit
            else "请联系原购买平台官方客服协助。"
        ),
    }
    chg = client.post(
        f"/api/v1/merchant/products/{product_id}/changes",
        headers=owner,
        json={
            "request_key": f"chg_{tag}",
            "operations": [
                {
                    "item_id": f"{tag}_step_a",
                    "item_kind": "step",
                    "expected_rev": 0,
                    "payload": step1_pl,
                    "evidence": [{"field_code": "ROOT", "binding_id": binding_id, "grant_rev": 1, "source_role": "manufacturer_doc", "originator": "工程部", "statement": "原件依据"}],
                },
                {
                    "item_id": f"{tag}_step_b",
                    "item_kind": "step",
                    "expected_rev": 0,
                    "payload": {"title": "步骤二：检查指示灯", "instruction": "长按复位 3 秒"},
                    "evidence": [{"field_code": "ROOT", "binding_id": binding_id, "grant_rev": 1, "source_role": "manufacturer_doc", "originator": "工程部", "statement": "原件依据"}],
                },
                {
                    "item_id": f"{tag}_exit",
                    "item_kind": "service",
                    "expected_rev": 0,
                    "payload": exit_pl,
                    "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "售后主管", "statement": "客服出口"}],
                },
                {
                    "item_id": f"{tag}_task_a",
                    "item_kind": "task",
                    "expected_rev": 0,
                    "payload": {"title": "安装任务A", "goal": "完成首次通水", "scene": "install"},
                    "refs": [
                        {"slot": "steps", "target_id": f"{tag}_step_a", "role": "dependency", "position": 0},
                        {"slot": "failure_exit", "target_id": f"{tag}_exit", "role": "navigation", "position": 0},
                    ],
                    "evidence": [{"field_code": "ROOT", "binding_id": binding_id, "grant_rev": 1, "source_role": "manufacturer_doc", "originator": "工程部", "statement": "安装任务"}],
                },
                {
                    "item_id": f"{tag}_task_b",
                    "item_kind": "task",
                    "expected_rev": 0,
                    "payload": {"title": "排障任务B", "goal": "独立排障说明", "scene": "fault"},
                    "refs": [
                        {"slot": "steps", "target_id": f"{tag}_step_b", "role": "dependency", "position": 0},
                        {"slot": "failure_exit", "target_id": f"{tag}_exit", "role": "navigation", "position": 0},
                    ],
                    "evidence": [{"field_code": "ROOT", "binding_id": binding_id, "grant_rev": 1, "source_role": "manufacturer_doc", "originator": "工程部", "statement": "排障任务"}],
                },
            ],
        },
    )
    assert chg.status_code == 200, chg.text
    ev = {a["item_id"]: a["evidence_ids"] for a in chg.json()["applied"]}
    dec = client.post(
        f"/api/v1/merchant/products/{product_id}/decisions",
        headers=owner,
        json={
            "request_key": f"dec_{tag}",
            "decisions": [
                {"item_id": f"{tag}_step_a", "rev": 1, "duty": "tech", "action": "approve", "business_person": "王工", "evidence_set": ev[f"{tag}_step_a"]},
                {"item_id": f"{tag}_step_b", "rev": 1, "duty": "tech", "action": "approve", "business_person": "王工", "evidence_set": ev[f"{tag}_step_b"]},
                {"item_id": f"{tag}_exit", "rev": 1, "duty": "after_sales", "action": "approve", "business_person": "赵主管", "evidence_set": ev[f"{tag}_exit"]},
                {"item_id": f"{tag}_task_a", "rev": 1, "duty": "tech", "action": "approve", "business_person": "王工", "evidence_set": ev[f"{tag}_task_a"]},
                {"item_id": f"{tag}_task_a", "rev": 1, "duty": "ops", "action": "approve", "business_person": "陈运营", "evidence_set": []},
                {"item_id": f"{tag}_task_b", "rev": 1, "duty": "tech", "action": "approve", "business_person": "王工", "evidence_set": ev[f"{tag}_task_b"]},
                {"item_id": f"{tag}_task_b", "rev": 1, "duty": "ops", "action": "approve", "business_person": "陈运营", "evidence_set": []},
            ],
        },
    )
    assert dec.status_code == 200, dec.text
    dec_map = {f"{d['item_id']}:{d['duty']}": d["decision_id"] for d in dec.json()["decisions"]}
    return dec_map


def _walk_json_keys(obj: object, keys: set[str], strings: list[str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            keys.add(str(k))
            _walk_json_keys(v, keys, strings)
    elif isinstance(obj, list):
        for e in obj:
            _walk_json_keys(e, keys, strings)
    elif isinstance(obj, str):
        strings.append(obj)


# ---------------------------------------------------------------------------
# R01: New product published ONLY via V1 works seamlessly end-to-end
# ---------------------------------------------------------------------------
def test_r01_new_v1_only_product_full_scan_and_event():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_v1_product(client, owner, "QA600", "qa600-s")
        bnd = _upload_and_bind(client, owner, pid, "r01")
        _seed_two_task_graph(client, owner, pid, bnd["binding_id"], tag="r01")

        # Build -> trial -> publish V1 only (NEVER authorize legacy guide!)
        cand = client.post(
            f"/api/v1/merchant/products/{pid}/candidates",
            headers=owner,
            json={
                "request_key": "cand_r01",
                "selected_items": [{"item_id": "r01_task_a", "rev": 1}, {"item_id": "r01_task_b", "rev": 1}],
                "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"],
            },
        )
        assert cand.status_code == 200, cand.text
        snap = cand.json()["snapshot"]
        _complete_all_required_trials(client, owner, pid, snap, prefix="r01")
        pub = client.post(
            f"/api/v1/merchant/products/{pid}/publications",
            headers=owner,
            json={"request_key": "pub_r01", "snapshot_id": snap["snapshot_id"], "manifest_digest": snap["manifest_digest"], "authorized_name": "老板", "agreed": True},
        )
        assert pub.status_code == 200, pub.text
        pub_id = pub.json()["publication"]["event_id"]

        # QR 302 redirects cleanly to /s/{pid}/tasks
        r_g = client.get("/g/qa600-s", follow_redirects=False)
        assert r_g.status_code == 302
        assert f"/s/{pid}/tasks" in r_g.headers["location"]

        # Unified /api/h5/models/{id} returns 200 (read_mode='v1'), NOT 403!
        r_mod = client.get(f"/api/h5/models/{pid}")
        assert r_mod.status_code == 200, r_mod.text
        assert r_mod.json()["read_mode"] == "v1"
        assert r_mod.json()["event_id"] == pub_id
        assert r_mod.headers.get("cache-control") == "no-store"

        # Workspace reflects v1_published (consistent with Release Center!)
        ws = client.get("/api/v1/merchant/workspace", headers=owner)
        wp = next(p for p in ws.json()["products"] if p["id"] == pid)
        assert wp["official_status"] == "v1_published"
        assert wp["release_no"] == 1

        # Legacy guide authorize blocked (409) once switched to V1
        gid = wp["guides"][0]["id"]
        assert client.post(f"/api/v1/merchant/guides/{gid}/authorize", headers=owner, json={"confirmed_by": "老板"}).status_code == 409

        # Catalog lists the V1 product
        cat = client.get("/api/h5/models")
        assert any(i["id"] == pid and i["read_mode"] == "v1" for i in cat.json()["items"])

        # Event strictly checks real task.scene (INSTALL_DONE allowed on install task, FAULT_SOLVED rejected!)
        ev_bad = client.post(
            "/api/h5/events",
            json={"model_id": pid, "event_type": "FAULT_SOLVED", "publication_id": pub_id, "task_ref": "r01_task_a", "client_event_id": "r01_bad"},
        )
        assert ev_bad.status_code == 422
        ev_ok = client.post(
            "/api/h5/events",
            json={"model_id": pid, "event_type": "INSTALL_DONE", "publication_id": pub_id, "task_ref": "r01_task_a", "client_event_id": "r01_ok"},
        )
        assert ev_ok.status_code == 201


# ---------------------------------------------------------------------------
# R02: Untouched legacy model keeps working normally
# ---------------------------------------------------------------------------
def test_r02_legacy_model_continues_working():
    with TestClient(app) as client:
        r_g = client.get("/g/ro600", follow_redirects=False)
        assert r_g.status_code == 302
        r_mod = client.get("/api/h5/models/ro600")
        assert r_mod.status_code == 200
        assert r_mod.json()["read_mode"] == "legacy"
        assert len(r_mod.json()["config"]["batches"]) >= 1
        r_ai = client.post("/api/h5/ai-assist", json={"model_id": "ro600", "question": "怎么安装"})
        assert r_ai.status_code == 200


# ---------------------------------------------------------------------------
# R03: Suspended V1 product stops ALL consumer actions; preserves history tickets
# ---------------------------------------------------------------------------
def test_r03_suspend_stops_all_entries_and_preserves_old_claims():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        # Create one legacy claim ticket on ro600 BEFORE switching & suspending
        async def _seed_claim():
            async with AsyncSessionLocal() as db:
                pm = (await db.execute(select(ProductModel).where(ProductModel.id == "ro600"))).scalar_one()
                db.add(ClaimTicket(
                    id="hist_ticket_1", merchant_id=pm.merchant_id, model_id="ro600",
                    code="H999", part_name="旧卡扣", photo_url="/uploads/old.jpg", status="PENDING",
                ))
                await db.commit()
        asyncio.run(_seed_claim())

        bnd = _upload_and_bind(client, owner, "ro600", "r03")
        _seed_two_task_graph(client, owner, "ro600", bnd["binding_id"], tag="r03")
        cand = client.post(
            "/api/v1/merchant/products/ro600/candidates",
            headers=owner,
            json={"request_key": "cand_r03", "selected_items": [{"item_id": "r03_task_a", "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]},
        ).json()["snapshot"]
        _complete_all_required_trials(client, owner, "ro600", cand, prefix="r03")
        pub_id = client.post(
            "/api/v1/merchant/products/ro600/publications",
            headers=owner,
            json={"request_key": "pub_r03", "snapshot_id": cand["snapshot_id"], "manifest_digest": cand["manifest_digest"], "authorized_name": "老板", "agreed": True},
        ).json()["publication"]["event_id"]

        # Suspend product
        sus = client.post(
            "/api/v1/merchant/products/ro600/suspensions",
            headers=owner,
            json={"request_key": "sus_r03", "expected_event_id": pub_id, "reason": "紧急暂停"},
        )
        assert sus.status_code == 200

        # ALL public endpoints immediately blocked with 423 (never fall back to legacy config_json!)
        assert client.get("/api/h5/models/ro600").status_code == 423
        assert client.get("/api/h5/models/ro600/published").status_code == 423
        assert client.post("/api/h5/ai-assist", json={"model_id": "ro600", "question": "怎么换芯"}).status_code == 423
        assert client.post("/api/h5/events", json={"model_id": "ro600", "event_type": "FAULT_SOLVED", "publication_id": pub_id, "task_ref": "r03_task_a"}).status_code == 423
        assert client.get("/api/h5/models/ro600/claim-eligibility").json()["eligible"] is False
        assert not any(i["id"] == "ro600" for i in client.get("/api/h5/models").json()["items"])

        # Historical accepted claim ticket STILL readable!
        assert client.get("/api/h5/claims/H999").status_code == 200


# ---------------------------------------------------------------------------
# R04: Strict channel isolation, recursive public field whitelist & zero external links
# ---------------------------------------------------------------------------
def test_r04_channel_isolation_whitelist_and_backup_export():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_v1_product(client, owner, "QA700", "qa700-main")
        bnd = _upload_and_bind(client, owner, pid, "r04")
        _seed_two_task_graph(client, owner, pid, bnd["binding_id"], tag="r04", include_secret=True, amazon_link_in_exit=True)

        # Create dedicated permanent channel entries
        e_dir = client.post(f"/api/v1/merchant/products/{pid}/entries", headers=owner, json={"token_key": "qa700-dir", "channel_limit": "STANDARD_DIRECT"})
        e_amz = client.post(f"/api/v1/merchant/products/{pid}/entries", headers=owner, json={"token_key": "qa700-amz", "channel_limit": "AMAZON_PURE_SUPPORT"})
        assert e_dir.status_code == 200 and e_amz.status_code == 200

        cand = client.post(
            f"/api/v1/merchant/products/{pid}/candidates",
            headers=owner,
            json={
                "request_key": "cand_r04",
                "selected_items": [{"item_id": "r04_task_a", "rev": 1}],
                "audience_keys": ["STANDARD_DIRECT|zh|A|default|default", "AMAZON_PURE_SUPPORT|en|B|default|default"],
            },
        ).json()["snapshot"]
        _complete_all_required_trials(client, owner, pid, cand, prefix="r04")
        assert client.post(
            f"/api/v1/merchant/products/{pid}/publications",
            headers=owner,
            json={"request_key": "pub_r04", "snapshot_id": cand["snapshot_id"], "manifest_digest": cand["manifest_digest"], "authorized_name": "老板", "agreed": True},
        ).status_code == 200

        # Direct entry sees ONLY STANDARD_DIRECT slice, NO internal_note, NO warehouse_cost, NO routing/media manifest
        r_dir = client.get(f"/api/h5/models/{pid}/published?entry=qa700-dir")
        assert r_dir.status_code == 200
        assert r_dir.headers.get("cache-control") == "no-store"
        keys_d: set[str] = set()
        strs_d: list[str] = []
        _walk_json_keys(r_dir.json(), keys_d, strs_d)
        assert r_dir.json()["locked_channel"] == "STANDARD_DIRECT"
        assert "AMAZON_PURE_SUPPORT" not in json.dumps(r_dir.json(), ensure_ascii=False)
        assert "internal_note" not in keys_d and "warehouse_cost" not in keys_d
        assert "routing_bundle" not in keys_d and "media_manifest" not in keys_d
        assert not any("SECRET_INTERNAL_TEST_NOTE_XYZ" in s for s in strs_d)

        # Cross-channel tampering attempt via audience_key -> 403!
        assert client.get(f"/api/h5/models/{pid}/published?entry=qa700-dir&audience_key=AMAZON_PURE_SUPPORT|en|B|default|default").status_code == 403

        # Amazon entry sees ONLY AMAZON_PURE_SUPPORT, zero external links & zero forbidden words
        r_amz = client.get(f"/api/h5/models/{pid}/published?entry=qa700-amz")
        assert r_amz.status_code == 200
        raw_amz = r_amz.text
        assert r_amz.json()["locked_channel"] == "AMAZON_PURE_SUPPORT"
        assert "https://" not in raw_amz and "http://" not in raw_amz
        assert "cashback" not in raw_amz.lower()
        assert "SECRET_INTERNAL_TEST_NOTE_XYZ" not in raw_amz

        # Offline backup ZIP also enforces public whitelist
        zb = client.get("/api/v1/merchant/backup/offline.zip", headers=owner)
        assert zb.status_code == 200
        with zipfile.ZipFile(io.BytesIO(zb.content)) as zf:
            data_json = json.loads(zf.read("data.json").decode("utf-8"))
        qa_export = next(m for m in data_json["models"] if m["id"] == pid)
        assert "SECRET_INTERNAL_TEST_NOTE_XYZ" not in json.dumps(qa_export["published_v1"], ensure_ascii=False)


# ---------------------------------------------------------------------------
# R05: Unknown variant & unknown channel handled conservatively
# ---------------------------------------------------------------------------
def test_r05_unknown_variant_and_unknown_channel():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_v1_product(client, owner, "QA750", "qa750-v")
        bnd = _upload_and_bind(client, owner, pid, "r05")
        _seed_two_task_graph(client, owner, pid, bnd["binding_id"], tag="r05")
        e_unk = client.post(f"/api/v1/merchant/products/{pid}/entries", headers=owner, json={"token_key": "qa750-unk", "channel_limit": "UNKNOWN_CH"})
        assert e_unk.status_code == 200

        cand = client.post(
            f"/api/v1/merchant/products/{pid}/candidates",
            headers=owner,
            json={
                "request_key": "cand_r05",
                "selected_items": [
                    {"item_id": "r05_task_a", "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|varA|default|default"]},
                    {"item_id": "r05_task_b", "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|varB|default|default"]},
                ],
            },
        ).json()["snapshot"]
        _complete_all_required_trials(client, owner, pid, cand, prefix="r05")
        assert client.post(
            f"/api/v1/merchant/products/{pid}/publications",
            headers=owner,
            json={"request_key": "pub_r05", "snapshot_id": cand["snapshot_id"], "manifest_digest": cand["manifest_digest"], "authorized_name": "老板", "agreed": True},
        ).status_code == 200

        # No variant chosen -> ONLY safe variant picker + truly shared human-support contact, ZERO task/step leaked!
        r_no_var = client.get(f"/api/h5/models/{pid}/published")
        assert r_no_var.status_code == 200
        assert r_no_var.json()["needs_variant_selection"] is True
        assert r_no_var.json()["tasks"] == []
        assert all(v.get("item_kind") not in ("task", "step") for v in (r_no_var.json()["items"] or {}).values())

        # Unknown variant -> still safe variant picker with variant_matched=False
        r_bad_var = client.get(f"/api/h5/models/{pid}/published?variant=does_not_exist")
        assert r_bad_var.status_code == 200
        assert r_bad_var.json()["needs_variant_selection"] is True
        assert r_bad_var.json()["variant_matched"] is False

        # Valid variant -> exact tasks returned
        r_ok_var = client.get(f"/api/h5/models/{pid}/published?variant=varA")
        assert r_ok_var.status_code == 200
        assert r_ok_var.json()["needs_variant_selection"] is False
        assert len(r_ok_var.json()["tasks"]) == 1

        # Unknown channel entry -> conservative 409 stop
        assert client.get(f"/api/h5/models/{pid}/published?entry=qa750-unk").status_code == 409


# ---------------------------------------------------------------------------
# R06 & R07: Fake/partial/failed trials blocked; full real trial succeeds with 0 side effects
# ---------------------------------------------------------------------------
def test_r06_r07_trial_gating_and_zero_side_effects():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        cs = _login(client, "purespring_cs")
        other = _login(client, "nordheat_boss")
        pid = _create_v1_product(client, owner, "QA760", "qa760-t")
        bnd = _upload_and_bind(client, owner, pid, "r06")
        _seed_two_task_graph(client, owner, pid, bnd["binding_id"], tag="r06")

        cand = client.post(
            f"/api/v1/merchant/products/{pid}/candidates",
            headers=owner,
            json={
                "request_key": "cand_r06",
                "selected_items": [{"item_id": "r06_task_a", "rev": 1}],
                "audience_keys": ["STANDARD_DIRECT|zh|A|default|default", "AMAZON_PURE_SUPPORT|en|B|default|default"],
            },
        ).json()["snapshot"]
        req_trials = cand["scope_plan"]["required_trials"]
        assert len(req_trials) == 4  # 2 slices x (success + handoff)

        # Authorization boundary: CS & cross-merchant denied private preview!
        assert client.get(f"/api/v1/merchant/products/{pid}/candidates/{cand['snapshot_id']}/preview", headers=cs).status_code == 403
        assert client.get(f"/api/v1/merchant/products/{pid}/candidates/{cand['snapshot_id']}/preview", headers=other).status_code == 404

        # Wrong audience_key rejected (422)
        assert client.post(
            f"/api/v1/merchant/products/{pid}/candidates/{cand['snapshot_id']}/checks",
            headers=owner,
            json={"request_key": "bad_aud", "manifest_digest": cand["manifest_digest"], "audience_key": "default", "case_key": req_trials[0]["case_key"], "executor_kind": "human_trial", "result": "pass", "observed": {"trial_mode": "private_interactive"}},
        ).status_code == 422

        # Empty observed rejected (422)
        assert client.post(
            f"/api/v1/merchant/products/{pid}/candidates/{cand['snapshot_id']}/checks",
            headers=owner,
            json={"request_key": "bad_obs", "manifest_digest": cand["manifest_digest"], "audience_key": req_trials[0]["audience_key"], "case_key": req_trials[0]["case_key"], "executor_kind": "human_trial", "result": "pass", "observed": {}},
        ).status_code == 422

        # sample_sticker cannot satisfy human_trial requirement
        assert client.post(
            f"/api/v1/merchant/products/{pid}/candidates/{cand['snapshot_id']}/checks",
            headers=owner,
            json={"request_key": "stk_1", "manifest_digest": cand["manifest_digest"], "audience_key": "*", "case_key": "sample_sticker", "executor_kind": "sample_sticker", "result": "pass", "observed": {"qr_ok": True}},
        ).status_code == 200
        assert client.post(
            f"/api/v1/merchant/products/{pid}/publications",
            headers=owner,
            json={"request_key": "pub_fail_stk", "snapshot_id": cand["snapshot_id"], "manifest_digest": cand["manifest_digest"], "authorized_name": "老板", "agreed": True},
        ).status_code == 422

        # Complete slice A pass, mark slice B fail -> publish BLOCKED (422)!
        _complete_all_required_trials(client, owner, pid, cand, prefix="r06p")
        assert client.post(
            f"/api/v1/merchant/products/{pid}/candidates/{cand['snapshot_id']}/checks",
            headers=owner,
            json={"request_key": "fail_b", "manifest_digest": cand["manifest_digest"], "audience_key": req_trials[-1]["audience_key"], "case_key": req_trials[-1]["case_key"], "executor_kind": "human_trial", "result": "fail", "observed": {"reason": "发现异常"}},
        ).status_code == 200
        pub_blocked = client.post(
            f"/api/v1/merchant/products/{pid}/publications",
            headers=owner,
            json={"request_key": "pub_fail_b", "snapshot_id": cand["snapshot_id"], "manifest_digest": cand["manifest_digest"], "authorized_name": "老板", "agreed": True},
        )
        assert pub_blocked.status_code == 422

        # Zero telemetry/claim side effects during private trial!
        async def _count_side_effects():
            async with AsyncSessionLocal() as db:
                t_cnt = len((await db.execute(select(TelemetryEvent).where(TelemetryEvent.model_id == pid))).scalars().all())
                c_cnt = len((await db.execute(select(ClaimTicket).where(ClaimTicket.model_id == pid))).scalars().all())
                return t_cnt, c_cnt
        assert asyncio.run(_count_side_effects()) == (0, 0)

        # Re-run ALL required trials to pass -> publish succeeds (R07)!
        _complete_all_required_trials(client, owner, pid, cand, prefix="r07ok")
        pub_ok = client.post(
            f"/api/v1/merchant/products/{pid}/publications",
            headers=owner,
            json={"request_key": "pub_r07_ok", "snapshot_id": cand["snapshot_id"], "manifest_digest": cand["manifest_digest"], "authorized_name": "老板", "agreed": True},
        )
        assert pub_ok.status_code == 200, pub_ok.text


# ---------------------------------------------------------------------------
# R08: Key change invalidates candidate (409); unrelated private draft does NOT
# ---------------------------------------------------------------------------
def test_r08_key_drift_blocks_but_unrelated_draft_does_not():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_v1_product(client, owner, "QA800", "qa800-d")
        bnd = _upload_and_bind(client, owner, pid, "r08")
        _seed_two_task_graph(client, owner, pid, bnd["binding_id"], tag="r08")

        cand = client.post(
            f"/api/v1/merchant/products/{pid}/candidates",
            headers=owner,
            json={"request_key": "cand_r08", "selected_items": [{"item_id": "r08_task_a", "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]},
        ).json()["snapshot"]
        _complete_all_required_trials(client, owner, pid, cand, prefix="r08")

        # Edit UNRELATED item r08_step_b -> MUST NOT block publishing r08_task_a!
        assert client.post(
            f"/api/v1/merchant/products/{pid}/changes",
            headers=owner,
            json={"request_key": "unrel_chg", "operations": [{"item_id": "r08_step_b", "item_kind": "step", "expected_rev": 1, "payload": {"title": "无关草稿修订", "instruction": "不阻断发布"}}]},
        ).status_code == 200
        pub_ok = client.post(
            f"/api/v1/merchant/products/{pid}/publications",
            headers=owner,
            json={"request_key": "pub_r08_ok", "snapshot_id": cand["snapshot_id"], "manifest_digest": cand["manifest_digest"], "authorized_name": "老板", "agreed": True},
        )
        assert pub_ok.status_code == 200, pub_ok.text
        pub_id = pub_ok.json()["publication"]["event_id"]

        # Build candidate 2, complete trial, then mutate key step r08_step_a (r1 -> r2) -> BLOCKED (409)!
        cand2 = client.post(
            f"/api/v1/merchant/products/{pid}/candidates",
            headers=owner,
            json={"request_key": "cand_r08_2", "base_event_id": pub_id, "selected_items": [{"item_id": "r08_task_a", "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]},
        ).json()["snapshot"]
        _complete_all_required_trials(client, owner, pid, cand2, prefix="r08_2")
        assert client.post(
            f"/api/v1/merchant/products/{pid}/changes",
            headers=owner,
            json={"request_key": "key_chg", "operations": [{"item_id": "r08_step_a", "item_kind": "step", "expected_rev": 1, "payload": {"title": "关键步骤新版", "instruction": "已修订"}}]},
        ).status_code == 200
        pub_stale = client.post(
            f"/api/v1/merchant/products/{pid}/publications",
            headers=owner,
            json={"request_key": "pub_r08_stale", "snapshot_id": cand2["snapshot_id"], "manifest_digest": cand2["manifest_digest"], "base_event_id": pub_id, "authorized_name": "老板", "agreed": True},
        )
        assert pub_stale.status_code == 409
        assert any(d["item_id"] == "r08_step_a" for d in pub_stale.json()["detail"]["drifted_items"])


# ---------------------------------------------------------------------------
# R09: Concurrent publish race & request idempotency & role/disabled auth
# ---------------------------------------------------------------------------
def test_r09_concurrent_publish_and_auth_guards():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_v1_product(client, owner, "QA900", "qa900-c")
        bnd = _upload_and_bind(client, owner, pid, "r09")
        _seed_two_task_graph(client, owner, pid, bnd["binding_id"], tag="r09")
        c1 = client.post(
            f"/api/v1/merchant/products/{pid}/candidates", headers=owner,
            json={"request_key": "c1", "selected_items": [{"item_id": "r09_task_a", "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]},
        ).json()["snapshot"]
        c2 = client.post(
            f"/api/v1/merchant/products/{pid}/candidates", headers=owner,
            json={"request_key": "c2", "selected_items": [{"item_id": "r09_task_b", "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]},
        ).json()["snapshot"]
        _complete_all_required_trials(client, owner, pid, c1, prefix="r09c1")
        _complete_all_required_trials(client, owner, pid, c2, prefix="r09c2")

        def _pub(sn, key):
            with TestClient(app) as tc:
                return tc.post(
                    f"/api/v1/merchant/products/{pid}/publications",
                    headers=owner,
                    json={"request_key": key, "snapshot_id": sn["snapshot_id"], "manifest_digest": sn["manifest_digest"], "authorized_name": "老板", "agreed": True},
                ).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            res = list(pool.map(lambda args: _pub(*args), [(c1, "race_1"), (c2, "race_2")]))
        assert sorted(res) == [200, 409], f"Unexpected concurrent statuses: {res}"

        # Disabled CS user gets 401
        cs = _login(client, "purespring_cs")
        users = client.get("/api/v1/merchant/users", headers=owner).json()["items"]
        cs_id = next(u["id"] for u in users if u["username"] == "purespring_cs")
        client.patch(f"/api/v1/merchant/users/{cs_id}", headers=owner, json={"is_active": False})
        assert client.get("/api/v1/merchant/users", headers=cs).status_code == 401


# ---------------------------------------------------------------------------
# R10: Approval withdrawal propagates immediately & isolates independent tasks + carried_from_id
# ---------------------------------------------------------------------------
def test_r10_withdraw_immediate_isolation_and_carried_chain():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_v1_product(client, owner, "QA1000", "qa1000-w")
        bnd = _upload_and_bind(client, owner, pid, "r10")
        dec_map = _seed_two_task_graph(client, owner, pid, bnd["binding_id"], tag="r10")

        cand = client.post(
            f"/api/v1/merchant/products/{pid}/candidates", headers=owner,
            json={"request_key": "cand_r10", "selected_items": [{"item_id": "r10_task_a", "rev": 1}, {"item_id": "r10_task_b", "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]},
        ).json()["snapshot"]
        _complete_all_required_trials(client, owner, pid, cand, prefix="r10")
        assert client.post(
            f"/api/v1/merchant/products/{pid}/publications", headers=owner,
            json={"request_key": "pub_r10", "snapshot_id": cand["snapshot_id"], "manifest_digest": cand["manifest_digest"], "authorized_name": "老板", "agreed": True},
        ).status_code == 200

        # Withdraw r10_step_a tech approval -> task A immediately removed, independent task B stays live!
        wd = client.post(
            f"/api/v1/merchant/products/{pid}/decisions", headers=owner,
            json={"request_key": "wd_r10_a", "decisions": [{"item_id": "r10_step_a", "rev": 1, "duty": "tech", "action": "withdraw", "business_person": "王工", "reason": "发现技术错误", "evidence_set": []}]},
        )
        assert wd.status_code == 200
        live = client.get(f"/api/h5/models/{pid}/published")
        assert live.status_code == 200
        task_ids = [t["item_id"] for t in live.json()["tasks"]]
        assert "r10_task_a" not in task_ids
        assert "r10_task_b" in task_ids
        assert "r10_step_a" not in live.json()["items"]

        # Test carried_from_id ancestor withdrawal propagation on a REAL published v2 snapshot
        c_rev2 = client.post(
            f"/api/v1/merchant/products/{pid}/changes", headers=owner,
            json={
                "request_key": "r10_b_v2",
                "operations": [
                    {
                        "item_id": "r10_step_b",
                        "item_kind": "step",
                        "expected_rev": 1,
                        "payload": {"title": "步骤二复用核准", "instruction": "复用"},
                        "evidence": [{"field_code": "ROOT", "binding_id": bnd["binding_id"], "grant_rev": 1, "source_role": "manufacturer_doc", "originator": "工程部", "statement": "原件依据"}],
                    },
                    {
                        "item_id": "r10_task_b",
                        "item_kind": "task",
                        "expected_rev": 1,
                        "payload": {"title": "排障任务B-v2", "goal": "引用复用核准步骤", "scene": "fault"},
                        "refs": [
                            {"slot": "steps", "target_id": "r10_step_b", "target_rev": 2, "role": "dependency", "position": 0},
                            {"slot": "failure_exit", "target_id": "r10_exit", "target_rev": 1, "role": "navigation", "position": 0},
                        ],
                        "evidence": [{"field_code": "ROOT", "binding_id": bnd["binding_id"], "grant_rev": 1, "source_role": "manufacturer_doc", "originator": "工程部", "statement": "任务依据"}],
                    },
                ],
            },
        )
        assert c_rev2.status_code == 200, c_rev2.text
        ev2 = {a["item_id"]: a["evidence_ids"] for a in c_rev2.json()["applied"]}
        d2 = client.post(
            f"/api/v1/merchant/products/{pid}/decisions", headers=owner,
            json={
                "request_key": "carry_b",
                "decisions": [
                    {"item_id": "r10_step_b", "rev": 2, "duty": "tech", "action": "approve", "business_person": "王工", "carried_from_id": dec_map["r10_step_b:tech"], "evidence_set": ev2["r10_step_b"]},
                    {"item_id": "r10_task_b", "rev": 2, "duty": "tech", "action": "approve", "business_person": "王工", "evidence_set": ev2["r10_task_b"]},
                    {"item_id": "r10_task_b", "rev": 2, "duty": "ops", "action": "approve", "business_person": "陈运营", "evidence_set": []},
                ],
            },
        )
        assert d2.status_code == 200, d2.text
        # Get current pub event_id and publish v2 containing ONLY r10_task_b@r2 -> r10_step_b@r2 (carrying from r1)
        cur_ev = client.get(f"/api/v1/merchant/products/{pid}/publications", headers=owner).json()["state_event_id"]
        cand_v2 = client.post(
            f"/api/v1/merchant/products/{pid}/candidates", headers=owner,
            json={
                "request_key": "cand_r10_v2",
                "base_event_id": cur_ev,
                "retain_from_base": False,
                "selected_items": [{"item_id": "r10_task_b", "rev": 2}],
                "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"],
            },
        ).json()["snapshot"]
        _complete_all_required_trials(client, owner, pid, cand_v2, prefix="r10v2")
        pub_v2 = client.post(
            f"/api/v1/merchant/products/{pid}/publications", headers=owner,
            json={"request_key": "pub_r10_v2", "snapshot_id": cand_v2["snapshot_id"], "manifest_digest": cand_v2["manifest_digest"], "base_event_id": cur_ev, "authorized_name": "老板", "agreed": True},
        )
        assert pub_v2.status_code == 200, pub_v2.text
        assert client.get(f"/api/h5/models/{pid}/published").status_code == 200

        # Withdraw original ancestor decision (r10_step_b@r1) -> carried r2 & task B IMMEDIATELY invalidated -> 409!
        assert client.post(
            f"/api/v1/merchant/products/{pid}/decisions", headers=owner,
            json={"request_key": "wd_r10_b_anc", "decisions": [{"item_id": "r10_step_b", "rev": 1, "duty": "tech", "action": "withdraw", "business_person": "王工", "reason": "源头撤回", "evidence_set": []}]},
        ).status_code == 200
        assert client.get(f"/api/h5/models/{pid}/published").status_code == 409


# ---------------------------------------------------------------------------
# R11: Quarantine, media rights revocation, binding expiry & AI-only revocation
# ---------------------------------------------------------------------------
def test_r11_source_media_expiry_and_ai_revoke_distinction():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_v1_product(client, owner, "QA1100", "qa1100-m")
        # 1) Text evidence binding WITH ai_allowed=True & ai_extract
        bnd = _upload_and_bind(
            client, owner, pid, "r11",
            rights=["internal_read", "ai_extract"],
            ai_allowed=True,
        )
        _seed_two_task_graph(client, owner, pid, bnd["binding_id"], tag="r11")

        # 2) Separate media item with display_copy + public_display
        tiny_png = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
            b"\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0\x00\x00\x03\x01\x01\x00\xc9\xfe\x92\xef\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        mbnd = _upload_and_bind(
            client, owner, pid, "r11_img",
            content=tiny_png,
            filename="guide.png",
            rights=["internal_read", "display_copy", "public_display"],
        )
        chg_m = client.post(
            f"/api/v1/merchant/products/{pid}/changes", headers=owner,
            json={"request_key": "chg_m11", "operations": [{"item_id": "r11_media", "item_kind": "media", "expected_rev": 0, "payload": {"title": "示意图片"}, "copy_binding_id": mbnd["binding_id"], "copy_grant_rev": 1, "evidence": [{"field_code": "ROOT", "binding_id": mbnd["binding_id"], "grant_rev": 1, "source_role": "physical_photo", "originator": "工程", "statement": "实拍"}]}]},
        )
        assert chg_m.status_code == 200, chg_m.text
        assert client.post(
            f"/api/v1/merchant/products/{pid}/decisions", headers=owner,
            json={"request_key": "dec_m11", "decisions": [{"item_id": "r11_media", "rev": 1, "duty": "ops", "action": "approve", "business_person": "运营", "evidence_set": []}]},
        ).status_code == 200

        cand = client.post(
            f"/api/v1/merchant/products/{pid}/candidates", headers=owner,
            json={"request_key": "cand_r11", "selected_items": [{"item_id": "r11_task_a", "rev": 1}, {"item_id": "r11_media", "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]},
        ).json()["snapshot"]
        _complete_all_required_trials(client, owner, pid, cand, prefix="r11")
        assert client.post(
            f"/api/v1/merchant/products/{pid}/publications", headers=owner,
            json={"request_key": "pub_r11", "snapshot_id": cand["snapshot_id"], "manifest_digest": cand["manifest_digest"], "authorized_name": "老板", "agreed": True},
        ).status_code == 200

        # Controlled media endpoint works while public_display is granted
        r_img_ok = client.get(f"/api/h5/models/{pid}/media/r11_media")
        assert r_img_ok.status_code == 200 and r_img_ok.headers.get("cache-control") == "no-store"

        # Revoke ONLY ai_extract / ai_allowed on text evidence binding -> task stays LIVE!
        r_ai_rev = client.post(
            f"/api/v1/merchant/sources/{bnd['source_id']}/bindings", headers=owner,
            json={"request_key": "restrict_ai", "version_no": 1, "decision": "restrict", "binding_id": bnd["binding_id"], "expected_grant_rev": 1, "ai_allowed": False, "rights": ["internal_read"], "reason": "仅撤回AI建档权限"},
        )
        assert r_ai_rev.status_code == 200
        assert client.get(f"/api/h5/models/{pid}/published").status_code == 200

        # Revoke public_display on media binding -> controlled media immediately 403 & stripped from public view!
        r_m_rev = client.post(
            f"/api/v1/merchant/sources/{mbnd['source_id']}/bindings", headers=owner,
            json={"request_key": "restrict_media", "version_no": 1, "decision": "restrict", "binding_id": mbnd["binding_id"], "expected_grant_rev": 1, "rights": ["internal_read"], "reason": "撤回对外展示"},
        )
        assert r_m_rev.status_code == 200
        assert client.get(f"/api/h5/models/{pid}/media/r11_media").status_code == 403
        assert "r11_media" not in client.get(f"/api/h5/models/{pid}/published").json()["items"]

        # Set valid_until in the past on evidence binding -> immediately stops task/product!
        past = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
        r_exp = client.post(
            f"/api/v1/merchant/sources/{bnd['source_id']}/bindings", headers=owner,
            json={"request_key": "expire_ev", "version_no": 1, "decision": "restrict", "binding_id": bnd["binding_id"], "expected_grant_rev": 2, "rights": ["internal_read"], "valid_until": past, "reason": "授权到期"},
        )
        assert r_exp.status_code == 200
        assert client.get(f"/api/h5/models/{pid}/published").status_code == 409


# ---------------------------------------------------------------------------
# R12: Publish-vs-withdraw race safety + suspend->republish + legacy DB migration
# ---------------------------------------------------------------------------
def test_r12_publish_withdraw_race_and_legacy_read_mode_migration(tmp_path):
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_v1_product(client, owner, "QA1200", "qa1200-r")
        bnd = _upload_and_bind(client, owner, pid, "r12")
        _seed_two_task_graph(client, owner, pid, bnd["binding_id"], tag="r12")
        cand = client.post(
            f"/api/v1/merchant/products/{pid}/candidates", headers=owner,
            json={"request_key": "cand_r12", "selected_items": [{"item_id": "r12_task_a", "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]},
        ).json()["snapshot"]
        _complete_all_required_trials(client, owner, pid, cand, prefix="r12")

        def _do_pub():
            with TestClient(app) as tc:
                return tc.post(
                    f"/api/v1/merchant/products/{pid}/publications", headers=owner,
                    json={"request_key": "pub_race_w", "snapshot_id": cand["snapshot_id"], "manifest_digest": cand["manifest_digest"], "authorized_name": "老板", "agreed": True},
                ).status_code

        def _do_wd():
            with TestClient(app) as tc:
                return tc.post(
                    f"/api/v1/merchant/products/{pid}/decisions", headers=owner,
                    json={"request_key": "wd_race_w", "decisions": [{"item_id": "r12_step_a", "rev": 1, "duty": "tech", "action": "withdraw", "business_person": "王工", "reason": "并发撤回", "evidence_set": []}]},
                ).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            f_pub = pool.submit(_do_pub)
            f_wd = pool.submit(_do_wd)
            st_pub, st_wd = f_pub.result(), f_wd.result()

        assert st_wd == 200
        # Either withdraw won first (publish 409) OR publish won first (next public read 409)!
        if st_pub == 200:
            assert client.get(f"/api/h5/models/{pid}/published").status_code == 409
        else:
            assert st_pub == 409

    # Test legacy SQLite migration adds read_mode idempotently & backfills V1 rows
    mig_db = tmp_path / "legacy_pre_read_mode.db"
    conn = sqlite3.connect(mig_db)
    conn.execute("CREATE TABLE merchants (id VARCHAR(64) PRIMARY KEY, name VARCHAR(128) NOT NULL, unit_save_cost FLOAT NOT NULL DEFAULT 300.0, currency VARCHAR(8) NOT NULL DEFAULT 'CNY', cross_border_mode BOOLEAN NOT NULL DEFAULT 0)")
    conn.execute("CREATE TABLE product_models (id VARCHAR(64) PRIMARY KEY, merchant_id VARCHAR(64) NOT NULL, code VARCHAR(64) UNIQUE NOT NULL, config_json JSON NOT NULL)")
    conn.execute("INSERT INTO merchants VALUES ('m1', '测试店', 300.0, 'CNY', 0)")
    conn.execute("INSERT INTO product_models VALUES ('pm_old', 'm1', 'OLD-1', '{\"batches\": []}')")
    conn.commit()
    conn.close()

    eng = create_async_engine(f"sqlite+aiosqlite:///{mig_db.as_posix()}")

    async def _run_mig():
        await init_db_tables(eng)
        await init_db_tables(eng)  # double-run idempotency
        await eng.dispose()

    asyncio.run(_run_mig())
    conn2 = sqlite3.connect(mig_db)
    cols = {r[1] for r in conn2.execute("PRAGMA table_info(product_models)").fetchall()}
    mode = conn2.execute("SELECT read_mode FROM product_models WHERE id='pm_old'").fetchone()[0]
    conn2.close()
    assert "read_mode" in cols
    assert mode == "legacy"
