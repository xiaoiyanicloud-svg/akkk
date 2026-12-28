"""平台样贴退回、商家重验及平台复核均调用真实接口。"""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security import hash_password
from app.services import ops_delivery, ops_inspection
from tests.test_lookup_release import Store, app, clean_r2_env, key


def test_ops_sticker_inspection(clean_r2_env, monkeypatch, tmp_path):
    secret = key()
    monkeypatch.setattr(settings, "ops_environment", "synthetic")
    monkeypatch.setattr(settings, "ops_accounts", {"ops_case": hash_password(secret)})
    monkeypatch.setattr(ops_delivery, "PRIVATE", tmp_path / "ops")
    with TestClient(app) as c:
        company = Store(c, "inspect-glass")
        path = "/internal/api/inspection/" + company.pid
        sticker = company.url + "/stickers/"
        # 商家身份无权执行平台巡检。
        assert c.get(path, headers=company.owner).status_code == 401
        headers = {"origin": "http://testserver"}
        login = c.post("/internal/api/login", headers=headers, json={"username": "ops_case", "password": secret})
        assert login.status_code == 200, login.text
        headers["x-ops-csrf"] = login.json()["csrf"]

        def details():
            r = c.get(path, headers=headers)
            assert r.status_code == 200, r.text
            return r.json()

        def row():
            return next(row for row in details()["rows"] if row["entry_code"] == company.pid)

        def decision(close=False):
            return {"head": row()["head"], "publication_id": company.base, "entry_code": company.pid,
                    "batch_code": row()["batch_code"], "request_key": key(),
                    "reason": "verified" if close else "layout", "action": "close" if close else "flag"}

        def post(data, code=200):
            response = c.post(path, headers=headers, json=data)
            assert response.status_code == code, response.text
            return response.json()

        assert not any(r["available"] for r in details()["rows"])
        company.release(company.prepare(0))
        assert row()["status"] == "missing"
        design = dict(entry_code=company.pid, publication_id=company.base, batch_code=row()["batch_code"], lang="zh")

        def check(result, receipt="", size="50x30", code=200):
            res = c.post(sticker + "sample-check", headers=company.owner, json={
                **design, "result": result, "size": size, "request_key": key(), "receipt": receipt,
            })
            assert res.status_code == code, res.text

        def begin():
            check("start")
            response = c.get("/g/" + company.pid, params={"batch": design["batch_code"]}, follow_redirects=False)
            assert response.status_code == 302
            return parse_qs(urlparse(response.headers["location"]).query)["sample_receipt"][0]

        def bulk(code, size="50x30"):
            res = c.post(sticker + "bulk", headers=company.owner, json={
                "entry_code": design["entry_code"], "publication_id": design["publication_id"],
                "batch_codes": [design["batch_code"]], "size": size, "lang": design["lang"],
            })
            assert res.status_code == code

        def review():
            res = c.post(sticker + "status", headers=company.owner, json=design)
            assert res.status_code == 200
            return res.json()["review"]

        post(decision(True), 409)
        post({**decision(), "action": "pass"}, 422)
        post({**decision(), "entry_code": "another-store"}, 409)
        post({**decision(), "publication_id": "stale"}, 409)
        check("pass", begin())
        bulk(200)
        # 即使默认文案渲染出同一 SVG，也不可丢掉当次已确认的明确语言。
        assert c.post(sticker + "bulk", headers=company.owner, json={
            "entry_code": design["entry_code"], "publication_id": design["publication_id"],
            "batch_codes": [design["batch_code"]], "size": "50x30",
        }).status_code == 409
        pending = begin()
        issue = decision()
        first = post(issue)
        assert not first["idempotent_replay"]
        assert post(issue) == {"check_id": first["check_id"], "idempotent_replay": True}
        post({**issue, "reason": "version"}, 409)
        assert review() == "flagged"
        assert row()["status"] == "flagged"
        bulk(409)
        check("pass", pending, code=409)
        post(decision(True), 409)
        check("pass", begin())
        assert review() == "ready"
        bulk(409)
        prior = decision(True)
        post(decision())
        post(prior, 409)
        assert review() == "flagged"
        check("pass", begin())
        close = decision(True)
        # 同一复核页面，两个不同请求同时点通过，只能出现一次有效复核。
        def confirm(data):
            return c.post(path, headers=headers, json=data).status_code
        with ThreadPoolExecutor(max_workers=2) as pool:
            assert sorted(pool.map(confirm, [close, {**close, "request_key": key()}])) == [200, 409]
        assert review() == "closed"
        bulk(200)
        bulk(409, "60x40")
        assert company.base == details()["publication_id"]
        assert not any(text in str(details()) for text in ["适配表与回执", "技术甲", "photo_url", "support_proof", secret])
        company.release(company.prepare(1))
        post(close, 409)
        assert row()["status"] == "missing"
        bulk(409)
        assert list((tmp_path / "ops" / "synthetic" / "audit").glob("*.json"))


def test_ops_inspection_empty_scope(monkeypatch):
    async def empty(*args):
        return {"rows": []}
    monkeypatch.setattr(ops_inspection, "inspection", empty)
    data = asyncio.run(ops_inspection.summary(None, "empty"))
    assert data["status"] == "unavailable" and data["checked_at"] is None
    assert data["channels"] == {} and data["publication_id"] is None
