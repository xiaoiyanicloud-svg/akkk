"""Q02 / Q09：仅在 conftest 的独立数据库中核对权限、并发及旧账。"""
from __future__ import annotations

import asyncio
import csv
import io
from datetime import datetime, timedelta, timezone

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.main import app
from app.models.db_models import ClaimTicket, Merchant, MerchantUser
from app.services.merchant_svc import build_merchant_weekly_report
from tests.test_e6_service_claims_and_accounting import _login, clean_e6_env  # noqa: F401

PRIVATE = {"spare_part_cost", "return_loss_avoided", "net_saved_amount", "device_fp_hash", "financial_basis"}


async def _seed(*, old: bool = False, supported: bool = False) -> str:
    async with AsyncSessionLocal() as db:
        cs = (await db.execute(select(MerchantUser).filter_by(username="purespring_cs"))).scalar_one()
        db.add(MerchantUser(merchant_id=cs.merchant_id, username="second_cs", password_hash=cs.password_hash, role="cs"))
        yesterday = datetime.now(timezone.utc) - timedelta(days=1)
        for i, code in enumerate(("A309", "B725", "C726", "D727", "E728")):
            basis = {"currency": "CNY", "spare_part_cost_snapshot": 70, "cost_promise": "free"}
            if supported:
                basis.update(
                    return_intent_ref=f"return-{code}", intervention_ref=f"visit-{code}", retention_ref=f"kept-{code}",
                    avoided_loss_ref=f"loss-{code}", avoided_loss=120, actual_cost_ref=f"cost-{code}", actual_cost=140,
                )
            db.add(ClaimTicket(
                code=code, merchant_id=cs.merchant_id, model_id="ro600",
                status="VERIFIED" if old else "PENDING", outcome="INTERCEPTED_RETURN" if old else "UNVERIFIED",
                verified_by=cs.username if old else None, verified_at=yesterday if old else None,
                outcome_at=yesterday if old and (i or supported) else None, created_at=yesterday - timedelta(days=12),
                part_name="隔离样件", photo_url="/uploads/test.png", device_fp_hash="private-test-device",
                spare_part_cost=70, return_loss_avoided=300, financial_basis=basis,
            ))
        await db.commit()
        return cs.merchant_id


def test_q02_cs_has_no_financial_access_or_reusable_device_id():
    asyncio.run(_seed())
    with TestClient(app) as client:
        cs = _login(client, "purespring_cs")
        other = _login(client, "nordheat_boss")
        login = client.post("/api/merchant/login", json={"username": "purespring_cs", "password": "akkk2026"})
        assert "unit_save_cost" not in login.json()["merchant"]
        for path in ("dashboard", "claims/export"):
            assert client.get(f"/api/merchant/{path}", headers=cs).status_code == 403
        assert client.post("/api/v1/merchant/report/push-weekly", headers=cs).status_code == 403
        assert client.get("/api/merchant/claims/lookup?code=A309", headers=other).status_code == 404
        assert client.post("/api/merchant/claims/A309/verify", headers=other).status_code == 404
        models = client.get("/api/merchant/claims/models", headers=cs).json()
        assert [m["id"] for m in models] == ["ro600"]
        base = "/api/merchant/claims"
        records = client.get(base, headers=cs).json()
        records.extend([
            client.get(f"{base}/lookup?code=A309", headers=cs).json(),
            client.patch(f"{base}/A309/remark", headers=cs, json={"remark": "本人已核对"}).json(),
            client.post(f"{base}/A309/verify", headers=cs).json(),
            client.patch(f"{base}/A309/outcome", headers=cs, json={"outcome": "STILL_RETURNED"}).json(),
        ])
        assert len(records) == 9
        for row in records:
            assert PRIVATE.isdisjoint(row) and row["dup_claim_count"] == 4
            assert "免费" not in row["reply_script_zh"] and "dispatch" not in row["reply_script_en"]


def test_q09_two_agents_verify_once_and_results_stay_separate():
    asyncio.run(_seed())

    async def _race(a, b):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
            return await asyncio.gather(*[
                http.post("/api/merchant/claims/A309/verify", headers=auth, json={"remark": label})
                for auth, label in ((a, "A"), (b, "B"))
            ])

    with TestClient(app) as client:
        a = _login(client, "purespring_cs")
        b = _login(client, "second_cs")
        base = "/api/merchant/claims"
        assert client.patch(f"{base}/A309/outcome", headers=a, json={"outcome": "STILL_RETURNED"}).status_code == 409
        responses = asyncio.run(_race(a, b))
        assert sorted(r.status_code for r in responses) == [200, 409]
        winner = next(r.json() for r in responses if r.status_code == 200)
        assert (winner["verified_by"], winner["remark"]) in {("purespring_cs", "A"), ("second_cs", "B")}
        assert winner["status"] == "VERIFIED" and winner["outcome"] == "UNVERIFIED" and winner["outcome_at"] is None
        assert client.patch(f"{base}/A309/outcome", headers=a, json={"outcome": "INTERCEPTED_RETURN"}).status_code == 409
        final = client.patch(f"{base}/A309/outcome", headers=a, json={"outcome": "STILL_RETURNED"}).json()
        assert final["outcome"] == "STILL_RETURNED" and final["outcome_at"]
        assert client.patch(f"{base}/A309/outcome", headers=a, json={"outcome": "UNVERIFIED"}).status_code == 409
        reset = client.patch(f"{base}/A309/outcome", headers=a, json={"outcome": "UNVERIFIED",
                              "expected_revision": final["result_revision"]}).json()
        assert reset["outcome_at"] is None and reset["verified_at"] == winner["verified_at"]
        assert reset["verified_by"] == winner["verified_by"] and reset["status"] == "VERIFIED"
        assert client.post(f"{base}/A309/verify", headers=a).status_code == 409


def test_q02_legacy_unproven_outcomes_do_not_count_or_rewrite():
    mid = asyncio.run(_seed(old=True))
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        dash = client.get("/api/merchant/dashboard?range=7d", headers=owner).json()
        assert dash["verified_claims_count"] == 5 and dash["intercepted_return_count"] == 0
        assert dash["hard_net_saved"] is None and dash["total_spare_cost"] is None
        assert dash["cs_leaderboard"] == [] and dash["pilot_milestone"]["status"] == "COLLECTING"
        rows = client.get("/api/merchant/claims?status=VERIFIED", headers=owner).json()
        assert len(rows) == 5 and all(r["needs_review"] and r["net_saved_amount"] is None for r in rows)
        csv_res = client.get("/api/merchant/claims/export?range=7d", headers=owner)
        records = list(csv.DictReader(io.StringIO(csv_res.content.decode("utf-8-sig"))))
        assert len(records) == 5
        for row in records:
            assert row["核销结果(拦截/仍退货)"] == "历史待复核"
            assert row["净省金额"] == row["配件成本"] == "待核"

    async def _check_originals():
        async with AsyncSessionLocal() as db:
            m = await db.get(Merchant, mid)
            weekly = await build_merchant_weekly_report(db, merchant=m)
            assert weekly["total_effective_interceptions"] == 0 and not weekly["renewal_notice_included"]
            assert "待核" in weekly["markdown_body"] and weekly["hard_net_saved_7d"] is None
            records = (await db.execute(select(ClaimTicket).filter_by(merchant_id=mid))).scalars().all()
            assert all(c.outcome == "INTERCEPTED_RETURN" and c.spare_part_cost == 70 for c in records)
            assert sum(c.outcome_at is None for c in records) == 1

    asyncio.run(_check_originals())


def test_q02_explicit_evidence_is_counted_once_without_clamping():
    mid = asyncio.run(_seed(old=True, supported=True))
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        dash = client.get("/api/merchant/dashboard?range=7d", headers=owner).json()
        assert dash["hard_net_saved"] == -100 and dash["total_spare_cost"] == 700
        assert dash["intercepted_return_count"] == 5 and dash["pilot_milestone"]["status"] == "READY_FOR_RENEWAL"
        assert dash["cs_leaderboard"][0]["net_saved_amount"] == -100
        csv_res = client.get("/api/merchant/claims/export?range=7d", headers=owner)
        rows = list(csv.DictReader(io.StringIO(csv_res.content.decode("utf-8-sig"))))
        assert len(rows) == 5 and all(r["净省金额"] == "-20.00" for r in rows)

    async def _check_confirmed():
        async with AsyncSessionLocal() as db:
            weekly = await build_merchant_weekly_report(db, merchant=await db.get(Merchant, mid))
            assert weekly["hard_net_saved_7d"] == -100 and weekly["total_effective_interceptions"] == 5

    asyncio.run(_check_confirmed())



def test_s02_owner_evidence_stale_result_and_cross_period():
    mid = asyncio.run(_seed())
    base = "/api/merchant/claims"
    async def past_verification():
        async with AsyncSessionLocal() as db:
            row = await db.scalar(select(ClaimTicket).filter_by(merchant_id=mid,code="A309"))
            assert row.financial_basis["corrections"][-1]["previous"]["retention_ref"] == "keep-2"
            row.verified_at = datetime.now(timezone.utc) - timedelta(days=8)
            row.outcome_at = datetime.now(timezone.utc) - timedelta(days=2)
            await db.commit()
    with TestClient(app) as c:
        owner = _login(c,"purespring_boss")
        cs = _login(c,"purespring_cs")
        before = c.post(base + "/A309/verify", headers=cs, json={}).json()
        def patch(auth, **body):
            return c.patch(base + "/A309/outcome", headers=auth, json=body)
        fields = dict(outcome="INTERCEPTED_RETURN",currency="CNY",expected_revision=0)
        proof = dict(return_intent_ref="intent-2", intervention_ref="visit-2", retention_ref="keep-2",
                     avoided_loss=120, avoided_loss_ref="loss-2", actual_cost=140, actual_cost_ref="cost-2",
                     dispatch_ref="sent-2")
        assert patch(cs, **fields, evidence=proof).status_code == 403
        assert patch(owner, **fields, evidence={"return_intent_ref":"intent-2"}).status_code == 409
        assert patch(owner, **fields, evidence={**proof,"actual_cost_ref":None}).status_code == 422
        saved = patch(owner, **fields, evidence=proof)
        assert saved.status_code == 200, saved.text
        result = saved.json()
        assert result["net_saved_amount"] == -20 and result["dispatched"]
        assert "evidence" not in c.get(base+"/lookup?code=A309",headers=cs).json()
        assert patch(owner, **fields, evidence=proof).status_code == 409
        assert patch(cs, outcome="STILL_RETURNED",expected_revision=1).status_code == 409
        assert c.get("/api/merchant/dashboard?range=7d",headers=owner).json()["hard_net_saved"] == -20
        csv_data = c.get(base+"/export?range=7d", headers=owner).content.decode("utf-8-sig")
        assert "-20.00" in csv_data
        corrected = patch(owner, outcome="STILL_RETURNED", expected_revision=1).json()
        assert corrected["net_saved_amount"] == -140 and corrected["verified_at"] == before["verified_at"]
        asyncio.run(past_verification())
        assert patch(owner, outcome="UNVERIFIED",expected_revision=2).status_code == 400
        assert not c.get(base+"?range=7d&period_basis=verified",headers=owner).json()
        assert [r["code"] for r in c.get(base+"?range=7d&period_basis=outcome",headers=owner).json()] == ["A309"]
        summary=c.get(base+"/summary?range=7d", headers=owner).json()
        assert summary["verified"] == summary["intercepted_return"] == 0 and summary["still_returned"] == 1
