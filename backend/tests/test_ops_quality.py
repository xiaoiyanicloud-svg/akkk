"""使用真实冻结、试走、正式签发链路验证运营抽查。"""
import asyncio
import json

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.database import AsyncSessionLocal
from app.services import ops_quality
from tests.test_lookup_release import Store, app, clean_r2_env, key


def _request(service, *args):
    async def run():
        async with AsyncSessionLocal() as db:
            return await service(db, *args)
    return asyncio.run(run())


def _reject(status, pid, payload):
    with pytest.raises(HTTPException) as exc:
        _request(ops_quality.check, pid, payload)
    assert exc.value.status_code == status


def test_ops_quality_scoped_cases_redaction_republication(clean_r2_env):
    with TestClient(app) as client:
        s = Store(client, "qa-probes")
        row = s.prepare(0)
        assert not _request(ops_quality.quality, s.pid)["scopes"]
        s.release(row)
        info = _request(ops_quality.quality, s.pid)
        scope = next(o for o in info["scopes"] if o["entry_code"] == s.pid)
        assert info["event_id"] == s.base and scope["ready"]
        assert (scope["locked_channel"], scope["lang"], scope["variant"], scope["pack"], scope["spec"]) == (
            "STANDARD_DIRECT", "zh", "圆环", "default", "default")
        probe = dict(scope_id=scope["scope_id"], event_id=s.base, request_key=key(), case_id="fit")
        cases = {}
        for case in scope["cases"]:
            cid = case["case_id"]
            result = _request(ops_quality.check, s.pid, dict(probe, case_id=cid, request_key=key()))
            assert result["passed"], result
            cases[cid] = (result["buyer"], result["support"])
            assert set(result) == {"event_id", "scope_id", "case_id", "passed", "buyer", "support"}
        assert cases == {
            "fit": ("answer", "answer"), "scope": ("clarify", "clarify"), "risk": ("hazard", "hazard"),
            "context": ("handoff", "rejected"), "manual": ("manual", "manual"),
            "failed": ("handoff", "handoff"), "unknown": ("handoff", "handoff"),
        }
        rendered = json.dumps(info, ensure_ascii=False)
        for forbidden in ("技术甲", "适配表与回执", "Q7-A", "support_proof", "source_id", "reply", "http:"):
            assert forbidden not in rendered
        for field in ("question", "proof", "entry_code", "task_ref", "lang", "variant", "spec", "pack"):
            _reject(422, s.pid, dict(probe, **{field: "不可写入"}))
        _reject(409, s.pid, dict(probe, scope_id="d" * 32))
        _reject(409, s.pid, dict(probe, case_id="unknown-case"))
        s.release(s.prepare(1))
        _reject(409, s.pid, probe)
        _reject(409, s.pid, dict(probe, event_id=s.base))
        renewed = _request(ops_quality.quality, s.pid)
        assert {o["variant"] for o in renewed["scopes"]} == {"圆环", "横条"}
        s.narrow(0)
        assert all(o["variant"] != "圆环" for o in _request(ops_quality.quality, s.pid)["scopes"])


def test_ops_quality_unexpected_decision_is_not_passed(clean_r2_env, monkeypatch):
    from app.api import support_routes
    original = support_routes.resolve_assist

    async def inconsistent(*args, **kwargs):
        result = await original(*args, **kwargs)
        result["reply"] = "此处模拟客服和买家不一致的私密信息"
        return result

    with TestClient(app) as client:
        s = Store(client, "qa-restrict", owner="nordheat_boss", channel="AMAZON_PURE_SUPPORT")
        s.release(s.prepare(0))
        scope = _request(ops_quality.quality, s.pid)["scopes"][0]
        assert scope["locked_channel"] == "AMAZON_PURE_SUPPORT"
        payload = dict(scope_id=scope["scope_id"], event_id=s.base, request_key=key(), case_id="fit")
        assert _request(ops_quality.check, s.pid, payload)["passed"]
        monkeypatch.setattr(support_routes, "resolve_assist", inconsistent)
        result = _request(ops_quality.check, s.pid, dict(payload, request_key=key()))
        assert not result["passed"] and "私密信息" not in str(result)

