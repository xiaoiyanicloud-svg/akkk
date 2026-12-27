from __future__ import annotations

import asyncio
from pathlib import Path
import sqlite3

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete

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
        await db.execute(delete(Publication))
        await db.execute(delete(ReleaseCheck))
        await db.execute(delete(ReleaseMember))
        await db.execute(delete(ReleaseSnapshot))
        await db.execute(delete(ReviewDecision))
        await db.execute(delete(EvidenceLink))
        await db.execute(delete(ExtractionChunk))
        await db.execute(delete(RevisionRef))
        await db.execute(delete(ItemRevision))
        await db.execute(delete(ProfileItem))
        await db.execute(delete(SourceBinding))
        await db.execute(delete(SourceVersion))
        await db.execute(delete(ProductEntry))
        await db.execute(delete(ClaimTicket))
        await db.execute(delete(TelemetryEvent))
        await db.execute(delete(ProductModel))
        await db.execute(delete(MerchantUser))
        await db.execute(delete(Merchant))
        await db.commit()
        await seed_default_merchants_if_empty(db)
        await source_inbox_svc.sync_all_legacy_product_entries(db)


@pytest.fixture(autouse=True)
def clean_e2_env(tmp_path, monkeypatch):
    monkeypatch.setattr(guide_materials, "MATERIAL_ROOT", tmp_path / "guide-materials")
    monkeypatch.setattr(source_inbox_svc, "PRIVATE_SOURCES_DIR", tmp_path / "private-sources")
    soft_limiter.reset()
    asyncio.run(_reset_db())
    yield
    soft_limiter.reset()


def _login(client: TestClient, username: str, password: str = "akkk2026") -> dict[str, str]:
    res = client.post("/api/merchant/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _make_pdf_bytes() -> bytes:
    return b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n"


def test_e2_schema_has_exact_13_tables():
    db_file = Path(__file__).resolve().parent / ".test_akkk.db"
    conn = sqlite3.connect(db_file)
    tables = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    }
    conn.close()
    assert tables == {
        "merchants",
        "merchant_users",
        "product_models",
        "telemetry_events",
        "claim_tickets",
        "product_entries",
        "source_versions",
        "source_bindings",
        "profile_items",
        "item_revisions",
        "revision_refs",
        "evidence_links",
        "review_decisions",
        "release_snapshots",
        "release_members",
        "release_checks",
        "publications",
        "extraction_chunks",
    }


def test_e2_manual_task_flow_isolation_and_permissions():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        other = _login(client, "nordheat_boss")

        live_before = client.get("/api/h5/models/ro600").json()

        assert client.get("/api/v1/merchant/products/ro600/work").status_code == 401
        assert client.get("/api/v1/merchant/products/ro600/work", headers=other).status_code == 404

        up = client.post(
            "/api/v1/merchant/sources",
            headers=owner,
            data={"receipt_key": "e2_src_1"},
            files={"file": ("packing.pdf", _make_pdf_bytes())},
        )
        assert up.status_code == 200
        sv = up.json()["receipt"]
        bnd = client.post(
            f"/api/v1/merchant/sources/{sv['source_id']}/bindings",
            headers=owner,
            json={
                "version_no": 1,
                "request_key": "e2_bnd_1",
                "decision": "grant",
                "product_id": "ro600",
                "purpose_tags": ["manual", "operation"],
                "rights": ["internal_read"],
            },
        )
        assert bnd.status_code == 200
        bid = bnd.json()["binding"]["binding_id"]

        payload_ops = [
            {
                "item_id": "itm_pack_k2",
                "item_kind": "pack_line",
                "expected_rev": 0,
                "payload": {"title": "K2 附件袋蓝色卡扣", "quantity": 3, "unit": "个", "delivery_form": "散装"},
                "evidence": [
                    {
                        "field_code": "F050",
                        "member_key": "root",
                        "binding_id": bid,
                        "grant_rev": 1,
                        "locator": {"type": "table", "header": "数量", "cell": "第3行", "page": 2},
                        "excerpt": "附件袋 3 个",
                        "source_role": "manufacturer_doc",
                        "stance": "support",
                    }
                ],
            },
            {
                "item_id": "itm_step_1",
                "item_kind": "step",
                "expected_rev": 0,
                "payload": {"title": "逆时针拧下旧滤芯", "instruction": "先关进水阀再逆时针旋出", "success_check": "滤芯完整取下且无滴水"},
                "evidence": [
                    {
                        "field_code": "ROOT",
                        "source_role": "manufacturer_reply",
                        "originator": "王工（技术）",
                        "statement": "确认先关阀后旋出",
                    }
                ],
            },
            {
                "item_id": "itm_srv_cs",
                "item_kind": "service",
                "expected_rev": 0,
                "payload": {"title": "联系原下单店铺客服", "text": "携带已试步骤摘要转人工处理"},
            },
            {
                "item_id": "itm_task_filter",
                "item_kind": "task",
                "expected_rev": 0,
                "payload": {"title": "我要换滤芯", "goal": "安全更换滤芯并核对结果"},
                "refs": [
                    {"slot": "steps", "target_id": "itm_step_1", "role": "dependency", "position": 0},
                    {"slot": "pack_lines", "target_id": "itm_pack_k2", "role": "dependency", "position": 0},
                    {"slot": "failure_exit", "target_id": "itm_srv_cs", "role": "navigation", "position": 0},
                ],
            },
        ]

        chg = client.post(
            "/api/v1/merchant/products/ro600/changes",
            headers=owner,
            json={"request_key": "e2_chg_batch_1", "reason": "手工建立换滤芯任务", "operations": payload_ops},
        )
        assert chg.status_code == 200, chg.text
        assert chg.json()["draft_revision"] == 1
        assert len(chg.json()["applied"]) == 4

        replay = client.post(
            "/api/v1/merchant/products/ro600/changes",
            headers=owner,
            json={"request_key": "e2_chg_batch_1", "reason": "手工建立换滤芯任务", "operations": payload_ops},
        )
        assert replay.status_code == 200 and replay.json()["idempotent_replay"] is True

        conflict_key = client.post(
            "/api/v1/merchant/products/ro600/changes",
            headers=owner,
            json={
                "request_key": "e2_chg_batch_1",
                "operations": [{"item_kind": "service", "expected_rev": 0, "payload": {"title": "diff"}}],
            },
        )
        assert conflict_key.status_code == 409

        pv = client.get("/api/v1/merchant/products/ro600/tasks/itm_task_filter/preview", headers=owner)
        assert pv.status_code == 200
        assert pv.headers["cache-control"] == "private, no-store"
        assert pv.json()["publishable"] is False
        assert pv.json()["steps"][0]["title"] == "逆时针拧下旧滤芯"
        assert client.get("/api/v1/merchant/products/ro600/tasks/itm_task_filter/preview").status_code == 401

        # Public H5 config MUST remain 100% untouched (A03 isolation)
        live_after = client.get("/api/h5/models/ro600").json()
        assert live_after == live_before

        # Product with ProfileItems cannot be hard-deleted (409)
        assert client.delete("/api/v1/merchant/products/ro600", headers=owner).status_code == 409


def test_e2_concurrency_noop_cycle_rejection_and_impact_analysis():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")

        client.post(
            "/api/v1/merchant/products/ro600/changes",
            headers=owner,
            json={
                "request_key": "cyc_init",
                "operations": [
                    {"item_id": "itm_a", "item_kind": "step", "expected_rev": 0, "payload": {"title": "A"}},
                    {"item_id": "itm_b", "item_kind": "task", "expected_rev": 0, "payload": {"title": "B"}, "refs": [
                        {"slot": "steps", "target_id": "itm_a", "role": "dependency", "position": 0}
                    ]},
                ],
            },
        )

        noop = client.post(
            "/api/v1/merchant/products/ro600/changes",
            headers=owner,
            json={
                "request_key": "noop_1",
                "operations": [{"item_id": "itm_a", "item_kind": "step", "expected_rev": 1, "payload": {"title": "A"}}],
            },
        )
        assert noop.status_code == 200
        assert noop.json()["applied"] == []
        assert len(noop.json()["unchanged"]) == 1

        ok_a2 = client.post(
            "/api/v1/merchant/products/ro600/changes",
            headers=owner,
            json={
                "request_key": "upd_a2",
                "operations": [{"item_id": "itm_a", "item_kind": "step", "expected_rev": 1, "payload": {"title": "A-v2"}}],
            },
        )
        assert ok_a2.status_code == 200 and ok_a2.json()["applied"][0]["rev"] == 2

        work_b = client.get("/api/v1/merchant/products/ro600/work?item_id=itm_b", headers=owner).json()["items"][0]
        assert work_b["refs"][0]["target_rev"] == 1

        stale = client.post(
            "/api/v1/merchant/products/ro600/changes",
            headers=owner,
            json={
                "request_key": "upd_a_stale",
                "operations": [{"item_id": "itm_a", "item_kind": "step", "expected_rev": 1, "payload": {"title": "conflict"}}],
            },
        )
        assert stale.status_code == 409

        cyc = client.post(
            "/api/v1/merchant/products/ro600/changes",
            headers=owner,
            json={
                "request_key": "upd_cycle",
                "operations": [
                    {
                        "item_id": "itm_a",
                        "item_kind": "step",
                        "expected_rev": 2,
                        "payload": {"title": "A-v3"},
                        "refs": [{"slot": "dep", "target_id": "itm_b", "target_rev": 1, "role": "dependency", "position": 0}],
                    }
                ],
            },
        )
        assert cyc.status_code == 422
        assert "循环" in cyc.json()["detail"]

        imp = client.get("/api/v1/merchant/products/ro600/impact?item_id=itm_a&rev=1", headers=owner)
        assert imp.status_code == 200
        assert any(x["item_id"] == "itm_b" and x["rev"] == 1 for x in imp.json()["affected_draft_items"])


def test_e2_decisions_source_role_gate_withdraw_and_invalid_locator():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")

        bad_loc = client.post(
            "/api/v1/merchant/products/ro600/changes",
            headers=owner,
            json={
                "request_key": "bad_loc_1",
                "operations": [{
                    "item_id": "itm_bad",
                    "item_kind": "spec",
                    "expected_rev": 0,
                    "payload": {"title": "坏定位"},
                    "evidence": [{
                        "field_code": "ROOT",
                        "source_role": "manufacturer_reply",
                        "originator": "王工",
                        "statement": "test",
                        "locator": {"type": "pdf", "page": 0},
                    }],
                }],
            },
        )
        assert bad_loc.status_code == 422

        created = client.post(
            "/api/v1/merchant/products/ro600/changes",
            headers=owner,
            json={
                "request_key": "cs_only_1",
                "operations": [{
                    "item_id": "itm_p1",
                    "item_kind": "part",
                    "expected_rev": 0,
                    "payload": {"title": "蓝色卡扣"},
                    "evidence": [
                        {
                            "field_code": "ROOT",
                            "source_role": "customer_quote",
                            "originator": "买家评论",
                            "statement": "我觉得箱里应该是 3 个卡扣",
                        },
                        {
                            "field_code": "ROOT",
                            "source_role": "manufacturer_reply",
                            "originator": "李主管（仓储）",
                            "statement": "核对出库单为散装 2 个",
                        },
                    ],
                }],
            },
        )
        assert created.status_code == 200
        ev_quote, ev_mfg = created.json()["applied"][0]["evidence_ids"]

        bad_dec = client.post(
            "/api/v1/merchant/products/ro600/decisions",
            headers=owner,
            json={
                "request_key": "dec_bad_1",
                "decisions": [{
                    "item_id": "itm_p1",
                    "rev": 1,
                    "duty": "warehouse",
                    "action": "approve",
                    "business_person": "李主管",
                    "evidence_set": [ev_quote],
                }],
            },
        )
        assert bad_dec.status_code == 422

        ok_dec = client.post(
            "/api/v1/merchant/products/ro600/decisions",
            headers=owner,
            json={
                "request_key": "dec_ok_1",
                "decisions": [{
                    "item_id": "itm_p1",
                    "rev": 1,
                    "duty": "warehouse",
                    "action": "approve",
                    "business_person": "李主管",
                    "evidence_set": [ev_mfg],
                }],
            },
        )
        assert ok_dec.status_code == 200
        dec1_id = ok_dec.json()["decisions"][0]["decision_id"]

        wd = client.post(
            "/api/v1/merchant/products/ro600/decisions",
            headers=owner,
            json={
                "request_key": "dec_wd_1",
                "decisions": [{
                    "item_id": "itm_p1",
                    "rev": 1,
                    "duty": "warehouse",
                    "action": "withdraw",
                    "business_person": "李主管",
                    "evidence_set": [ev_mfg],
                    "expected_prev_decision_id": dec1_id,
                    "reason": "发现新包装差异，撤回旧核准",
                }],
            },
        )
        assert wd.status_code == 200
        assert wd.json()["decisions"][0]["round_no"] == 2
        assert wd.json()["decisions"][0]["supersedes_id"] == dec1_id

        work = client.get("/api/v1/merchant/products/ro600/work?item_id=itm_p1", headers=owner).json()["items"][0]
        assert work["approval"]["status"] == "withdrawn"
