"""客服跨班跟进。用真实核准、试走和换版校验脱敏范围及双确认。"""
from fastapi.testclient import TestClient

from app.services import follow_work
from tests.test_lookup_release import Store, app, clean_r2_env, _login, key


def test_follow_work_recheck_tenant_and_two_cases(monkeypatch, tmp_path, clean_r2_env):
    monkeypatch.setattr(follow_work, "FOLLOW_DIR", tmp_path / "follow")
    base = "/api/merchant/support/follow-ups"
    with TestClient(app) as client:
        cs = _login(client, "purespring_cs")
        other = _login(client, "nordheat_boss")
        store = Store(client, "follow-ring")
        store.release(store.prepare(0))
        ctx = {**store.handoff(), "model_id": store.pid}
        payload = dict(issue="tried", session_no=1, request_key=key(), scope=ctx, channel="restricted")

        def post(data, status=200, url=base, actor=cs):
            r = client.post(url, headers=actor, json=data)
            assert r.status_code == status, r.text
            return r.json()

        assert client.get(base).status_code == 401
        post(payload, 404, actor=other)
        post({**payload, "question": "测试原话不留存"}, 422)
        post({**payload, "scope": {**ctx, "variant": "未知"}}, 409)
        one = post(payload)
        assert post(payload) == one
        post({**payload, "issue": "verify"}, 409)
        two = post({**payload, "session_no": 2, "issue": "different", "request_key": key()})
        assert one["id"] != two["id"]
        assert client.get(base, headers=other).json() == []
        result = client.get(base, headers=store.owner)
        assert result.headers["cache-control"] == "no-store"
        assert len(result.json()) == 2 and not any(r["mine"] for r in result.json())
        assert not any(s in result.text for s in ("proof", "http", "技术甲", "测试原话", "Q7-A"))
        first = base + "/" + one["id"]
        second = base + "/" + two["id"]
        post({}, 404, first + "/review", other)
        review = post({}, 200, first + "/review")
        close = dict(confirmed=True, review=review["review"])
        post(close, 409, first + "/close", store.owner)
        post({**close, "confirmed": False}, 409, first + "/close")
        post({}, 409, second + "/review")
        store.release(store.prepare(1))
        post(close, 409, first + "/close")
        new = {**store.handoff("横条"), "model_id": store.pid}
        updated = dict(updated=new, verified_item=True)
        post(updated, 409, first + "/review")
        post(dict(updated=new), 409, second + "/review")
        review = post(updated, 200, second + "/review")
        assert review["updated"] and review["channel"] == "restricted"
        assert "Q7-B" in review["answer"] and "http" not in review["answer"]
        post({**updated, **close}, 409, second + "/close")
        done = {**updated, "review": review["review"], "confirmed": True}
        assert post(done, 200, second + "/close")["closed"] == two["id"]
        post(done, 404, second + "/close")
        assert client.get(base, headers=cs).json() == [one]
        original = dict(updated={**store.handoff(), "model_id": store.pid})
        rev = post(original, 200, first + "/review", store.owner)
        post({**original, "review": rev["review"], "confirmed": True}, 200, first + "/close", store.owner)
        assert not client.get(base, headers=cs).json()
        post(payload, 409)
        assert "scope" not in next(follow_work.FOLLOW_DIR.glob("*.json")).read_text(encoding="utf8")
