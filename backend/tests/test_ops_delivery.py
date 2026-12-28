"""只用隔离 SQLite 和临时运营记录，覆盖具名权限、开通、排队和试点版本边界。"""
import json

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security import hash_password
from app.services import ops_delivery
from tests.test_lookup_release import Store, app, clean_r2_env, key


@pytest.fixture
def operator(clean_r2_env, monkeypatch, tmp_path):
    password = key()
    monkeypatch.setattr(ops_delivery, "PRIVATE", tmp_path)
    monkeypatch.setattr(settings, "ops_environment", "synthetic")
    monkeypatch.setattr(settings, "ops_accounts", {"named_operator": hash_password(password)})
    with TestClient(app) as c:
        origin = {"Origin": "http://testserver"}
        login = dict(username="named_operator", password=password)
        assert c.post("/internal/api/login", json=login).status_code == 403
        session = c.post("/internal/api/login", headers=origin, json=login)
        assert session.status_code == 200
        yield c, {**origin,"x-ops-csrf": session.json()["csrf"]}


def test_ops_isolation_and_opening(operator, tmp_path, monkeypatch):
    c, h = operator
    url = "/internal/api/onboarding"
    body = dict(request_key=key(), reference="COMPANY-A", name="同名企业",
                username="TestMember_A", password=key(), channel="AMAZON_PURE_SUPPORT",
                identity=True, brand=True, contact=True, owner=True)
    def open_company(status=200, **changes):
        r = c.post(url, headers=h, json={**body, **changes})
        assert r.status_code == status, r.text
        return r.json()
    assert c.post(url, json=body, headers={"origin": "http://testserver"}).status_code == 403
    open_company(422, brand=False)
    first = open_company()
    assert open_company()["replayed"] and not first["replayed"]
    open_company(409, request_key=key(), name="其他企业")
    open_company(409, request_key=key(), channel="STANDARD_DIRECT")
    assert open_company(request_key=key(), reference="company-a") == {**first,"replayed":True}
    open_company(409, reference="different")
    open_company(409, password=key())
    conflict = open_company(409, request_key=key(), username="testmember_a", reference="COMPANY-B")
    assert first["merchant_id"] not in str(conflict)
    second = open_company(request_key=key(), username="testmember_b", reference="COMPANY-B")
    assert second["merchant_id"] != first["merchant_id"]
    queue = c.get("/internal/api/queue")
    assert queue.status_code == 200, queue.text
    rows = [row for row in queue.json()["items"] if row["merchant_name"] == body["name"]]
    assert len(rows) == 2 and all(row["owner"] and not row["product_id"] for row in rows)
    assert not any(x in queue.text for x in ("username","password","unit_save_cost","photo_url","financial_basis","private-sources"))
    audit = [json.loads(f.read_text(encoding="utf-8")) for f in (tmp_path/"synthetic"/"audit").glob("*.json")]
    assert all(r["actor"] == "named_operator" for r in audit)
    assert first["merchant_id"] in {r["target"] for r in audit if r["result"] == "completed"}
    assert body["password"] not in str(audit)
    token = c.post("/api/merchant/login",json={"username":body["username"],"password":body["password"]})
    assert token.status_code == 200
    user = {"Authorization": "Bearer "+token.json()["access_token"]}
    products = "/api/v1/merchant/products"
    product = dict(short_code="ak-new-model", template_type="mech_v1", model_code="M4",
                   name_i18n={"zh":"文件架"},brand_name_i18n={"zh":"合成名"})
    assert c.post(products, headers=user, json=dict(**product,channel_compliance_profile="STANDARD_DIRECT")).status_code == 403
    assert c.post(products, headers=user, json=dict(**product,channel_compliance_profile="AMAZON_PURE_SUPPORT")).status_code == 200
    path = products + "/ak-new-model/entries"
    assert c.post(path, headers=user, json={"token_key":"outside-entry","channel_limit":"STANDARD_DIRECT"}).status_code == 403
    for token, extra in [("pure-entry", {"channel_limit":"AMAZON_PURE_SUPPORT"}), ("default-entry", {})]:
        r = c.post(path, headers=user, json={"token_key":token, **extra})
        assert r.status_code == 200 and "AMAZON_PURE_SUPPORT" in r.text
    assert c.patch("/api/merchant/settings", headers=user, json={"unit_save_cost":10,"cross_border_mode":False}).status_code == 403
    cookie = c.cookies.get("ak_ops_id")
    assert c.post("/internal/api/logout",headers=h,json={}).status_code == 200
    c.cookies.set("ak_ops_id",cookie,path="/internal")
    assert c.get("/internal/api/queue",headers=user).status_code == 401
    monkeypatch.setattr(settings,"ops_accounts",{})
    assert c.get("/internal/").status_code == 404


def test_queue_uses_published_entry_channel(operator):
    c, _ = operator
    company = Store(c, "pure-single", channel="AMAZON_PURE_SUPPORT")
    company.release(company.prepare(0))
    entry = "auto-pure"
    r = c.post(company.url+"/entries", headers=company.owner, json={"token_key":entry})
    assert r.status_code == 200 and not r.json()["channel_limit"]
    public = c.get(company.read, params={"entry":entry})
    assert public.status_code == 200 and public.json()["locked_channel"] == "AMAZON_PURE_SUPPORT"
    queue = c.get("/internal/api/queue").json()["items"]
    item = next(row for row in queue if row["product_id"] == company.pid)
    assert item["channel"] == "STANDARD_DIRECT"
    assert next(e for e in item["entries"] if e["token"] == entry)["channel"] == public.json()["locked_channel"]


def test_ops_pilot_version_and_uncertainty(operator, tmp_path, monkeypatch):
    c,h=operator
    company=Store(c,"trial-fresh")
    url="/internal/api/pilot/"+company.pid
    assert c.get(url).status_code == 409
    company.release(company.prepare(0))
    body=dict(request_key=key(), event_id=company.base, revision=0, topic="fit",
              source="synthetic", evidence="DEMO-01", opportunities=6,found=5,assisted=3,
              repeated=1,missed=1,unknown=2,baseline=5,current=4,maintenance=12,volume=5,
              attempts=6, independent=3, abandoned=1, mistakes=0, unresolved=0,
              need_handoff=2, handed_over=1, setup_minutes=24,
              comparable=True, verified=True, safe=True, decision="guide")
    def submit(code,**changes):
        response=c.post(url,headers=h,json={**body,**changes})
        assert response.status_code == code, response.text
        return response.json()
    submit(403,source="observed")
    # 仅检查计算口径，以下合成数值不会进入现场记录。
    sample=ops_delivery.Pilot.model_validate({**body,"source":"observed","missed":3})
    assert ops_delivery.net_minutes(sample) is None
    assert ops_delivery.net_minutes(sample.model_copy(update={"missed":0})) == -7
    assert ops_delivery.net_minutes(sample.model_copy(update={"missed":0,"verified":False})) is None
    positive=sample.model_copy(update={"missed":0,"volume":20})
    assert ops_delivery.pilot_metrics(positive)=={"minutes":8,"payback_weeks":3}
    for bad in ({"unresolved":1},{"abandoned":None},{"attempts":None},{"comparable":False},{"safe":False}):
        assert ops_delivery.pilot_metrics(positive.model_copy(update=bad))["payback_weeks"] is None
    assert ops_delivery.pilot_metrics(positive.model_copy(update={"volume":5}))["payback_weeks"] is None
    submit(422,handed_over=3)
    submit(422,abandoned=4)
    submit(422,found=8)
    submit(422,extra_chat="禁止录入")
    submit(409,event_id="old")
    result=submit(200)
    assert result["minutes"] is None and submit(200)==result
    assert c.get(url).json()["latest"]==result
    submit(409,request_key=key())
    assert submit(200,request_key=key(),revision=1,current=None)["revision"]==2
    queue=c.get("/internal/api/queue")
    assert queue.status_code==200 and body["evidence"] not in queue.text
    company.release(company.prepare(1))
    assert c.get(url).json()["latest"]["revision"]==0
    submit(409,request_key=key(),revision=2)


def test_reserved_tenant_requires_separate_identity(operator):
    import asyncio
    from app.core.database import AsyncSessionLocal
    from app.models.db_models import Merchant, ProductEntry, ProductModel

    async def reserved():
        async with AsyncSessionLocal() as db:
            db.add(Merchant(id="blank-org", name="独立企业", cross_border_mode=True))
            await db.flush()
            db.add(ProductModel(id="blank-product", merchant_id="blank-org", code="M4", config_json={}))
            await db.flush()
            db.add(ProductEntry(merchant_id="blank-org", product_id="blank-product",
                                token_key="reserved-p", status="reserved"))
            await db.commit()
    asyncio.run(reserved())
    c, h = operator
    path="/internal/api/onboarding"
    body=dict(request_key=key(), reference="AUTH-01", name="独立企业", password=key(),
              username="first101",channel="AMAZON_PURE_SUPPORT",identity=True,brand=True,contact=True,owner=True)
    assert c.post(path, headers=h,json=body).status_code==200
    body.update(existing_id="blank-org", username="first102", request_key=key())
    assert c.post(path, headers=h,json=body).status_code==409
    row=next(r for r in c.get("/internal/api/queue").json()["items"] if r["merchant_id"]=="blank-org")
    assert row["can_open"] and row["entries"][0]["status"]=="reserved"
    body.update(reference="AUTH-02",request_key=key())
    assert c.post(path,headers=h,json=body).status_code==200
    row=next(r for r in c.get("/internal/api/queue").json()["items"] if r["merchant_id"]=="blank-org")
    assert not row["can_open"] and row["owner"] and row["entries"][0]["status"]=="reserved"
    body.update(existing_id=None,username="first103",request_key=key())
    assert c.post(path,headers=h,json=body).status_code==409


def test_ops_shared_login_logout_rotation_and_tls(operator, tmp_path, monkeypatch):
    from app.api import ops_routes
    import subprocess
    import sys
    import os
    from pathlib import Path

    c, h = operator
    sid = c.cookies.get("ak_ops_id")
    password_hash = settings.ops_accounts["named_operator"]
    sessions = list((tmp_path/"runtime"/"ops-synthetic").glob("*.json"))
    assert len(sessions)==1 and all(x not in sessions[0].read_text() for x in [sid,password_hash])
    # 另一个独立 Python 进程按相同配置识别会话。凭据不经命令行或日志传递。
    worker = """from app.api import ops_routes
from pathlib import Path
import sys,json
folder, sid = json.loads(sys.stdin.read())
ops_routes.delivery.PRIVATE=Path(folder)
user=ops_routes.session_store(sid)
print(user['name'] if user else 'none')
"""
    def check():
        return subprocess.check_output([sys.executable, "-c", worker], cwd=Path(__file__).parents[1],
            text=True, input=json.dumps([str(tmp_path),sid]), env={**os.environ,
            "APP_SECRET":settings.app_secret,"OPS_ACCOUNTS":json.dumps(settings.ops_accounts),
            "OPS_ENVIRONMENT":"synthetic"}).strip()
    assert check()=="named_operator"
    assert c.post("/internal/api/logout",headers=h,json={}).status_code==200
    assert check()=="none"
    assert ops_routes.session_store(sid) is None
    monkeypatch.setattr(settings, "ops_environment", "field")
    assert c.post("/internal/api/login",headers=h,json={}).status_code==403
    monkeypatch.setattr(settings, "ops_environment", "synthetic")
    secret = key()
    monkeypatch.setattr(settings,"ops_accounts",{"new_ops":hash_password(secret)})
    assert c.post("/internal/api/login",headers=h,json={"username":"new_ops","password":secret}).status_code==200
    assert c.get("/internal/api/session").status_code==200
    monkeypatch.setattr(settings,"ops_accounts",{"new_ops":hash_password(key())})
    assert c.get("/internal/api/session").status_code==401
