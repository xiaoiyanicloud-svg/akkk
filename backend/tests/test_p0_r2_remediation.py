"""Round 2 P0 Architectural Remediation Suite (P0-R1 ~ P0-R7)."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import io
from pathlib import Path
import sqlite3

from fastapi.testclient import TestClient
from PIL import Image
import pytest
from sqlalchemy import delete, select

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
from tests.trial_test_helper import complete_all_real_trials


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
def clean_r2_env(tmp_path, monkeypatch):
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


def _create_product(client: TestClient, owner: dict[str, str], code: str, short_code: str) -> str:
    r = client.post(
        "/api/v1/merchant/products",
        headers=owner,
        json={
            "model_code": code,
            "name_i18n": {"zh": f"测试 {code}", "en": f"Test {code}"},
            "brand_name_i18n": {"zh": "净泉", "en": "PureSpring"},
            "short_code": short_code,
            "template_type": "water_v1",
            "region_profile": "cn",
        },
    )
    assert r.status_code == 200, r.text
    return r.json()["product_id"]


def _make_png(color: str = "#2563eb") -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color).save(buf, format="PNG")
    return buf.getvalue()


def _upload_bind(
    client: TestClient,
    owner: dict[str, str],
    pid: str,
    tag: str,
    *,
    filename: str = "doc.txt",
    content: bytes = b"Approved manual content.",
    rights: list[str] | None = None,
    allowed_channels: list[str] | None = None,
    valid_until: str | None = None,
    ai_allowed: bool = False,
) -> dict[str, str]:
    up = client.post(
        "/api/v1/merchant/sources",
        headers=owner,
        data={"receipt_key": f"rec_{tag}", "product_id": pid, "purpose_tags": "manual,media"},
        files={"file": (filename, content)},
    )
    assert up.status_code == 200, up.text
    sv = up.json()["receipt"]
    body: dict = {
        "version_no": 1,
        "request_key": f"bnd_{tag}",
        "decision": "grant",
        "product_id": pid,
        "purpose_tags": ["manual", "media"],
        "rights": rights or ["internal_read"],
        "ai_allowed": ai_allowed,
    }
    if allowed_channels is not None:
        body["allowed_channels"] = allowed_channels
    if valid_until is not None:
        body["valid_until"] = valid_until
    bd = client.post(f"/api/v1/merchant/sources/{sv['source_id']}/bindings", headers=owner, json=body)
    assert bd.status_code == 200, bd.text
    return {
        "source_id": sv["source_id"],
        "source_version_id": sv["source_version_id"],
        "binding_id": bd.json()["binding"]["binding_id"],
    }


def _approve(
    client: TestClient,
    owner: dict[str, str],
    pid: str,
    items: list[tuple[str, int, str, list[str]]],
    *,
    key: str,
    action: str = "approve",
    person: str = "总工张",
    reason: str = "",
) -> dict:
    decs = []
    for iid, rev, duty, ev_ids in items:
        decs.append({
            "item_id": iid,
            "rev": rev,
            "field_code": "ROOT",
            "member_key": "",
            "duty": duty,
            "action": action,
            "business_person": person,
            "evidence_set": ev_ids,
            "reason": reason,
        })
    r = client.post(
        f"/api/v1/merchant/products/{pid}/decisions",
        headers=owner,
        json={"request_key": key, "decisions": decs},
    )
    assert r.status_code == 200, r.text
    return r.json()


def _create_entry(client: TestClient, owner: dict[str, str], pid: str, token: str, channel: str) -> None:
    r = client.post(
        f"/api/v1/merchant/products/{pid}/entries",
        headers=owner,
        json={"token_key": token, "channel_limit": channel, "kind": "channel_entry"},
    )
    assert r.status_code == 200, r.text


def _seed_simple_task(
    client: TestClient,
    owner: dict[str, str],
    pid: str,
    bid: str,
    *,
    prefix: str,
    scene: str = "install",
    title: str = "标准安装",
    step_count: int = 2,
    media_id: str | None = None,
    media_bid: str | None = None,
    extra_ops: list[dict] | None = None,
) -> dict[str, object]:
    ops: list[dict] = []
    if media_id and media_bid:
        ops.append({
            "item_id": media_id,
            "item_kind": "media",
            "expected_rev": 0,
            "copy_binding_id": media_bid,
            "copy_grant_rev": 1,
            "payload": {"title": "步骤配图", "media_type": "image"},
            "evidence": [{"field_code": "ROOT", "binding_id": media_bid, "grant_rev": 1, "source_role": "manufacturer_doc", "originator": "工程部", "statement": "展示图"}],
        })
    step_ids: list[str] = []
    for i in range(1, step_count + 1):
        sid = f"{prefix}_s{i}"
        step_ids.append(sid)
        pl: dict = {"title": f"第{i}步", "instruction": f"执行动作 {prefix}-{i}"}
        step_refs: list[dict] = []
        if i == 1 and media_id:
            pl["media_ids"] = [media_id]
            step_refs.append({"slot": "media", "target_id": media_id, "target_rev": 1, "role": "dependency", "position": 0})
        step_op: dict = {
            "item_id": sid,
            "item_kind": "step",
            "expected_rev": 0,
            "payload": pl,
            "evidence": [{"field_code": "ROOT", "binding_id": bid, "grant_rev": 1, "source_role": "manufacturer_doc", "originator": "工程部", "statement": f"第{i}步"}],
        }
        if step_refs:
            step_op["refs"] = step_refs
        ops.append(step_op)
    eid = f"{prefix}_ex"
    ops.append({
        "item_id": eid,
        "item_kind": "service",
        "expected_rev": 0,
        "payload": {"title": "人工支持", "message": "联系原下单平台客服"},
        "evidence": [{"field_code": "ROOT", "binding_id": bid, "grant_rev": 1, "source_role": "manufacturer_doc", "originator": "客服部", "statement": "支持出口"}],
    })
    tid = f"{prefix}_t"
    ops.append({
        "item_id": tid,
        "item_kind": "task",
        "expected_rev": 0,
        "payload": {"title": title, "goal": f"完成 {title}", "scene": scene},
        "evidence": [{"field_code": "ROOT", "binding_id": bid, "grant_rev": 1, "source_role": "manufacturer_doc", "originator": "工程部", "statement": title}],
        "refs": [
            *[{"slot": "steps", "target_id": s, "target_rev": 1, "role": "dependency", "position": idx} for idx, s in enumerate(step_ids)],
            {"slot": "failure_exit", "target_id": eid, "target_rev": 1, "role": "navigation", "position": 0},
        ],
    })
    if extra_ops:
        ops.extend(extra_ops)
    chg = client.post(
        f"/api/v1/merchant/products/{pid}/changes",
        headers=owner,
        json={"request_key": f"chg_{prefix}", "operations": ops},
    )
    assert chg.status_code == 200, chg.text
    ev_map = {a["item_id"]: a.get("evidence_ids", []) for a in chg.json()["applied"]}

    to_approve: list[tuple[str, int, str, list[str]]] = []
    if media_id and media_bid:
        to_approve.append((media_id, 1, "ops", ev_map.get(media_id, [])))
    for sid in step_ids:
        to_approve.append((sid, 1, "tech", ev_map.get(sid, [])))
    to_approve.append((eid, 1, "after_sales", ev_map.get(eid, [])))
    to_approve.append((tid, 1, "tech", ev_map.get(tid, [])))
    to_approve.append((tid, 1, "ops", []))
    _approve(client, owner, pid, to_approve, key=f"dec_{prefix}")
    return {"task_id": tid, "step_ids": step_ids, "exit_id": eid, "ev_map": ev_map}


def test_r2_keeps_exact_18_business_tables():
    db_file = Path(__file__).resolve().parent / ".test_akkk.db"
    conn = sqlite3.connect(db_file)
    tables = {
        r[0]
        for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
    }
    conn.close()
    assert len(tables) == 18


def test_p0_r1_verify_action_blocks_paused_and_withdrawn_steps_and_version_change():
    """P0-R1: verify-action stops advance_step IMMEDIATELY on suspend, step withdrawal, and version switch."""
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_product(client, owner, "R1-TEST", "r1test")
        src = _upload_bind(client, owner, pid, "r1s")
        g = _seed_simple_task(client, owner, pid, src["binding_id"], prefix="r1", step_count=2)
        cand = client.post(
            f"/api/v1/merchant/products/{pid}/candidates",
            headers=owner,
            json={"request_key": "r1_c1", "base_event_id": None, "selected_items": [{"item_id": g["task_id"], "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]},
        ).json()["snapshot"]
        complete_all_real_trials(client, owner, pid, cand, prefix="r1_t")
        pub = client.post(
            f"/api/v1/merchant/products/{pid}/publications",
            headers=owner,
            json={"request_key": "r1_p1", "snapshot_id": cand["snapshot_id"], "manifest_digest": cand["manifest_digest"], "base_event_id": None, "authorized_name": "王总", "agreed": True},
        ).json()["publication"]

        # Valid before pause
        ok = client.post(
            f"/api/h5/models/{pid}/verify-action",
            json={"action": "advance_step", "event_id": pub["event_id"], "task_id": g["task_id"], "step_id": "r1_s1", "next_step_id": "r1_s2"},
        )
        assert ok.status_code == 200 and ok.json()["valid"] is True

        # Wrong version -> version_changed
        stale = client.post(
            f"/api/h5/models/{pid}/verify-action",
            json={"action": "advance_step", "event_id": "pub_old_fake", "task_id": g["task_id"], "step_id": "r1_s1", "next_step_id": "r1_s2"},
        )
        assert stale.status_code == 200 and stale.json()["valid"] is False and stale.json()["reason_code"] == "version_changed"

        # Withdraw step 2 approval -> verify-action blocks immediately (409 or valid=False)
        _approve(client, owner, pid, [("r1_s2", 1, "tech", g["ev_map"]["r1_s2"])], key="r1_wd_s2", action="withdraw", reason="待复核")
        wd = client.post(
            f"/api/h5/models/{pid}/verify-action",
            json={"action": "advance_step", "event_id": pub["event_id"], "task_id": g["task_id"], "step_id": "r1_s1", "next_step_id": "r1_s2"},
        )
        assert wd.status_code == 409 or (wd.status_code == 200 and wd.json()["valid"] is False)

        # Suspend -> verify-action returns HTTP 423 immediately
        sus = client.post(
            f"/api/v1/merchant/products/{pid}/suspensions",
            headers=owner,
            json={"request_key": "r1_sus", "expected_event_id": pub["event_id"], "reason": "紧急暂停"},
        )
        assert sus.status_code == 200
        paused = client.post(
            f"/api/h5/models/{pid}/verify-action",
            json={"action": "advance_step", "event_id": pub["event_id"], "task_id": g["task_id"], "step_id": "r1_s1", "next_step_id": "r1_s2"},
        )
        assert paused.status_code == 423


def test_p0_r2_controlled_media_enforces_channel_and_variant_scope():
    """P0-R2: Direct-only image returns 200 bytes for direct entry and 403 for Amazon entry; variant-exclusive image blocked cross-variant."""
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_product(client, owner, "R2-MED", "r2med")
        _create_entry(client, owner, pid, "r2directentry", "STANDARD_DIRECT")
        _create_entry(client, owner, pid, "r2amzentry", "AMAZON_PURE_SUPPORT")

        img_bytes = _make_png("#1d4ed8")
        src = _upload_bind(client, owner, pid, "r2doc")
        med = _upload_bind(
            client, owner, pid, "r2img",
            filename="direct_only.png", content=img_bytes,
            rights=["internal_read", "display_copy", "public_display"],
            allowed_channels=["STANDARD_DIRECT"],
        )
        g_dir = _seed_simple_task(client, owner, pid, src["binding_id"], prefix="r2d", title="直销任务", media_id="r2_md", media_bid=med["binding_id"])
        g_amz = _seed_simple_task(client, owner, pid, src["binding_id"], prefix="r2a", title="Amazon Guide")

        cand = client.post(
            f"/api/v1/merchant/products/{pid}/candidates",
            headers=owner,
            json={
                "request_key": "r2_c1", "base_event_id": None,
                "selected_items": [
                    {"item_id": g_dir["task_id"], "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|vA|default|default"]},
                    {"item_id": g_amz["task_id"], "rev": 1, "audience_keys": ["AMAZON_PURE_SUPPORT|en|vB|default|default"]},
                ],
            },
        ).json()["snapshot"]
        complete_all_real_trials(client, owner, pid, cand, prefix="r2_t")
        pub = client.post(
            f"/api/v1/merchant/products/{pid}/publications",
            headers=owner,
            json={"request_key": "r2_p1", "snapshot_id": cand["snapshot_id"], "manifest_digest": cand["manifest_digest"], "base_event_id": None, "authorized_name": "王总", "agreed": True},
        )
        assert pub.status_code == 200, pub.text

        # Direct entry + matching variant -> 200 exact bytes
        m_ok = client.get(f"/api/h5/models/{pid}/media/r2_md?entry=r2directentry&variant=vA")
        assert m_ok.status_code == 200 and m_ok.content == img_bytes

        # Amazon entry -> 403!
        m_amz = client.get(f"/api/h5/models/{pid}/media/r2_md?entry=r2amzentry&variant=vB")
        assert m_amz.status_code == 403

        # Wrong variant under direct -> 403!
        m_var = client.get(f"/api/h5/models/{pid}/media/r2_md?entry=r2directentry&variant=vB")
        assert m_var.status_code == 403


def test_p0_r3_no_auto_resurrection_across_withdraw_revoke_narrow_expiry():
    """P0-R3: Monotonic invalidation — withdraw->reapprove, revoke->regrant, narrow->widen, expired->extend
    NEVER resurrect old published snapshot without a brand-new candidate/trial/publish."""
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_product(client, owner, "R3-MONO", "r3mono")
        _create_entry(client, owner, pid, "r3directentry", "STANDARD_DIRECT")

        src_main = _upload_bind(client, owner, pid, "r3main", rights=["internal_read", "ai_extract"])
        src_indep = _upload_bind(client, owner, pid, "r3indep", rights=["internal_read"])
        med = _upload_bind(
            client, owner, pid, "r3img",
            filename="m.png", content=_make_png("#059669"),
            rights=["internal_read", "display_copy", "public_display"],
            allowed_channels=["STANDARD_DIRECT"],
            valid_until=(datetime.now(timezone.utc) + timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
        g1 = _seed_simple_task(client, owner, pid, src_main["binding_id"], prefix="r3a", title="主任务", media_id="r3_md", media_bid=med["binding_id"])
        g2 = _seed_simple_task(client, owner, pid, src_indep["binding_id"], prefix="r3b", title="独立任务")

        cand = client.post(
            f"/api/v1/merchant/products/{pid}/candidates",
            headers=owner,
            json={
                "request_key": "r3_c1", "base_event_id": None,
                "selected_items": [{"item_id": g1["task_id"], "rev": 1}, {"item_id": g2["task_id"], "rev": 1}],
                "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"],
            },
        ).json()["snapshot"]
        complete_all_real_trials(client, owner, pid, cand, prefix="r3_t")
        pub1 = client.post(
            f"/api/v1/merchant/products/{pid}/publications",
            headers=owner,
            json={"request_key": "r3_p1", "snapshot_id": cand["snapshot_id"], "manifest_digest": cand["manifest_digest"], "base_event_id": None, "authorized_name": "王总", "agreed": True},
        ).json()["publication"]

        # 0) Uninterrupted pre-expiry extension & removing ONLY ai_extract MUST stay valid!
        client.post(f"/api/v1/merchant/sources/{med['source_id']}/bindings", headers=owner, json={
            "binding_id": med["binding_id"], "expected_grant_rev": 1, "version_no": 1, "request_key": "r3_pre_ext",
            "decision": "grant", "product_id": pid, "rights": ["internal_read", "display_copy", "public_display"],
            "allowed_channels": ["STANDARD_DIRECT"],
            "valid_until": (datetime.now(timezone.utc) + timedelta(days=60)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        })
        client.post(f"/api/v1/merchant/sources/{src_main['source_id']}/bindings", headers=owner, json={
            "binding_id": src_main["binding_id"], "expected_grant_rev": 1, "version_no": 1, "request_key": "r3_drop_ai",
            "decision": "grant", "product_id": pid, "rights": ["internal_read"], "ai_allowed": False,
        })
        assert client.get(f"/api/h5/models/{pid}/media/r3_md?entry=r3directentry").status_code == 200
        assert any(t["item_id"] == g1["task_id"] for t in client.get(f"/api/h5/models/{pid}/published?entry=r3directentry").json()["tasks"])

        # 1) Revoke media -> regrant WITHOUT republish -> MUST STAY 403!
        client.post(f"/api/v1/merchant/sources/{med['source_id']}/bindings", headers=owner, json={
            "binding_id": med["binding_id"], "expected_grant_rev": 2, "version_no": 1, "request_key": "r3_med_rev",
            "decision": "revoke", "product_id": pid, "rights": ["internal_read"],
        })
        assert client.get(f"/api/h5/models/{pid}/media/r3_md?entry=r3directentry").status_code == 403
        client.post(f"/api/v1/merchant/sources/{med['source_id']}/bindings", headers=owner, json={
            "binding_id": med["binding_id"], "expected_grant_rev": 3, "version_no": 1, "request_key": "r3_med_regrant",
            "decision": "grant", "product_id": pid, "rights": ["internal_read", "display_copy", "public_display"],
            "allowed_channels": ["STANDARD_DIRECT"],
        })
        assert client.get(f"/api/h5/models/{pid}/media/r3_md?entry=r3directentry").status_code == 403
        # Independent task g2 STILL works!
        assert any(t["item_id"] == g2["task_id"] for t in client.get(f"/api/h5/models/{pid}/published?entry=r3directentry").json()["tasks"])

        # 2) Withdraw tech approval on g1 step -> reapprove WITHOUT republish -> g1 MUST STAY gone!
        _approve(client, owner, pid, [("r3a_s1", 1, "tech", g1["ev_map"]["r3a_s1"])], key="r3_wd", action="withdraw")
        assert all(t["item_id"] != g1["task_id"] for t in client.get(f"/api/h5/models/{pid}/published?entry=r3directentry").json()["tasks"])
        _approve(client, owner, pid, [("r3a_s1", 1, "tech", g1["ev_map"]["r3a_s1"])], key="r3_reapp", action="approve")
        assert all(t["item_id"] != g1["task_id"] for t in client.get(f"/api/h5/models/{pid}/published?entry=r3directentry").json()["tasks"])

        # 3) Full republish (new candidate -> real trial -> publish) -> both g1 & media restore!
        cand2 = client.post(
            f"/api/v1/merchant/products/{pid}/candidates",
            headers=owner,
            json={
                "request_key": "r3_c2", "base_event_id": pub1["event_id"],
                "selected_items": [{"item_id": g1["task_id"], "rev": 1}, {"item_id": g2["task_id"], "rev": 1}],
                "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"],
            },
        ).json()["snapshot"]
        complete_all_real_trials(client, owner, pid, cand2, prefix="r3_t2")
        pub2 = client.post(
            f"/api/v1/merchant/products/{pid}/publications",
            headers=owner,
            json={"request_key": "r3_p2", "snapshot_id": cand2["snapshot_id"], "manifest_digest": cand2["manifest_digest"], "base_event_id": pub1["event_id"], "authorized_name": "王总", "agreed": True},
        )
        assert pub2.status_code == 200, pub2.text
        pub2_ev = pub2.json()["publication"]["event_id"]
        assert client.get(f"/api/h5/models/{pid}/media/r3_md?entry=r3directentry").status_code == 200
        assert any(t["item_id"] == g1["task_id"] for t in client.get(f"/api/h5/models/{pid}/published?entry=r3directentry").json()["tasks"])

        # 4) Narrow allowed_channels -> widen back WITHOUT republish -> media MUST STAY 403!
        med_rev_cur = 4  # r1->r2(pre_ext)->r3(revoke)->r4(regrant)
        client.post(f"/api/v1/merchant/sources/{med['source_id']}/bindings", headers=owner, json={
            "binding_id": med["binding_id"], "expected_grant_rev": med_rev_cur, "version_no": 1, "request_key": "r3_med_narrow",
            "decision": "grant", "product_id": pid, "rights": ["internal_read", "display_copy", "public_display"],
            "allowed_channels": ["AMAZON_PURE_SUPPORT"],
        })
        assert client.get(f"/api/h5/models/{pid}/media/r3_md?entry=r3directentry").status_code == 403
        client.post(f"/api/v1/merchant/sources/{med['source_id']}/bindings", headers=owner, json={
            "binding_id": med["binding_id"], "expected_grant_rev": med_rev_cur + 1, "version_no": 1, "request_key": "r3_med_widen",
            "decision": "grant", "product_id": pid, "rights": ["internal_read", "display_copy", "public_display"],
            "allowed_channels": ["STANDARD_DIRECT"],
        })
        assert client.get(f"/api/h5/models/{pid}/media/r3_md?entry=r3directentry").status_code == 403

        # 5) Real expiry gap (expired -> extended WITHOUT republish) -> MUST STAY blocked!
        pid_exp = _create_product(client, owner, "R3-EXP", "r3exp")
        _create_entry(client, owner, pid_exp, "r3expdirect", "STANDARD_DIRECT")
        soon = (datetime.now(timezone.utc) + timedelta(days=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
        src_exp = _upload_bind(client, owner, pid_exp, "r3expsrc", valid_until=soon)
        g_exp = _seed_simple_task(client, owner, pid_exp, src_exp["binding_id"], prefix="r3ex", title="到期任务", step_count=1)
        ce = client.post(
            f"/api/v1/merchant/products/{pid_exp}/candidates", headers=owner,
            json={"request_key": "r3ex_c1", "base_event_id": None, "selected_items": [{"item_id": g_exp["task_id"], "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]},
        ).json()["snapshot"]
        complete_all_real_trials(client, owner, pid_exp, ce, prefix="r3ex_t")
        client.post(
            f"/api/v1/merchant/products/{pid_exp}/publications", headers=owner,
            json={"request_key": "r3ex_p1", "snapshot_id": ce["snapshot_id"], "manifest_digest": ce["manifest_digest"], "base_event_id": None, "authorized_name": "王总", "agreed": True},
        )
        assert client.get(f"/api/h5/models/{pid_exp}/published?entry=r3expdirect").status_code == 200
        # Force binding r1 valid_until into the past (simulating real expiry) then extend in r2
        async def _backdate_binding() -> None:
            async with AsyncSessionLocal() as db:
                row = (await db.execute(select(SourceBinding).where(SourceBinding.binding_id == src_exp["binding_id"], SourceBinding.grant_rev == 1))).scalar_one()
                row.valid_until = datetime.now(timezone.utc) - timedelta(hours=2)
                await db.commit()
        asyncio.run(_backdate_binding())
        ext_res = client.post(f"/api/v1/merchant/sources/{src_exp['source_id']}/bindings", headers=owner, json={
            "binding_id": src_exp["binding_id"], "expected_grant_rev": 1, "version_no": 1, "request_key": "r3ex_late_ext",
            "decision": "grant", "product_id": pid_exp, "rights": ["internal_read"],
            "valid_until": (datetime.now(timezone.utc) + timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        })
        assert ext_res.status_code == 200, ext_res.text
        after_ext = client.get(f"/api/h5/models/{pid_exp}/published?entry=r3expdirect")
        assert after_ext.status_code == 409 or all(t["item_id"] != g_exp["task_id"] for t in after_ext.json().get("tasks", []))

        # 6) carried_from_id ancestor withdraw -> reapprove WITHOUT republish -> MUST STAY blocked!
        pid_car = _create_product(client, owner, "R3-CAR", "r3car")
        src_car = _upload_bind(client, owner, pid_car, "r3carsrc")
        g_car = _seed_simple_task(client, owner, pid_car, src_car["binding_id"], prefix="r3ca", title="复用核准任务", step_count=1)
        # Lookup ancestor decision on r3ca_s1@r1
        async def _get_anc_dec() -> str:
            async with AsyncSessionLocal() as db:
                d = (await db.execute(select(ReviewDecision).where(ReviewDecision.product_id == pid_car, ReviewDecision.item_id == "r3ca_s1", ReviewDecision.rev == 1, ReviewDecision.duty == "tech"))).scalar_one()
                return d.decision_id
        anc_id = asyncio.run(_get_anc_dec())
        # Create r2 of r3ca_s1 and approve with carried_from_id pointing to r1's decision
        chg2 = client.post(f"/api/v1/merchant/products/{pid_car}/changes", headers=owner, json={
            "request_key": "r3ca_s1_r2", "operations": [
                {"item_id": "r3ca_s1", "item_kind": "step", "expected_rev": 1, "payload": {"title": "第1步修订", "instruction": "复用原核准"},
                 "evidence": [{"field_code": "ROOT", "binding_id": src_car["binding_id"], "grant_rev": 1, "source_role": "manufacturer_doc", "originator": "工程部", "statement": "r2"}]},
                {"item_id": g_car["task_id"], "item_kind": "task", "expected_rev": 1, "payload": {"title": "复用核准任务", "goal": "完成", "scene": "install"},
                 "evidence": [{"field_code": "ROOT", "binding_id": src_car["binding_id"], "grant_rev": 1, "source_role": "manufacturer_doc", "originator": "工程部", "statement": "t2"}],
                 "refs": [{"slot": "steps", "target_id": "r3ca_s1", "target_rev": 2, "role": "dependency", "position": 0},
                          {"slot": "failure_exit", "target_id": "r3ca_ex", "target_rev": 1, "role": "navigation", "position": 0}]},
            ],
        })
        assert chg2.status_code == 200, chg2.text
        ev2 = {a["item_id"]: a["evidence_ids"] for a in chg2.json()["applied"]}
        car_dec = client.post(f"/api/v1/merchant/products/{pid_car}/decisions", headers=owner, json={
            "request_key": "r3ca_dec_r2", "decisions": [
                {"item_id": "r3ca_s1", "rev": 2, "duty": "tech", "action": "approve", "business_person": "总工张", "evidence_set": ev2["r3ca_s1"], "carried_from_id": anc_id},
                {"item_id": g_car["task_id"], "rev": 2, "duty": "tech", "action": "approve", "business_person": "总工张", "evidence_set": ev2[g_car["task_id"]]},
                {"item_id": g_car["task_id"], "rev": 2, "duty": "ops", "action": "approve", "business_person": "运营李", "evidence_set": []},
            ],
        })
        assert car_dec.status_code == 200, car_dec.text
        c_car = client.post(f"/api/v1/merchant/products/{pid_car}/candidates", headers=owner, json={
            "request_key": "r3ca_c1", "base_event_id": None, "selected_items": [{"item_id": g_car["task_id"], "rev": 2}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"],
        }).json()["snapshot"]
        complete_all_real_trials(client, owner, pid_car, c_car, prefix="r3ca_t")
        client.post(f"/api/v1/merchant/products/{pid_car}/publications", headers=owner, json={
            "request_key": "r3ca_p1", "snapshot_id": c_car["snapshot_id"], "manifest_digest": c_car["manifest_digest"], "base_event_id": None, "authorized_name": "王总", "agreed": True,
        })
        assert any(t["item_id"] == g_car["task_id"] for t in client.get(f"/api/h5/models/{pid_car}/published").json()["tasks"])
        # Withdraw ancestor r1 -> carried r2 MUST drop immediately!
        _approve(client, owner, pid_car, [("r3ca_s1", 1, "tech", g_car["ev_map"]["r3ca_s1"])], key="r3ca_wd_anc", action="withdraw")
        wd_car = client.get(f"/api/h5/models/{pid_car}/published")
        assert wd_car.status_code == 409 or all(t["item_id"] != g_car["task_id"] for t in wd_car.json().get("tasks", []))
        # Re-approve ancestor r1 WITHOUT republish -> MUST STAY blocked!
        _approve(client, owner, pid_car, [("r3ca_s1", 1, "tech", g_car["ev_map"]["r3ca_s1"])], key="r3ca_re_anc", action="approve")
        re_car = client.get(f"/api/h5/models/{pid_car}/published")
        assert re_car.status_code == 409 or all(t["item_id"] != g_car["task_id"] for t in re_car.json().get("tasks", []))
        assert pub2_ev  # keep lint clean


def test_p0_r4_no_guessing_on_multi_pack_and_identical_pack_returns_direct():
    """P0-R4: Two differing packages require explicit disambiguation (no matches[0]); two identical packages show directly."""
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_product(client, owner, "R4-PACK", "r4pack")
        src = _upload_bind(client, owner, pid, "r4s")
        g_sm = _seed_simple_task(client, owner, pid, src["binding_id"], prefix="r4sm", title="小包装步骤")
        g_lg = _seed_simple_task(client, owner, pid, src["binding_id"], prefix="r4lg", title="大包装步骤")

        cand = client.post(
            f"/api/v1/merchant/products/{pid}/candidates",
            headers=owner,
            json={
                "request_key": "r4_c1", "base_event_id": None,
                "selected_items": [
                    {"item_id": g_sm["task_id"], "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|A|small|default"]},
                    {"item_id": g_lg["task_id"], "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|A|large|default"]},
                ],
            },
        ).json()["snapshot"]
        complete_all_real_trials(client, owner, pid, cand, prefix="r4_t")
        client.post(
            f"/api/v1/merchant/products/{pid}/publications",
            headers=owner,
            json={"request_key": "r4_p1", "snapshot_id": cand["snapshot_id"], "manifest_digest": cand["manifest_digest"], "base_event_id": None, "authorized_name": "王总", "agreed": True},
        )

        # No pack specified -> MUST ask pack disambiguation, ZERO exclusive tasks returned!
        ask = client.get(f"/api/h5/models/{pid}/published?variant=A")
        assert ask.status_code == 200
        d = ask.json()
        assert d["needs_scope_selection"] is True
        assert d["scope_dimension"] == "pack"
        assert d["tasks"] == []
        assert {o["value"] for o in d["scope_options"]} == {"small", "large"}

        # Lost/unknown pack -> never guesses!
        unk = client.get(f"/api/h5/models/{pid}/published?variant=A&pack=unknown")
        assert unk.status_code == 200 and unk.json()["needs_scope_selection"] is True and unk.json()["tasks"] == []

        # Choosing exact pack narrows cleanly
        sm = client.get(f"/api/h5/models/{pid}/published?variant=A&pack=small").json()
        assert sm["needs_scope_selection"] is False
        assert [t["item_id"] for t in sm["tasks"]] == [g_sm["task_id"]]

        # Identical content across two packs -> directly shows content without unnecessary prompt!
        pid2 = _create_product(client, owner, "R4-SAME", "r4same")
        src2 = _upload_bind(client, owner, pid2, "r4s2")
        g_same = _seed_simple_task(client, owner, pid2, src2["binding_id"], prefix="r4cm", title="通用步骤")
        cand2 = client.post(
            f"/api/v1/merchant/products/{pid2}/candidates",
            headers=owner,
            json={
                "request_key": "r4_c2", "base_event_id": None,
                "selected_items": [{"item_id": g_same["task_id"], "rev": 1}],
                "audience_keys": ["STANDARD_DIRECT|zh|A|small|default", "STANDARD_DIRECT|zh|A|large|default"],
            },
        ).json()["snapshot"]
        complete_all_real_trials(client, owner, pid2, cand2, prefix="r4_t2")
        client.post(
            f"/api/v1/merchant/products/{pid2}/publications",
            headers=owner,
            json={"request_key": "r4_p2", "snapshot_id": cand2["snapshot_id"], "manifest_digest": cand2["manifest_digest"], "base_event_id": None, "authorized_name": "王总", "agreed": True},
        )
        direct = client.get(f"/api/h5/models/{pid2}/published?variant=A").json()
        assert direct["needs_scope_selection"] is False
        assert [t["item_id"] for t in direct["tasks"]] == [g_same["task_id"]]

        # Two differing install specs -> asks spec disambiguation (no guessing!)
        pid3 = _create_product(client, owner, "R4-SPEC", "r4spec")
        src3 = _upload_bind(client, owner, pid3, "r4s3")
        g_wall = _seed_simple_task(client, owner, pid3, src3["binding_id"], prefix="r4wl", title="壁挂安装")
        g_cnt = _seed_simple_task(client, owner, pid3, src3["binding_id"], prefix="r4ct", title="台式安装")
        cand3 = client.post(
            f"/api/v1/merchant/products/{pid3}/candidates",
            headers=owner,
            json={
                "request_key": "r4_c3", "base_event_id": None,
                "selected_items": [
                    {"item_id": g_wall["task_id"], "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|A|default|wall"]},
                    {"item_id": g_cnt["task_id"], "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|A|default|counter"]},
                ],
            },
        ).json()["snapshot"]
        complete_all_real_trials(client, owner, pid3, cand3, prefix="r4_t3")
        client.post(
            f"/api/v1/merchant/products/{pid3}/publications",
            headers=owner,
            json={"request_key": "r4_p3", "snapshot_id": cand3["snapshot_id"], "manifest_digest": cand3["manifest_digest"], "base_event_id": None, "authorized_name": "王总", "agreed": True},
        )
        ask_spec = client.get(f"/api/h5/models/{pid3}/published?variant=A").json()
        assert ask_spec["needs_scope_selection"] is True and ask_spec["scope_dimension"] == "spec"
        assert {o["value"] for o in ask_spec["scope_options"]} == {"wall", "counter"}
        wall_ok = client.get(f"/api/h5/models/{pid3}/published?variant=A&spec=wall").json()
        assert wall_ok["needs_scope_selection"] is False and [t["item_id"] for t in wall_ok["tasks"]] == [g_wall["task_id"]]

        # Two variants sharing one pack -> picking variant resolves directly without asking pack!
        pid4 = _create_product(client, owner, "R4-SHAREDPK", "r4shpk")
        src4 = _upload_bind(client, owner, pid4, "r4s4")
        gv1 = _seed_simple_task(client, owner, pid4, src4["binding_id"], prefix="r4v1", title="V1安装")
        gv2 = _seed_simple_task(client, owner, pid4, src4["binding_id"], prefix="r4v2", title="V2安装")
        cand4 = client.post(
            f"/api/v1/merchant/products/{pid4}/candidates",
            headers=owner,
            json={
                "request_key": "r4_c4", "base_event_id": None,
                "selected_items": [
                    {"item_id": gv1["task_id"], "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|V1|std|default"]},
                    {"item_id": gv2["task_id"], "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|V2|std|default"]},
                ],
            },
        ).json()["snapshot"]
        complete_all_real_trials(client, owner, pid4, cand4, prefix="r4_t4")
        client.post(
            f"/api/v1/merchant/products/{pid4}/publications",
            headers=owner,
            json={"request_key": "r4_p4", "snapshot_id": cand4["snapshot_id"], "manifest_digest": cand4["manifest_digest"], "base_event_id": None, "authorized_name": "王总", "agreed": True},
        )
        v1_res = client.get(f"/api/h5/models/{pid4}/published?variant=V1").json()
        assert v1_res["needs_scope_selection"] is False and [t["item_id"] for t in v1_res["tasks"]] == [gv1["task_id"]]


def test_p0_r5_synthetic_trial_rejected_and_cross_account_blocked():
    """P0-R5: Submitting synthetic visited_steps/pass WITHOUT a valid server trial session returns 422."""
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_product(client, owner, "R5-TRIAL", "r5trial")
        src = _upload_bind(client, owner, pid, "r5s")
        g = _seed_simple_task(client, owner, pid, src["binding_id"], prefix="r5", step_count=2)
        cand = client.post(
            f"/api/v1/merchant/products/{pid}/candidates",
            headers=owner,
            json={"request_key": "r5_c1", "base_event_id": None, "selected_items": [{"item_id": g["task_id"], "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]},
        ).json()["snapshot"]
        rc = cand["scope_plan"]["required_trials"][0]

        # Synthetic summary without trial_session_id -> 422!
        fake = client.post(
            f"/api/v1/merchant/products/{pid}/candidates/{cand['snapshot_id']}/checks",
            headers=owner,
            json={
                "request_key": "fake_pass", "manifest_digest": cand["manifest_digest"],
                "audience_key": rc["audience_key"], "case_key": rc["case_key"],
                "executor_kind": "human_trial", "result": "pass",
                "observed": {"trial_mode": "private_interactive", "visited_steps": rc["required_step_ids"], "terminal_state": "completed", "result_choice": "completed"},
            },
        )
        assert fake.status_code == 422

        # Skipping step 1 directly to step 2 -> 422!
        s = client.post(
            f"/api/v1/merchant/products/{pid}/candidates/{cand['snapshot_id']}/trial-sessions",
            headers=owner,
            json={"request_key": "r5_sess", "manifest_digest": cand["manifest_digest"], "audience_key": rc["audience_key"], "case_key": rc["case_key"]},
        ).json()
        skip = client.post(
            f"/api/v1/merchant/products/{pid}/candidates/{cand['snapshot_id']}/trial-sessions/{s['session_id']}/events",
            headers=owner,
            json={"event_type": "advance_step", "payload": {"step_id": "r5_s2"}},
        )
        assert skip.status_code == 422

        # Confirming pass on incomplete session -> 422!
        early = client.post(
            f"/api/v1/merchant/products/{pid}/candidates/{cand['snapshot_id']}/checks",
            headers=owner,
            json={
                "request_key": "early_pass", "manifest_digest": cand["manifest_digest"],
                "audience_key": rc["audience_key"], "case_key": rc["case_key"],
                "executor_kind": "human_trial", "result": "pass",
                "trial_session_id": s["session_id"],
            },
        )
        assert early.status_code == 422

        # CS & cross-account owner rejected on trial session events & checks!
        cs = _login(client, "purespring_cs")
        other = _login(client, "nordheat_boss")
        ev_url = f"/api/v1/merchant/products/{pid}/candidates/{cand['snapshot_id']}/trial-sessions/{s['session_id']}/events"
        assert client.post(ev_url, headers=cs, json={"event_type": "advance_step", "payload": {"step_id": "r5_s1"}}).status_code == 403
        assert client.post(ev_url, headers=other, json={"event_type": "advance_step", "payload": {"step_id": "r5_s1"}}).status_code == 404

        # Unknown-variant trial session returns REAL scope_options & test_scope_choice narrows!
        pid_u = _create_product(client, owner, "R5-UNK", "r5unk")
        src_u = _upload_bind(client, owner, pid_u, "r5us")
        ga = _seed_simple_task(client, owner, pid_u, src_u["binding_id"], prefix="r5ua", title="A款指南", step_count=1)
        gb = _seed_simple_task(client, owner, pid_u, src_u["binding_id"], prefix="r5ub", title="B款指南", step_count=1)
        cand_u = client.post(
            f"/api/v1/merchant/products/{pid_u}/candidates", headers=owner,
            json={
                "request_key": "r5u_c1", "base_event_id": None,
                "selected_items": [
                    {"item_id": ga["task_id"], "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|varA|default|default"]},
                    {"item_id": gb["task_id"], "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|varB|default|default"]},
                ],
            },
        ).json()["snapshot"]
        unk_rc = next(r for r in cand_u["scope_plan"]["required_trials"] if r["path_kind"] == "unknown_variant")
        su = client.post(
            f"/api/v1/merchant/products/{pid_u}/candidates/{cand_u['snapshot_id']}/trial-sessions", headers=owner,
            json={"request_key": "r5u_sess", "manifest_digest": cand_u["manifest_digest"], "audience_key": unk_rc["audience_key"], "case_key": unk_rc["case_key"]},
        ).json()
        assert su["trial_view"]["needs_scope_selection"] is True
        assert {o["value"] for o in su["trial_view"]["scope_options"]} == {"varA", "varB"}
        picked = client.post(
            f"/api/v1/merchant/products/{pid_u}/candidates/{cand_u['snapshot_id']}/trial-sessions/{su['session_id']}/events",
            headers=owner,
            json={"event_type": "test_scope_choice", "payload": {"dimension": "variant", "value": "varA"}},
        ).json()
        assert picked["trial_view"]["needs_scope_selection"] is False
        assert [t["item_id"] for t in picked["trial_view"]["tasks"]] == [ga["task_id"]]

        # Zero TelemetryEvent or ClaimTicket side effects from trial sessions!
        async def _zero_side_effects() -> tuple[int, int]:
            async with AsyncSessionLocal() as db:
                te = len((await db.execute(select(TelemetryEvent).where(TelemetryEvent.model_id.in_([pid, pid_u])))).scalars().all())
                ct = len((await db.execute(select(ClaimTicket).where(ClaimTicket.model_id.in_([pid, pid_u])))).scalars().all())
                return te, ct
        assert asyncio.run(_zero_side_effects()) == (0, 0)


def test_p0_r6_amazon_entry_event_persisted_wrong_channel_rejected_and_deduped():
    """P0-R6: Amazon entry event returns 201 & persists; wrong channel returns 403; retry dedups."""
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_product(client, owner, "R6-AMZ", "r6amz")
        _create_entry(client, owner, pid, "r6directentry", "STANDARD_DIRECT")
        _create_entry(client, owner, pid, "r6amzentry", "AMAZON_PURE_SUPPORT")
        src = _upload_bind(client, owner, pid, "r6s")
        g_dir = _seed_simple_task(client, owner, pid, src["binding_id"], prefix="r6d", title="直销安装", scene="install")
        g_amz = _seed_simple_task(client, owner, pid, src["binding_id"], prefix="r6a", title="Amazon Install", scene="install")

        cand = client.post(
            f"/api/v1/merchant/products/{pid}/candidates",
            headers=owner,
            json={
                "request_key": "r6_c1", "base_event_id": None,
                "selected_items": [
                    {"item_id": g_dir["task_id"], "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|A|default|default"]},
                    {"item_id": g_amz["task_id"], "rev": 1, "audience_keys": ["AMAZON_PURE_SUPPORT|en|B|default|default"]},
                ],
            },
        ).json()["snapshot"]
        complete_all_real_trials(client, owner, pid, cand, prefix="r6_t")
        pub = client.post(
            f"/api/v1/merchant/products/{pid}/publications",
            headers=owner,
            json={"request_key": "r6_p1", "snapshot_id": cand["snapshot_id"], "manifest_digest": cand["manifest_digest"], "base_event_id": None, "authorized_name": "王总", "agreed": True},
        ).json()["publication"]

        # Amazon entry submitting Amazon task -> 201 persisted!
        ok_amz = client.post("/api/h5/events", json={
            "model_id": pid, "entry_code": "r6amzentry", "event_type": "INSTALL_DONE",
            "publication_id": pub["event_id"], "audience_key": "AMAZON_PURE_SUPPORT|en|B|default|default",
            "task_ref": g_amz["task_id"], "result_basis": "user_explicit_confirmed", "client_event_id": "r6_cid_1",
        })
        assert ok_amz.status_code == 201 and ok_amz.json()["deduplicated"] is False

        # Duplicate retry -> deduplicated=True!
        dup_amz = client.post("/api/h5/events", json={
            "model_id": pid, "entry_code": "r6amzentry", "event_type": "INSTALL_DONE",
            "publication_id": pub["event_id"], "audience_key": "AMAZON_PURE_SUPPORT|en|B|default|default",
            "task_ref": g_amz["task_id"], "result_basis": "user_explicit_confirmed", "client_event_id": "r6_cid_1",
        })
        assert dup_amz.status_code == 201 and dup_amz.json()["deduplicated"] is True

        # Wrong channel attempt (Amazon entry claiming Direct audience) -> 403!
        bad_ch = client.post("/api/h5/events", json={
            "model_id": pid, "entry_code": "r6amzentry", "event_type": "INSTALL_DONE",
            "publication_id": pub["event_id"], "audience_key": "STANDARD_DIRECT|zh|A|default|default",
            "task_ref": g_dir["task_id"], "result_basis": "user_explicit_confirmed", "client_event_id": "r6_cid_bad",
        })
        assert bad_ch.status_code == 403


def test_p0_r7_retained_task_with_newer_draft_does_not_block_independent_task_publish():
    """P0-R7: A@r1 published + A_s2@r2 private draft + independent B -> publishing B ONLY succeeds, A stays on r1!"""
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_product(client, owner, "R7-RET", "r7ret")
        src = _upload_bind(client, owner, pid, "r7s")
        ga = _seed_simple_task(client, owner, pid, src["binding_id"], prefix="r7a", title="任务A", step_count=2)

        cand1 = client.post(
            f"/api/v1/merchant/products/{pid}/candidates",
            headers=owner,
            json={"request_key": "r7_c1", "base_event_id": None, "selected_items": [{"item_id": ga["task_id"], "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]},
        ).json()["snapshot"]
        complete_all_real_trials(client, owner, pid, cand1, prefix="r7_t1")
        pub1 = client.post(
            f"/api/v1/merchant/products/{pid}/publications",
            headers=owner,
            json={"request_key": "r7_p1", "snapshot_id": cand1["snapshot_id"], "manifest_digest": cand1["manifest_digest"], "base_event_id": None, "authorized_name": "王总", "agreed": True},
        ).json()["publication"]

        # Create private draft r2 on A's step 2 (NOT selected for publish!)
        client.post(
            f"/api/v1/merchant/products/{pid}/changes",
            headers=owner,
            json={"request_key": "r7_draft_a2", "operations": [
                {"item_id": "r7a_s2", "item_kind": "step", "expected_rev": 1, "payload": {"title": "第2步私稿", "instruction": "未发布的新草稿"}},
            ]},
        )

        # Create independent task B
        gb = _seed_simple_task(client, owner, pid, src["binding_id"], prefix="r7b", title="任务B", step_count=1)

        # Build candidate selecting ONLY B, retaining A@r1
        cand2_res = client.post(
            f"/api/v1/merchant/products/{pid}/candidates",
            headers=owner,
            json={"request_key": "r7_c2", "base_event_id": pub1["event_id"], "selected_items": [{"item_id": gb["task_id"], "rev": 1}], "retain_from_base": True, "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]},
        )
        assert cand2_res.status_code == 200, cand2_res.text
        cand2 = cand2_res.json()["snapshot"]
        assert "r7a_s2" not in cand2["scope_plan"]["selected_dep_heads"]
        assert cand2["scope_plan"]["retained_heads"].get("r7a_s2") == 1

        complete_all_real_trials(client, owner, pid, cand2, prefix="r7_t2")
        pub2 = client.post(
            f"/api/v1/merchant/products/{pid}/publications",
            headers=owner,
            json={"request_key": "r7_p2", "snapshot_id": cand2["snapshot_id"], "manifest_digest": cand2["manifest_digest"], "base_event_id": pub1["event_id"], "authorized_name": "王总", "agreed": True},
        )
        assert pub2.status_code == 200, pub2.text

        # Live readback: BOTH A and B live, A_s2 still shows r1 (NOT draft r2)!
        live = client.get(f"/api/h5/models/{pid}/published").json()
        assert live["items"]["r7a_s2"]["rev"] == 1
        assert live["items"]["r7a_s2"]["payload"]["title"] == "第2步"
        assert gb["task_id"] in {t["item_id"] for t in live["tasks"]}
        # And A's r2 private draft still exists untouched in /work!
        work_items = {it["item_id"]: it for it in client.get(f"/api/v1/merchant/products/{pid}/work", headers=owner).json()["items"]}
        assert work_items["r7a_s2"]["head_rev"] == 2
        assert work_items["r7a_s2"]["revision"]["payload"]["title"] == "第2步私稿"

        # Editing an unrelated draft C does NOT block publishing B2; editing B2's dep step DOES block (409)!
        pub2_ev = pub2.json()["publication"]["event_id"]
        client.post(f"/api/v1/merchant/products/{pid}/changes", headers=owner, json={
            "request_key": "r7_unrel_c", "operations": [{"item_id": "r7_unrel", "item_kind": "step", "expected_rev": 0, "payload": {"title": "无关草稿", "instruction": "无关"}}],
        })
        cand3 = client.post(f"/api/v1/merchant/products/{pid}/candidates", headers=owner, json={
            "request_key": "r7_c3", "base_event_id": pub2_ev, "selected_items": [{"item_id": gb["task_id"], "rev": 1}], "retain_from_base": True, "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"],
        }).json()["snapshot"]
        complete_all_real_trials(client, owner, pid, cand3, prefix="r7_t3")
        client.post(f"/api/v1/merchant/products/{pid}/changes", headers=owner, json={
            "request_key": "r7_unrel_c2", "operations": [{"item_id": "r7_unrel", "item_kind": "step", "expected_rev": 1, "payload": {"title": "无关草稿v2", "instruction": "无关"}}],
        })
        # Mutate B's own dependency step r7b_s1 -> publish blocked (409)!
        client.post(f"/api/v1/merchant/products/{pid}/changes", headers=owner, json={
            "request_key": "r7_drift_b1", "operations": [{"item_id": "r7b_s1", "item_kind": "step", "expected_rev": 1, "payload": {"title": "B步骤修改", "instruction": "冻结后变化"}}],
        })
        blk_b = client.post(f"/api/v1/merchant/products/{pid}/publications", headers=owner, json={
            "request_key": "r7_p3_blk", "snapshot_id": cand3["snapshot_id"], "manifest_digest": cand3["manifest_digest"], "base_event_id": pub2_ev, "authorized_name": "王总", "agreed": True,
        })
        assert blk_b.status_code == 409

        # Same slice conflicting revisions of shared fact r7a_s2 (retained r1 vs selected task referencing r2) -> 422!
        _approve(client, owner, pid, [("r7a_s2", 2, "tech", [])], key="r7_s2_try_noop", action="comment") if False else None
        conflict_cand = client.post(f"/api/v1/merchant/products/{pid}/candidates", headers=owner, json={
            "request_key": "r7_conflict_c", "base_event_id": pub2_ev,
            "selected_items": [{"item_id": "r7a_s2", "rev": 2}],
            "retain_from_base": False,
            "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"],
        })
        # Even better: test explicit conflicting selected_items for same item_id/slice -> 422!
        dup_conflict = client.post(f"/api/v1/merchant/products/{pid}/candidates", headers=owner, json={
            "request_key": "r7_conflict_dup", "base_event_id": pub2_ev,
            "selected_items": [
                {"item_id": "r7a_s2", "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]},
                {"item_id": "r7a_s2", "rev": 2, "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]},
            ],
            "retain_from_base": True,
        })
        assert dup_conflict.status_code == 422
        assert conflict_cand.status_code == 422


def test_r3_same_object_two_revisions_remain_scoped_through_reads_and_events():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_product(client, owner, "PACKAGE-R3", "pkgqa3")
        merchant = f"/api/v1/merchant/products/{pid}"
        public = f"/api/h5/models/{pid}"
        src = _upload_bind(client, owner, pid, "pkg_proof")
        colors = [_make_png("#2563eb"), _make_png("#be123c")]
        images = [
            _upload_bind(client, owner, pid, f"pkg_img_{i}", filename=f"panel{i}.png", content=raw,
                         rights=["internal_read", "display_copy", "public_display"])
            for i, raw in enumerate(colors)
        ]
        task = _seed_simple_task(client, owner, pid, src["binding_id"], prefix="pkg",
                                 media_id="pkg_panel", media_bid=images[0]["binding_id"])
        first_scope = "STANDARD_DIRECT|zh|A|home|default"
        second_scope = "STANDARD_DIRECT|zh|A|office|default"

        def release(key, scope, task_rev, base=None):
            selected = [{"item_id": task["task_id"], "rev": task_rev, "audience_keys": [scope]}]
            r = client.post(merchant + "/candidates", headers=owner, json={
                "request_key": f"pkg_freeze_{key}", "base_event_id": base,
                "selected_items": selected, "retain_from_base": True,
            })
            assert r.status_code == 200, r.text
            snap = r.json()["snapshot"]
            complete_all_real_trials(client, owner, pid, snap, prefix=f"pkg_{key}")
            r = client.post(merchant + "/publications", headers=owner, json={
                "request_key": f"pkg_pub_{key}", "base_event_id": base, "snapshot_id": snap["snapshot_id"],
                "manifest_digest": snap["manifest_digest"], "authorized_name": "复核", "agreed": True,
            })
            assert r.status_code == 200, r.text

        release("first", first_scope, 1)
        base = client.get(public + "/published").json()["event_id"]
        proof = {
            "field_code": "ROOT", "source_role": "manufacturer_doc", "binding_id": src["binding_id"],
            "grant_rev": 1, "originator": "测试工程部", "statement": "确认两套面板",
        }
        step1, step2 = task["step_ids"]
        r = client.post(merchant + "/changes", headers=owner, json={
            "request_key": "pkg_second",
            "operations": [
                {"item_id": "pkg_panel", "item_kind": "media", "expected_rev": 1,
                 "copy_binding_id": images[1]["binding_id"], "copy_grant_rev": 1,
                 "payload": {"title": "办公面板", "media_type": "image"}, "evidence": [proof]},
                {"item_id": step1, "item_kind": "step", "expected_rev": 1,
                 "payload": {"title": "办公版第1步", "instruction": "确认红色标记"},
                 "refs": [{"slot": "media", "target_id": "pkg_panel", "target_rev": 2, "role": "dependency"}],
                 "evidence": [proof]},
                {"item_id": task["task_id"], "item_kind": "task", "expected_rev": 1,
                 "payload": {"title": "标准安装", "goal": "完成 标准安装", "scene": "install"},
                 "refs": [
                     {"slot": "steps", "target_id": step1, "target_rev": 2, "role": "dependency", "position": 0},
                     {"slot": "steps", "target_id": step2, "target_rev": 1, "role": "dependency", "position": 1},
                     {"slot": "failure_exit", "target_id": task["exit_id"], "target_rev": 1, "role": "navigation"},
                 ], "evidence": [proof]},
            ],
        })
        assert r.status_code == 200, r.text
        evs = {row["item_id"]: row["evidence_ids"] for row in r.json()["applied"]}
        _approve(client, owner, pid, [
            ("pkg_panel", 2, "ops", evs["pkg_panel"]), (step1, 2, "tech", evs[step1]),
            (task["task_id"], 2, "tech", evs[task["task_id"]]), (task["task_id"], 2, "ops", []),
        ], key="pkg_approve_second")
        release("second", second_scope, 2, base)

        unknown = client.get(public + "/published").json()
        assert unknown["scope_dimension"] == "pack"
        assert unknown["tasks"] == []
        assert unknown["has_scoped_tasks"] is True
        rejected = client.post("/api/h5/events", json={
            "model_id": pid, "event_type": "INSTALL_DONE", "publication_id": unknown["event_id"],
            "task_ref": task["task_id"], "client_event_id": "ambiguous-task",
        })
        assert rejected.status_code == 409
        for pack, raw in zip(("home", "office"), colors, strict=True):
            view = client.get(public + "/published", params={"pack": pack, "lang": "de"}).json()
            assert view["lang"] == "zh"
            assert len(view["tasks"][0]["refs"]) == 3
            picture = client.get(view["items"]["pkg_panel"]["payload"]["public_url"])
            assert picture.status_code == 200, picture.text
            assert picture.content == raw

        _approve(client, owner, pid, [(step1, 1, "tech", [])], key="pkg_withdraw_home", action="withdraw")
        assert client.get(public + "/published?pack=home").status_code == 409
        assert client.get(public + "/published?pack=office").status_code == 200


def test_r3_permission_start_gap_and_trial_withdrawal_are_rechecked():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_product(client, owner, "VALIDITY-R3", "validqa3")
        merchant = f"/api/v1/merchant/products/{pid}"
        public = f"/api/h5/models/{pid}"
        image = _upload_bind(client, owner, pid, "start_image", filename="panel.png", content=_make_png(),
                             rights=["internal_read", "display_copy", "public_display"])
        task = _seed_simple_task(client, owner, pid, image["binding_id"], prefix="gap",
                                 media_id="gap_panel", media_bid=image["binding_id"])
        r = client.post(merchant + "/candidates", headers=owner, json={
            "request_key": "gap_freeze", "selected_items": [{"item_id": task["task_id"], "rev": 1}],
        })
        assert r.status_code == 200, r.text
        snap = r.json()["snapshot"]
        complete_all_real_trials(client, owner, pid, snap, prefix="gap")
        r = client.post(merchant + "/publications", headers=owner, json={
            "request_key": "gap_pub", "snapshot_id": snap["snapshot_id"], "manifest_digest": snap["manifest_digest"],
            "authorized_name": "复核", "agreed": True,
        })
        assert r.status_code == 200, r.text
        media_url = public + "/media/gap_panel"
        assert client.get(media_url).status_code == 200
        rules = f"/api/v1/merchant/sources/{image['source_id']}/bindings"
        for rev, days in ((1, 1), (2, -1)):
            r = client.post(rules, headers=owner, json={
                "request_key": f"gap_{rev}", "version_no": 1, "decision": "restrict",
                "binding_id": image["binding_id"], "expected_grant_rev": rev,
                "rights": ["internal_read", "display_copy", "public_display"],
                "valid_from": (datetime.now(timezone.utc) + timedelta(days=days)).isoformat(),
            })
            assert r.status_code == 200, r.text
        assert client.get(media_url).status_code == 403

        simple = _upload_bind(client, owner, pid, "trial_proof")
        task2 = _seed_simple_task(client, owner, pid, simple["binding_id"], prefix="tw")
        r = client.post(merchant + "/candidates", headers=owner, json={
            "request_key": "trial_freeze", "base_event_id": asyncio.run(_current_event(pid)),
            "retain_from_base": False, "selected_items": [{"item_id": task2["task_id"]}],
        })
        assert r.status_code == 200, r.text
        snap = r.json()["snapshot"]
        case = snap["scope_plan"]["required_trials"][0]
        root = f"{merchant}/candidates/{snap['snapshot_id']}"
        session = client.post(root + "/trial-sessions", headers=owner, json={
            "request_key": "trial_pre_withdraw", "manifest_digest": snap["manifest_digest"],
            "audience_key": case["audience_key"], "case_key": case["case_key"],
        })
        assert session.status_code == 200, session.text
        event_url = f"{root}/trial-sessions/{session.json()['session_id']}/events"
        first, second = task2["step_ids"]
        assert client.post(event_url, headers=owner, json={
            "event_type": "advance_step", "payload": {"step_id": first},
        }).status_code == 200
        _approve(client, owner, pid, [(second, 1, "tech", [])], key="trial_wd", action="withdraw")
        assert client.post(event_url, headers=owner, json={
            "event_type": "advance_step", "payload": {"step_id": second},
        }).status_code == 409


async def _current_event(pid: str) -> str:
    async with AsyncSessionLocal() as db:
        return (await db.get(ProductModel, pid)).state_event_id
