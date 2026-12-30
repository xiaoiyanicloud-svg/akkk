"""主入口与客服渠道的登记、签发、暂停和历史版本。"""
import asyncio
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from sqlalchemy import event, select, update

from app.models.db_models import Merchant, ProductEntry, ProductModel, Publication, ReleaseSnapshot, TelemetryEvent
from app.services.merchant_svc import list_merchant_workspace
from tests.legacy_sample import authorization
from tests.test_lookup_release import Store
from tests.test_p0_r2_remediation import AsyncSessionLocal, _login, app, clean_r2_env

V = "/api/v1/merchant"


def entries(c, owner, pid):
    result = c.get(V + "/entries", params={"product_id": pid}, headers=owner)
    assert result.status_code == 200
    rows = result.json()["items"]
    assert sum(x["kind"] == "primary" for x in rows) == 1
    return {x["token_key"]: x for x in rows}


def test_channel_registration_is_scoped_and_never_assigns_a_second_primary(clean_r2_env):
    with TestClient(app) as c:
        store = Store(c, "channel-sample")
        url = store.url + "/entries"
        for kind in ("primary", "legacy_alias", "unknown"):
            assert c.post(url, headers=store.owner, json={"token_key": "not-created", "kind": kind}).status_code == 422
        body = {"token_key": "front-desk"}
        assert c.post(url, headers=_login(c, "purespring_cs"), json=body).status_code == 403
        assert c.post(url, headers=_login(c, "nordheat_boss"), json=body).status_code == 404
        assert c.post(url, headers=store.owner, json={**body, "channel_limit": "X"*33}).status_code == 422
        assert "not-created" not in entries(c, store.owner, store.pid)
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(lambda n: c.post(url, headers=store.owner, json={"token_key": n}),
                                      ["front-desk", "FRONT-DESK"]))
        assert sorted(r.status_code for r in responses) == [200, 409]
        saved = entries(c, store.owner, store.pid)["front-desk"]
        assert saved["kind"] == "channel_entry" and saved["status"] == "reserved"
        assert not saved["activated_at"]


def test_channel_registration_checks_current_publication_and_reopens_only_on_resigning(clean_r2_env):
    with TestClient(app) as c:
        s = Store(c, "channel-states")
        s.release(s.prepare(0))
        first = s.base
        registration = {"token_key": "desk-live", "expected_event_id": first, "channel_limit": "STANDARD_DIRECT"}
        s.post("/entries", {**registration, "channel_limit": "AMAZON_PURE_SUPPORT"}, 409)
        s.post("/entries", {**registration, "expected_event_id": "obsolete"}, 409)
        assert s.post("/entries", registration)["status"] == "active"
        assert c.get(s.read, params={"entry": "desk-live"}).json()["event_id"] == first
        s.base = s.post("/suspensions", {"expected_event_id": first, "reason": "演练暂停分发"})["publication"]["event_id"]
        s.post("/entries", {**registration, "token_key": "desk-stale"}, 409)
        parked = s.post("/entries", {"token_key": "desk-after"})
        assert parked["status"] == "reserved" and not parked["activated_at"]
        assert c.get(s.read, params={"entry": "desk-after"}).status_code == 423
        s.release(s.prepare(1))
        rows = entries(c, s.owner, s.pid)
        assert "desk-stale" not in rows
        for token in ("desk-live", "desk-after", s.pid):
            assert rows[token]["status"] == "active" and rows[token]["activated_at"]
            view = c.get(s.read, params={"entry": token})
            assert view.status_code == 200 and view.json()["event_id"] == s.base != first


def test_legacy_confirmation_activates_reserved_channel_but_never_retired_alias(clean_r2_env):
    with TestClient(app) as c:
        owner = _login(c, "purespring_boss")
        result = c.post(V+"/products", headers=owner, json=dict(model_code="KS-18", short_code="ks18",
            name_i18n={"zh": "核对样机"}, brand_name_i18n={"zh": "合成"})).json()
        gid, pid = result["guide_id"], result["product_id"]
        for token in ["cs-ks18", "retired-ks18"]:
            r = c.post(f"{V}/products/{pid}/entries", headers=owner, json={"token_key": token})
            assert r.status_code == 200 and r.json()["status"] == "reserved"

        async def retire():
            async with AsyncSessionLocal() as db:
                await db.execute(update(ProductEntry).where(
                    ProductEntry.token_key == "retired-ks18").values(status="retired"))
                await db.commit()

        asyncio.run(retire())
        current = lambda: authorization(c, owner, gid, "核对人")
        before = current()
        saved = c.put(V+"/guides/"+gid, headers=owner, json={
            "product_id": pid, "batch_code": "KIT-18", "batch_label_i18n": {"zh": "核对版"},
            "expected_review": before["expected_review"], "content": {
                "supported_langs": ["zh"], "unboxing_items": [{"id": "card", "name": {"zh": "角标卡"}, "thumb_url": ""}]}})
        assert saved.status_code == 200
        url = V+"/guides/"+gid+"/authorize"
        assert c.post(url, headers=owner, json=before).status_code == 409
        assert entries(c, owner, pid)["cs-ks18"]["status"] == "reserved"
        assert c.post(url, headers=owner, json=current()).status_code == 200
        rows = entries(c, owner, pid)
        assert rows["cs-ks18"]["status"] == rows[pid]["status"] == "active"
        assert rows["cs-ks18"]["activated_at"] and rows["retired-ks18"]["status"] == "retired"
        assert c.get("/g/retired-ks18", follow_redirects=False).status_code == 410
        assert c.get("/g/cs-ks18", follow_redirects=False).status_code == 302


def test_workspace_batched_status_counts_and_one_broken_guide(clean_r2_env):
    """跨批列表保持同店口径。单款失效不能拖垮整店，也不能向买家开放。"""
    with TestClient(app) as c:
        store = Store(c, "list-sample")
        store.release(store.prepare(0))

        async def verify():
            async with AsyncSessionLocal() as db:
                pm = await db.get(ProductModel, store.pid)
                shop = await db.get(Merchant, pm.merchant_id)
                other = (await db.scalars(select(ProductModel).where(ProductModel.merchant_id != shop.id))).first()
                for i in range(26):
                    db.add(ProductModel(id=f"batch-{i:02}", code=f"X-{i}", merchant_id=shop.id, config_json={}))
                await db.flush()
                # 历史冲突时不能借别店的入口状态展示为正式版。
                db.add(ProductEntry(token_key="batch-03", product_id=other.id, merchant_id=other.merchant_id,
                                    kind="channel_entry", status="active"))
                for fp in [None, "", "\u3000\t", " dev-A", "dev-A\u00a0", "dev-a"]:
                    db.add(TelemetryEvent(merchant_id=shop.id, model_id=pm.id, event_type="SCAN", device_fp_hash=fp))
                db.add(TelemetryEvent(merchant_id=shop.id, model_id="batch-01", event_type="SCAN", device_fp_hash="dev-A"))
                db.add(TelemetryEvent(merchant_id=other.merchant_id, model_id=pm.id, event_type="SCAN"))
                db.add(TelemetryEvent(merchant_id=shop.id, model_id=pm.id, event_type="INSTALL_DONE"))
                await db.commit()

                statements = []
                def count(*_):
                    statements.append(1)
                bind = db.get_bind()
                event.listen(bind, "before_cursor_execute", count)
                try:
                    current = await list_merchant_workspace(db, merchant=shop)
                finally:
                    event.remove(bind, "before_cursor_execute", count)
                assert len(statements) <= 6
                rows = {p["id"]: p for p in current["products"]}
                assert other.id not in rows
                assert rows["batch-03"]["official_status"] == "v1_corrupted" and rows["batch-03"]["release_no"] is None
                assert rows[pm.id]["official_status"] == "v1_published" and rows[pm.id]["release_no"] == 1
                stats = rows[pm.id]["channels"][0]
                assert (stats["real_scan_count"], stats["unique_device_count"]) == (6, 5)
                assert rows["batch-01"]["channels"][0]["unique_device_count"] == 1
                assert rows["batch-02"]["channels"][0]["unique_device_count"] == 0

                pub = await db.get(Publication, pm.state_event_id)
                snap = await db.get(ReleaseSnapshot, pub.snapshot_id)
                snap.permit_manifest = {**snap.permit_manifest, "guide_protocol": "test"}
                snap.manifest_digest = "x" * 64
                await db.commit()

        asyncio.run(verify())
        blocked = c.get(store.read, params={"entry": store.pid})
        assert blocked.status_code == 409
        view = c.get(V + "/workspace", headers=store.owner)
        assert view.status_code == 200
        rows = {p["id"]: p for p in view.json()["products"]}
        assert rows[store.pid]["official_status"] == "v1_corrupted" and rows[store.pid]["release_no"] is None
        assert rows["batch-25"]["official_status"] == "draft"
