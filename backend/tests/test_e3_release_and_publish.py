from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3

from fastapi.testclient import TestClient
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
def clean_e3_env(tmp_path, monkeypatch):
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


def _seed_approved_task_graph(client: TestClient, owner: dict[str, str], product_id: str = "ro600") -> dict[str, str]:
    """Create approved step + service exit + task + optional source binding."""
    up = client.post(
        "/api/v1/merchant/sources",
        headers=owner,
        data={"receipt_key": f"e3_src_{product_id}"},
        files={"file": ("spec.pdf", b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n")},
    )
    assert up.status_code == 200
    sv = up.json()["receipt"]
    bnd = client.post(
        f"/api/v1/merchant/sources/{sv['source_id']}/bindings",
        headers=owner,
        json={
            "version_no": 1,
            "request_key": f"e3_bnd_{product_id}",
            "decision": "grant",
            "product_id": product_id,
            "purpose_tags": ["operation"],
            "rights": ["internal_read"],
        },
    )
    assert bnd.status_code == 200
    bid = bnd.json()["binding"]["binding_id"]

    chg = client.post(
        f"/api/v1/merchant/products/{product_id}/changes",
        headers=owner,
        json={
            "request_key": f"e3_init_{product_id}",
            "operations": [
                {
                    "item_id": "itm_step_reset",
                    "item_kind": "step",
                    "expected_rev": 0,
                    "payload": {"title": "长按复位键 3 秒", "instruction": "指示灯闪蓝后松开"},
                    "evidence": [
                        {
                            "field_code": "ROOT",
                            "binding_id": bid,
                            "grant_rev": 1,
                            "locator": {"type": "pdf", "page": 1},
                            "excerpt": "长按 3 秒复位",
                            "source_role": "manufacturer_doc",
                        }
                    ],
                },
                {
                    "item_id": "itm_exit_cs",
                    "item_kind": "service",
                    "expected_rev": 0,
                    "payload": {"title": "联系原渠道客服", "text": "携带已试记录交接"},
                    "evidence": [
                        {
                            "field_code": "ROOT",
                            "source_role": "manufacturer_reply",
                            "originator": "售后主管",
                            "statement": "原渠道客服接待",
                        }
                    ],
                },
                {
                    "item_id": "itm_task_daily",
                    "item_kind": "task",
                    "expected_rev": 0,
                    "payload": {"title": "日常换芯复位", "goal": "清除换芯提示灯"},
                    "refs": [
                        {"slot": "steps", "target_id": "itm_step_reset", "role": "dependency", "position": 0},
                        {"slot": "failure_exit", "target_id": "itm_exit_cs", "role": "navigation", "position": 0},
                    ],
                    "evidence": [
                        {
                            "field_code": "ROOT",
                            "source_role": "manufacturer_reply",
                            "originator": "王工",
                            "statement": "确认日常复位流程",
                        }
                    ],
                },
            ],
        },
    )
    assert chg.status_code == 200, chg.text
    ev_map = {a["item_id"]: a["evidence_ids"] for a in chg.json()["applied"]}

    dec = client.post(
        f"/api/v1/merchant/products/{product_id}/decisions",
        headers=owner,
        json={
            "request_key": f"e3_dec_{product_id}",
            "decisions": [
                {"item_id": "itm_step_reset", "rev": 1, "duty": "tech", "action": "approve", "business_person": "王工", "evidence_set": ev_map["itm_step_reset"]},
                {"item_id": "itm_exit_cs", "rev": 1, "duty": "after_sales", "action": "approve", "business_person": "赵主管", "evidence_set": ev_map["itm_exit_cs"]},
                {"item_id": "itm_task_daily", "rev": 1, "duty": "tech", "action": "approve", "business_person": "王工", "evidence_set": ev_map["itm_task_daily"]},
                {"item_id": "itm_task_daily", "rev": 1, "duty": "ops", "action": "approve", "business_person": "陈运营", "evidence_set": []},
            ],
        },
    )
    assert dec.status_code == 200, dec.text
    return {"source_id": sv["source_id"], "binding_id": bid, "step_dec_id": dec.json()["decisions"][0]["decision_id"]}


def test_e3_schema_has_exact_17_tables():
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


def test_e3_blocks_conflicting_shared_revisions_in_same_slice():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        _seed_approved_task_graph(client, owner)

        # Create step@r2 + fault task referencing step@r2 (while daily task still pins step@r1!)
        c2 = client.post(
            "/api/v1/merchant/products/ro600/changes",
            headers=owner,
            json={
                "request_key": "e3_step_v2",
                "operations": [
                    {
                        "item_id": "itm_step_reset",
                        "item_kind": "step",
                        "expected_rev": 1,
                        "payload": {"title": "长按复位键 5 秒", "instruction": "新版时长"},
                        "evidence": [
                            {"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "王工", "statement": "改为 5 秒"}
                        ],
                    },
                    {
                        "item_id": "itm_task_fault",
                        "item_kind": "task",
                        "expected_rev": 0,
                        "payload": {"title": "故障复位", "goal": "排障用"},
                        "refs": [
                            {"slot": "steps", "target_id": "itm_step_reset", "target_rev": 2, "role": "dependency", "position": 0},
                            {"slot": "failure_exit", "target_id": "itm_exit_cs", "target_rev": 1, "role": "navigation", "position": 0},
                        ],
                        "evidence": [
                            {"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "王工", "statement": "排障流程"}
                        ],
                    },
                ],
            },
        )
        assert c2.status_code == 200, c2.text
        evs = {a["item_id"]: a["evidence_ids"] for a in c2.json()["applied"]}
        client.post(
            "/api/v1/merchant/products/ro600/decisions",
            headers=owner,
            json={
                "request_key": "e3_dec_v2",
                "decisions": [
                    {"item_id": "itm_step_reset", "rev": 2, "duty": "tech", "action": "approve", "business_person": "王工", "evidence_set": evs["itm_step_reset"]},
                    {"item_id": "itm_task_fault", "rev": 1, "duty": "tech", "action": "approve", "business_person": "王工", "evidence_set": evs["itm_task_fault"]},
                    {"item_id": "itm_task_fault", "rev": 1, "duty": "ops", "action": "approve", "business_person": "陈运营", "evidence_set": []},
                ],
            },
        )

        # Attempting to freeze both daily (step@r1) and fault (step@r2) in the SAME audience slice MUST fail 422!
        cand_bad = client.post(
            "/api/v1/merchant/products/ro600/candidates",
            headers=owner,
            json={
                "request_key": "snp_conflict",
                "base_event_id": None,
                "selected_items": [
                    {"item_id": "itm_task_daily", "rev": 1},
                    {"item_id": "itm_task_fault", "rev": 1},
                ],
            },
        )
        assert cand_bad.status_code == 422
        assert "冲突修订" in cand_bad.json()["detail"]


def test_e3_full_publish_concurrency_suspend_revoke_and_restore():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        other = _login(client, "nordheat_boss")
        refs = _seed_approved_task_graph(client, owner)

        # Not yet published under V1.0 snapshot -> 404
        assert client.get("/api/h5/models/ro600/published").status_code == 404

        # Build candidate A
        c_res = client.post(
            "/api/v1/merchant/products/ro600/candidates",
            headers=owner,
            json={
                "request_key": "snp_a",
                "base_event_id": None,
                "selected_items": [{"item_id": "itm_task_daily", "rev": 1}],
                "audience_keys": ["STANDARD_DIRECT|zh|v1|default|default"],
            },
        )
        assert c_res.status_code == 200, c_res.text
        snap_a = c_res.json()["snapshot"]
        assert snap_a["members_count"] == 3

        # Build competing candidate B from same base (tests A06)
        c_b = client.post(
            "/api/v1/merchant/products/ro600/candidates",
            headers=owner,
            json={
                "request_key": "snp_b",
                "base_event_id": None,
                "selected_items": [{"item_id": "itm_task_daily", "rev": 1}],
                "audience_keys": ["STANDARD_DIRECT|zh|v2|default|default"],
            },
        )
        assert c_b.status_code == 200
        snap_b = c_b.json()["snapshot"]

        # Candidate preview is strictly owner-only
        assert client.get(f"/api/v1/merchant/products/ro600/candidates/{snap_a['snapshot_id']}/preview").status_code == 401
        assert client.get(f"/api/v1/merchant/products/ro600/candidates/{snap_a['snapshot_id']}/preview", headers=other).status_code == 404
        assert client.get(f"/api/v1/merchant/products/ro600/candidates/{snap_a['snapshot_id']}/preview", headers=owner).status_code == 200

        # Public endpoint ignores ?snapshot_id=
        assert client.get(f"/api/h5/models/ro600/published?snapshot_id={snap_a['snapshot_id']}").status_code == 404

        # Cannot spoof system_auto check
        bad_chk = client.post(
            f"/api/v1/merchant/products/ro600/candidates/{snap_a['snapshot_id']}/checks",
            headers=owner,
            json={
                "request_key": "chk_fake",
                "manifest_digest": snap_a["manifest_digest"],
                "audience_key": "STANDARD_DIRECT|zh|v1|default|default",
                "case_key": "fake",
                "executor_kind": "system_auto",
                "result": "pass",
            },
        )
        assert bad_chk.status_code == 422

        # Cannot publish without human_trial pass
        no_trial = client.post(
            "/api/v1/merchant/products/ro600/publications",
            headers=owner,
            json={
                "request_key": "pub_no_trial",
                "snapshot_id": snap_a["snapshot_id"],
                "manifest_digest": snap_a["manifest_digest"],
                "base_event_id": None,
                "authorized_name": "王总",
                "statement_version": "v1.0",
                "agreed": True,
            },
        )
        assert no_trial.status_code == 422

        # Record REAL server-persisted interactive trial sessions for ALL required cases of both candidates
        from tests.trial_test_helper import complete_all_real_trials
        for sn, prefix in [(snap_a, "chk_a"), (snap_b, "chk_b")]:
            complete_all_real_trials(client, owner, "ro600", sn, prefix=prefix)

        # Cannot publish without agreed=True
        assert client.post(
            "/api/v1/merchant/products/ro600/publications",
            headers=owner,
            json={
                "request_key": "pub_no_agree",
                "snapshot_id": snap_a["snapshot_id"],
                "manifest_digest": snap_a["manifest_digest"],
                "base_event_id": None,
                "authorized_name": "王总",
                "statement_version": "v1.0",
                "agreed": False,
            },
        ).status_code == 422

        # Publish candidate A -> release_no=1
        pub_a = client.post(
            "/api/v1/merchant/products/ro600/publications",
            headers=owner,
            json={
                "request_key": "pub_a_1",
                "snapshot_id": snap_a["snapshot_id"],
                "manifest_digest": snap_a["manifest_digest"],
                "base_event_id": None,
                "authorized_name": "王总",
                "authorization_ref": "AUTH-2026-001",
                "statement_version": "v1.0",
                "agreed": True,
            },
        )
        assert pub_a.status_code == 200, pub_a.text
        pub1 = pub_a.json()["publication"]
        assert pub1["release_no"] == 1
        impact = "/api/v1/merchant/products/ro600/impact"
        def current(**params):
            return client.get(impact, headers=owner, params=params).json()["published_members"]
        rows = current(item_id="itm_task_daily", rev=1)
        assert rows and all(x["event_id"] == pub1["event_id"] and x["available"] for x in rows)
        assert not current(item_id="itm_task_daily", rev=2)
        assert current(binding_id=refs["binding_id"], grant_rev=1)
        assert not current(binding_id=refs["binding_id"], grant_rev=2)
        assert client.get(impact, headers=other, params={"item_id":"itm_task_daily"}).status_code == 404

        # Competing candidate B from stale base -> 409 (A06)
        pub_b = client.post(
            "/api/v1/merchant/products/ro600/publications",
            headers=owner,
            json={
                "request_key": "pub_b_1",
                "snapshot_id": snap_b["snapshot_id"],
                "manifest_digest": snap_b["manifest_digest"],
                "base_event_id": None,
                "authorized_name": "王总",
                "statement_version": "v1.0",
                "agreed": True,
            },
        )
        assert pub_b.status_code == 409

        # Expire snapshot A in DB -> idempotent replay of pub_a_1 STILL returns release_no=1!
        async def _expire_snap():
            async with AsyncSessionLocal() as db:
                row = (await db.execute(select(ReleaseSnapshot).where(ReleaseSnapshot.snapshot_id == snap_a["snapshot_id"]))).scalar_one()
                row.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
                await db.commit()

        asyncio.run(_expire_snap())
        replay_a = client.post(
            "/api/v1/merchant/products/ro600/publications",
            headers=owner,
            json={
                "request_key": "pub_a_1",
                "snapshot_id": snap_a["snapshot_id"],
                "manifest_digest": snap_a["manifest_digest"],
                "base_event_id": None,
                "authorized_name": "王总",
                "authorization_ref": "AUTH-2026-001",
                "statement_version": "v1.0",
                "agreed": True,
            },
        )
        assert replay_a.status_code == 200 and replay_a.json()["idempotent_replay"] is True
        assert replay_a.json()["publication"]["release_no"] == 1

        # Public readback works with exact v1 content (narrowed single slice, no routing/media manifest leaked)
        live = client.get("/api/h5/models/ro600/published")
        assert live.status_code == 200
        assert live.json()["release_no"] == 1
        assert live.json()["audience_key"] == "STANDARD_DIRECT|zh|v1|default|default"
        assert "routing_bundle" not in live.json()
        assert "media_manifest" not in live.json()
        assert live.headers.get("cache-control") == "no-store"

        # Revoke the underlying T08 source binding -> public readback immediately blocked 409 (A17)!
        rev = client.post(
            f"/api/v1/merchant/sources/{refs['source_id']}/bindings",
            headers=owner,
            json={
                "version_no": 1,
                "request_key": "rev_e3_1",
                "decision": "revoke",
                "binding_id": refs["binding_id"],
                "expected_grant_rev": 1,
                "reason": "发现原件有误",
            },
        )
        assert rev.status_code == 200
        assert client.get("/api/h5/models/ro600/published").status_code == 409

        # Emergency suspend -> release_no=None, public readback returns 423
        sus = client.post(
            "/api/v1/merchant/products/ro600/suspensions",
            headers=owner,
            json={
                "request_key": "sus_1",
                "expected_event_id": pub1["event_id"],
                "reason": "紧急停用",
            },
        )
        assert sus.status_code == 200
        assert sus.json()["publication"]["action"] == "suspend"
        assert current(item_id="itm_task_daily") == []
        assert sus.json()["publication"]["release_no"] is None
        assert client.get("/api/h5/models/ro600/published").status_code == 423

        # Restore to draft clones to private revisions WITHOUT changing suspended live pointer
        rst = client.post(
            "/api/v1/merchant/products/ro600/restorations",
            headers=owner,
            json={"request_key": "rst_1", "event_id": pub1["event_id"]},
        )
        assert rst.status_code == 200
        assert client.get("/api/h5/models/ro600/published").status_code == 423

        # Cannot hard-delete product with snapshots/publications
        assert client.delete("/api/v1/merchant/products/ro600", headers=owner).status_code == 409
