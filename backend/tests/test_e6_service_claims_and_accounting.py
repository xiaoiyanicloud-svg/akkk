from __future__ import annotations

import asyncio
import copy
from datetime import datetime, timedelta, timezone
import io
from pathlib import Path
import sqlite3

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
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
from app.services import guide_materials, merchant_svc, source_inbox_svc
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
def clean_e6_env(tmp_path, monkeypatch):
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


def _merchant_id(client: TestClient, username: str) -> str:
    res = client.post("/api/merchant/login", json={"username": username, "password": "akkk2026"})
    assert res.status_code == 200
    return res.json()["merchant"]["id"]


def _upload_clear_photo(client: TestClient) -> str:
    buf = io.BytesIO()
    img = Image.new("RGB", (320, 240), "#e2e8f0")
    draw = ImageDraw.Draw(img)
    draw.rectangle([40, 60, 170, 170], fill="#1e293b", outline="#0f172a", width=3)
    draw.rectangle([170, 90, 280, 145], fill="#2563eb", outline="#1d4ed8", width=3)
    img.save(buf, format="JPEG")
    res = client.post("/api/h5/upload", files={"file": ("part.jpg", buf.getvalue(), "image/jpeg")})
    assert res.status_code == 200, res.text
    return res.json()["photo_url"]


def test_e6_keeps_exact_18_business_tables():
    db_file = Path(__file__).resolve().parent / ".test_akkk.db"
    conn = sqlite3.connect(db_file)
    tables = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    }
    conn.close()
    assert len(tables) == 18
    assert "claim_tickets" in tables and "telemetry_events" in tables


def test_e6_a08_duplicate_sku_and_a10_unknown_sku_and_multilang_amazon():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        photo_url = _upload_clear_photo(client)

        # A10: Unknown SKU must be rejected (400), never silently accepted!
        r_unk = client.post(
            "/api/h5/claims",
            json={"model_id": "ro600", "part_name": "未知零件", "part_sku": "FAKE-SKU-999", "photo_url": photo_url},
        )
        assert r_unk.status_code == 400

        # A10: Consumable SKU with allow_free_claim=false rejected
        r_elig_filter = client.get("/api/h5/models/ro600/claim-eligibility?part_sku=SP-RO-FILTER1")
        assert r_elig_filter.status_code == 200
        assert r_elig_filter.json()["eligible"] is False
        assert r_elig_filter.json()["cost_promise"] == "unknown"

        # A08: Inject duplicate SKU pointing to two distinct physical parts -> 409 blocked!
        async def _inject_dup_sku():
            async with AsyncSessionLocal() as db:
                pm = (await db.execute(select(ProductModel).where(ProductModel.id == "ro600"))).scalar_one()
                cfg = copy.deepcopy(pm.config_json or {})
                spares = list(cfg.get("spares") or [])
                spares.append({
                    "sku": "SP-DUP-01",
                    "name_i18n": {"zh": "蓝色卡扣", "en": "Blue Clip"},
                    "part_cost": 5.0,
                    "allow_free_claim": True,
                })
                spares.append({
                    "sku": "SP-DUP-01",
                    "name_i18n": {"zh": "不锈钢螺母包", "en": "Nut Pack"},
                    "part_cost": 8.0,
                    "allow_free_claim": True,
                })
                cfg["spares"] = spares
                pm.config_json = cfg
                await db.commit()

        asyncio.run(_inject_dup_sku())

        elig_dup = client.get("/api/h5/models/ro600/claim-eligibility?part_sku=SP-DUP-01")
        assert elig_dup.status_code == 200
        assert elig_dup.json()["eligible"] is False
        assert elig_dup.json()["reason_code"] == "duplicate_sku_conflict"

        r_dup = client.post(
            "/api/h5/claims",
            json={"model_id": "ro600", "part_name": "蓝色卡扣", "part_sku": "SP-DUP-01", "photo_url": photo_url},
        )
        assert r_dup.status_code == 409

        # A10: Valid Amazon model (h1heat) in en/de keeps zero external links in claim response
        amz_elig = client.get("/api/h5/models/h1heat/claim-eligibility")
        assert amz_elig.status_code == 200
        assert amz_elig.json()["channel"] == "AMAZON_PURE_SUPPORT"
        assert amz_elig.json()["cost_promise"] == "unknown"
        if amz_elig.json()["eligible"]:
            r_de = client.post(
                "/api/h5/claims?lang=de",
                json={"model_id": "h1heat", "part_sku":"SP-CLAMP-02", "part_name": "Clamp", "photo_url": photo_url, "consent": True},
            )
            assert r_de.status_code == 201
            body = r_de.json()
            assert "http://" not in body["return_channel_guide"]
            assert "https://" not in body["return_channel_guide"]
            assert "Amazon" in body["return_channel_guide"]
            assert body["cost_promise"] == "free"
            assert owner  # auth verified


def test_e6_a13_unified_accounting_cross_week_and_negative_net():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        mid = _merchant_id(client, "purespring_boss")

        now = datetime.now(timezone.utc)
        old_created = now - timedelta(days=12)  # created in PREVIOUS week
        this_week = now - timedelta(days=1)     # verified/outcome in THIS week

        async def _seed_four_tickets():
            async with AsyncSessionLocal() as db:
                tickets = [
                    # 1) Valid interception: created 12d ago, verified & outcome 1d ago -> must appear in 7d window!
                    ClaimTicket(
                        id="t_intercept",
                        merchant_id=mid,
                        model_id="ro600",
                        code="E6I1",
                        part_name="卡扣",
                        photo_url="/uploads/x.jpg",
                        status="VERIFIED",
                        outcome="INTERCEPTED_RETURN",
                        spare_part_cost=20.0,
                        return_loss_avoided=100.0,
                        verified_by="cs_a",
                        verified_at=this_week,
                        outcome_at=this_week,
                        created_at=old_created,
                        financial_basis={
                            "cost_promise": "free", "currency": "CNY",
                            "return_intent_ref": "request-1", "intervention_ref": "visit-1", "retention_ref": "kept-1",
                            "avoided_loss_ref": "loss-1", "avoided_loss": 100,
                            "actual_cost_ref": "expense-1", "actual_cost": 20,
                        },
                    ),
                    # 2) STILL_RETURNED with high shipped cost (150 > 100) -> net MUST be NEGATIVE (-70)!
                    ClaimTicket(
                        id="t_still_ret",
                        merchant_id=mid,
                        model_id="ro600",
                        code="E6S1",
                        part_name="水泵",
                        photo_url="/uploads/x.jpg",
                        status="VERIFIED",
                        outcome="STILL_RETURNED",
                        spare_part_cost=150.0,
                        return_loss_avoided=300.0,
                        verified_by="cs_a",
                        verified_at=this_week,
                        outcome_at=this_week,
                        created_at=this_week,
                        financial_basis={
                            "cost_promise": "unknown", "currency": "CNY",
                            "actual_cost_ref": "expense-2", "actual_cost": 150,
                        },
                    ),
                    # 3) SELF_FIXED_NO_PART -> separate count, zero spare cost, zero avoided loss
                    ClaimTicket(
                        id="t_self",
                        merchant_id=mid,
                        model_id="ro600",
                        code="E6F1",
                        part_name="排气提示",
                        photo_url="/uploads/x.jpg",
                        status="VERIFIED",
                        outcome="SELF_FIXED_NO_PART",
                        spare_part_cost=50.0,
                        return_loss_avoided=300.0,
                        verified_by="cs_b",
                        verified_at=this_week,
                        outcome_at=this_week,
                        created_at=this_week,
                    ),
                    # 4) PENDING (unknown outcome) -> not counted in verified/interceptions
                    ClaimTicket(
                        id="t_pending",
                        merchant_id=mid,
                        model_id="ro600",
                        code="E6P1",
                        part_name="密封圈",
                        photo_url="/uploads/x.jpg",
                        status="PENDING",
                        outcome="UNVERIFIED",
                        spare_part_cost=10.0,
                        return_loss_avoided=300.0,
                        created_at=this_week,
                    ),
                ]
                for t in tickets:
                    db.add(t)
                await db.commit()

        asyncio.run(_seed_four_tickets())

        dash = client.get("/api/merchant/dashboard?range=7d", headers=owner).json()
        assert dash["verified_claims_count"] == 3
        assert dash["intercepted_return_count"] == 1
        assert dash["self_fixed_count"] == 1
        assert dash["still_returned_count"] == 1
        assert dash["pending_claims_count"] == 1
        assert dash["total_spare_cost"] == 170.0  # 20 + 150 + 0 (self-fixed)
        assert dash["verified_claims_saved"] == 100.0
        assert dash["hard_net_saved"] == -70.0  # HONEST NEGATIVE! Never clamped to 0!

        # Verify weekly report shares the EXACT same numbers
        async def _check_weekly():
            async with AsyncSessionLocal() as db:
                m = (await db.execute(select(Merchant).where(Merchant.id == mid))).scalar_one()
                rep = await merchant_svc.build_merchant_weekly_report(db, merchant=m, now=now)
                assert rep["verified_count_7d"] == 3
                assert rep["intercepted_count_7d"] == 1
                assert rep["self_fixed_count_7d"] == 1
                assert rep["still_returned_7d"] == 1
                assert rep["spare_cost_7d"] == 170.0
                assert rep["hard_net_saved_7d"] == -70.0

        asyncio.run(_check_weekly())

        # Unverified cost_promise reply script must NOT promise "免费"
        t_unknown = client.get("/api/merchant/claims/lookup?code=E6S1", headers=owner).json()
        assert "免费" not in t_unknown["reply_script_zh"]
        assert "free of charge" not in t_unknown["reply_script_en"].lower()
        assert t_unknown["net_saved_amount"] == -150.0


def test_e6_a15_multi_duty_claim_rule_withdraw_and_event_dedup():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")

        # Build V1.0 published snapshot with service + spare + claim_rule (F057)
        chg = client.post(
            "/api/v1/merchant/products/ro600/changes",
            headers=owner,
            json={
                "request_key": "e6_v1_setup",
                "operations": [
                    {
                        "item_id": "itm_part_clip",
                        "item_kind": "part",
                        "expected_rev": 0,
                        "payload": {"title": "蓝色卡扣"},
                        "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "技术", "statement": "配件实物"}],
                    },
                    {
                        "item_id": "svc_claim_pol",
                        "item_kind": "service",
                        "expected_rev": 0,
                        "payload": {
                            "title": "补件政策",
                            "claim_enabled": True,
                            "cost_promise": "free",
                            "valid_until": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
                        },
                        "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "售后", "statement": "30天政策"}],
                    },
                    {
                        "item_id": "clr_clip_map",
                        "item_kind": "claim_rule",
                        "expected_rev": 0,
                        "payload": {"kind": "claim_rule", "title": "卡扣映射", "part_ref": "itm_part_clip", "bundle_ref": "BND-CLIP"},
                        "refs": [
                            {"slot": "part", "target_id": "itm_part_clip", "role": "dependency", "position": 0},
                        ],
                        "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "仓储", "statement": "仓库发货包对应"}],
                    },
                    {
                        "item_id": "stp_demo",
                        "item_kind": "step",
                        "expected_rev": 0,
                        "payload": {"title": "检查卡扣", "instruction": "核对是否松动"},
                        "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "技术", "statement": "步骤"}],
                    },
                    {
                        "item_id": "tsk_demo",
                        "item_kind": "task",
                        "expected_rev": 0,
                        "payload": {"title": "漏水故障排查", "goal": "确认是否解决", "scene": "fault"},
                        "refs": [
                            {"slot": "steps", "target_id": "stp_demo", "role": "dependency", "position": 0},
                            {"slot": "failure_exit", "target_id": "svc_claim_pol", "role": "navigation", "position": 0},
                        ],
                        "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "技术", "statement": "任务"}],
                    },
                ],
            },
        )
        assert chg.status_code == 200, chg.text
        ev_map = {a["item_id"]: a["evidence_ids"] for a in chg.json()["applied"]}

        # Approve part (warehouse + tech), service (after_sales), claim_rule (warehouse + after_sales), step & task
        dec = client.post(
            "/api/v1/merchant/products/ro600/decisions",
            headers=owner,
            json={
                "request_key": "e6_v1_dec",
                "decisions": [
                    {"item_id": "itm_part_clip", "rev": 1, "duty": "warehouse", "action": "approve", "business_person": "仓管", "evidence_set": ev_map["itm_part_clip"]},
                    {"item_id": "itm_part_clip", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工程", "evidence_set": ev_map["itm_part_clip"]},
                    {"item_id": "svc_claim_pol", "rev": 1, "duty": "after_sales", "action": "approve", "business_person": "售后", "evidence_set": ev_map["svc_claim_pol"]},
                    {"item_id": "clr_clip_map", "rev": 1, "duty": "warehouse", "action": "approve", "business_person": "仓管", "evidence_set": ev_map["clr_clip_map"]},
                    {"item_id": "clr_clip_map", "rev": 1, "duty": "after_sales", "action": "approve", "business_person": "售后", "evidence_set": ev_map["clr_clip_map"]},
                    {"item_id": "stp_demo", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工程", "evidence_set": ev_map["stp_demo"]},
                    {"item_id": "tsk_demo", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工程", "evidence_set": ev_map["tsk_demo"]},
                    {"item_id": "tsk_demo", "rev": 1, "duty": "ops", "action": "approve", "business_person": "运营", "evidence_set": []},
                ],
            },
        )
        assert dec.status_code == 200, dec.text

        # Freeze candidate -> real interactive required trials -> publish
        cand = client.post(
            "/api/v1/merchant/products/ro600/candidates",
            headers=owner,
            json={
                "request_key": "e6_cand_1",
                "base_event_id": None,
                "selected_items": [
                    {"item_id": "itm_part_clip", "rev": 1},
                    {"item_id": "svc_claim_pol", "rev": 1},
                    {"item_id": "clr_clip_map", "rev": 1},
                    {"item_id": "tsk_demo", "rev": 1},
                ],
                "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"],
            },
        )
        assert cand.status_code == 200, cand.text
        snap = cand.json()["snapshot"]
        from tests.trial_test_helper import complete_all_real_trials
        complete_all_real_trials(client, owner, "ro600", snap, prefix="e6_chk")
        pub = client.post(
            "/api/v1/merchant/products/ro600/publications",
            headers=owner,
            json={
                "request_key": "e6_pub_1",
                "snapshot_id": snap["snapshot_id"],
                "manifest_digest": snap["manifest_digest"],
                "base_event_id": None,
                "authorized_name": "张总",
                "statement_version": "v1.0",
                "agreed": True,
            },
        )
        assert pub.status_code == 200, pub.text
        pub_id = pub.json()["publication"]["event_id"]

        # Eligible BEFORE withdrawal!
        elig_ok = client.get("/api/h5/models/ro600/claim-eligibility?part_ref=itm_part_clip")
        assert elig_ok.status_code == 200
        assert elig_ok.json()["eligible"] is True
        assert elig_ok.json()["publication_id"] == pub_id
        assert elig_ok.json()["bundle_ref"] == "BND-CLIP"

        # Submit one valid claim while eligible -> freezes T05 publication/policy/consent snapshot!
        photo = _upload_clear_photo(client)
        for wrong in ("other", None):
            assert not client.get("/api/h5/models/ro600/claim-eligibility",
                                  params={"part_ref": wrong} if wrong else {}).json()["eligible"]
        assert client.post("/api/h5/claims", json={
            "model_id":"ro600", "part_ref":"itm_part_clip", "photo_url":photo, "consent":True,
            "entry_code":"ro600", "audience_key":elig_ok.json()["audience_key"], "publication_id":"old",
        }).status_code == 409
        ticket_res = client.post(
            "/api/h5/claims",
            json={
                "model_id": "ro600",
                "part_name": "蓝色卡扣",
                "part_ref": "itm_part_clip",
                "photo_url": photo,
                "publication_id": pub_id, "entry_code": "ro600", "audience_key": elig_ok.json()["audience_key"],
                "handoff_summary": "已按指导核对缺少蓝色卡扣",
                "consent": True,
            },
        )
        assert ticket_res.status_code == 201, ticket_res.text
        code = ticket_res.json()["code"]
        assert ticket_res.json()["publication_id"] == pub_id

        # T04 Event dedup by client_event_id + invalid publication rejection
        ev1 = client.post(
            "/api/h5/events",
            json={
                "model_id": "ro600",
                "event_type": "FAULT_SOLVED",
                "publication_id": pub_id,
                "task_ref": "tsk_demo",
                "result_basis": "user_explicit_confirmed",
                "client_event_id": "cid_unique_1",
            },
        )
        assert ev1.status_code == 201
        assert ev1.json()["deduplicated"] is False
        ev2 = client.post(
            "/api/h5/events",
            json={
                "model_id": "ro600",
                "event_type": "FAULT_SOLVED",
                "publication_id": pub_id,
                "task_ref": "tsk_demo",
                "result_basis": "user_explicit_confirmed",
                "client_event_id": "cid_unique_1",
            },
        )
        assert ev2.status_code == 201
        assert ev2.json()["deduplicated"] is True
        assert ev2.json()["id"] == ev1.json()["id"]

        ev_bad_pub = client.post(
            "/api/h5/events",
            json={"model_id": "ro600", "event_type": "FAULT_SOLVED", "publication_id": "fake_trial_pub"},
        )
        assert ev_bad_pub.status_code == 409

        # A15: Withdraw compatibility approval on itm_part_clip -> NEW claims IMMEDIATELY blocked (409),
        # while ALREADY-ACCEPTED ticket remains viewable/verifiable by CS!
        wd = client.post(
            "/api/v1/merchant/products/ro600/decisions",
            headers=owner,
            json={
                "request_key": "e6_wd_compat",
                "decisions": [
                    {
                        "item_id": "itm_part_clip",
                        "rev": 1,
                        "duty": "tech",
                        "action": "withdraw",
                        "business_person": "工程",
                        "evidence_set": ev_map["itm_part_clip"],
                        "reason": "发现批次兼容问题，撤回核准",
                    }
                ],
            },
        )
        assert wd.status_code == 200, wd.text

        elig_blocked = client.get("/api/h5/models/ro600/claim-eligibility?part_ref=itm_part_clip")
        assert elig_blocked.status_code == 200
        assert elig_blocked.json()["eligible"] is False
        assert elig_blocked.json()["reason_code"] == "dependency_withdrawn"

        new_claim_blocked = client.post(
            "/api/h5/claims",
            json={"model_id": "ro600", "part_name": "蓝色卡扣", "part_ref": "itm_part_clip", "photo_url": photo},
        )
        assert new_claim_blocked.status_code == 409

        # Already-accepted ticket MUST still be lookable & verifiable by CS!
        cs_lookup = client.get(f"/api/merchant/claims/lookup?code={code}", headers=owner)
        assert cs_lookup.status_code == 200
        assert cs_lookup.json()["publication_id"] == pub_id
        assert cs_lookup.json()["bundle_ref"] == "BND-CLIP"
        assert cs_lookup.json()["handoff_summary"] == "已按指导核对缺少蓝色卡扣"


def test_s04_consent_duplicate_and_during_review_revocation(monkeypatch):
    import httpx
    from app.api import h5_routes
    with TestClient(app) as client:
        url = "/api/h5/claims"
        photo = _upload_clear_photo(client)
        body = {"model_id":"ro600", "part_name":"卡扣", "part_sku":"SP-CLIP-06", "photo_url":photo,
                "request_key":"test_s04_one_application"}
        assert client.post(url,json=body).status_code == 422
        body["consent"] = True

        async def together():
            # 两个并发点击来自同一上传浏览器，使用该次实拍的短期凭据。
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=str(client.base_url),
                                         cookies=client.cookies) as http:
                return await asyncio.gather(http.post(url,json=body),http.post(url,json=body))
        results = asyncio.run(together())
        assert sorted(r.status_code for r in results)==[201,409], [r.text for r in results]
        ticket = next(r.json() for r in results if r.status_code==201)
        assert client.post(url,json={**body,"request_key":"different_request_key"}).status_code==409
        other = _upload_clear_photo(client)
        assert client.post(url,json={**body,"photo_url":other}).status_code==409
        assert client.get(url+"/"+ticket["code"],headers={"X-AK-Claim":ticket["id"]}).json()["id"] == ticket["id"]

        async def revoke(*args,**kwargs):
            async with AsyncSessionLocal() as db:
                model = await db.get(ProductModel,"ro600")
                cfg = copy.deepcopy(model.config_json)
                for sp in cfg["spares"]:
                    sp["allow_free_claim"] = False
                model.config_json = cfg
                await db.commit()
            return {"approved":True}
        monkeypatch.setattr(h5_routes,"audit_claim_photo",revoke)
        assert client.post(url,json={**body,"photo_url":other,"request_key":"test_other_application"}).status_code in (400,409)
        owner = _login(client, "purespring_boss")
        rows = client.get("/api/merchant/claims",headers=owner).json()
        assert [row["code"] for row in rows]==[ticket["code"]]
