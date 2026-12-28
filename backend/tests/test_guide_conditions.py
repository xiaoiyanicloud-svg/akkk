"""专业交付、保养及异常标注的原件范围和授权边界。"""
from uuid import uuid4

from fastapi.testclient import TestClient

from app.services import guide_parse as parse
from tests.test_p0_r2_remediation import app, clean_r2_env, _login


def test_condition_rows_reject_incomplete_misplaced_or_unsafe_values():
    for line in (
        "专业安装｜交付｜请由专业人员处理。｜已核对。｜准备：配件、配件",
        "专业安装｜交付｜请由专业人员处理。｜已核对。｜准备：配件、",
        "使用教程｜展开｜展开。｜放稳。｜准备：说明书",
        "使用教程｜展开｜展开。｜放稳。｜异常：请重试",
        "使用教程｜展开｜展开。｜放稳。｜异常：无法停止｜其他",
        "使用教程｜展开｜展开。｜放稳。｜异常：",
        "日常保养｜清洗｜必须由专业人员处理。｜处理完。｜异常：阻力大",
        "专业维护｜清洗｜请向店铺核实。｜已交接。｜异常：阻力大",
    ):
        assert not parse.approved_line(line), line
    assert parse.guidance_from_line("日常保养｜维护｜仅限专业人员操作。") == {"care": "professional"}
    assert not parse.guidance_from_line("使用教程｜擦净｜擦净表面。")
    assert parse.guidance_from_line("专业安装｜交付｜核对。｜已交付。｜准备：底座、定位卡") == {
        "preparation": ["底座", "定位卡"]}


def test_conditions_are_scoped_to_authorized_evidence(clean_r2_env):
    base = "/api/v1/merchant"
    raw = """品牌：合成纸岸
产品：桌面展架
型号：K36
使用教程｜展开底脚｜沿导槽展开。｜底脚放平。｜异常：支脚无法固定
日常保养｜表面清洁｜用软布擦拭表面。｜表面整洁。
专业维护｜支架维护｜请由专业人员处理。
型号：K36-S
使用教程｜展开底脚｜沿导槽展开。｜底脚放平。｜异常：底板变形"""
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        def post(url, payload, status=200):
            r = client.post(base + url, headers=owner, json=payload)
            assert r.status_code == status, r.text[:250]
            return r.json()

        receipt = client.post(base + "/sources", headers=owner, data={"receipt_key": uuid4().hex},
                              files={"file": ("操作说明.txt", raw.encode())}).json()["receipt"]
        grant, = receipt["bindings"]
        request = dict(bindings=[{k: grant[k] for k in ("binding_id", "grant_rev")}], consent=True)
        inspect = "/guide-intake/inspect"
        assert not post(inspect, request)["guidance"]
        request["model_code"] = "K36"
        assert not post(inspect, {**request, "consent": False})["guidance"]
        packet = post(inspect, request)
        op, personal, service = packet["targets"]
        assert packet["guidance"] == {
            op["key"]: {"stop_condition": "支脚无法固定"},
            personal["key"]: {"care": "personal"}, service["key"]: {"care": "professional"}}
        assert service["kind"] == "professional"
        op["visibility"] = ["public"]
        req = dict(**request, digest=packet["digest"], brand="合成纸岸", name="桌面展架",
                   request_key=uuid4().hex, targets=[op])
        adopt = "/guide-intake/adopt"
        post(adopt, {**req, "targets": [{**op, "guidance": {"stop_condition": "底板变形"}}]}, 422)
        d = post(adopt, req)
        t, = d["targets"]
        assert t["guidance"] == {"stop_condition": "支脚无法固定"} and not t["online"]
        path = base + "/products/" + d["product_id"] + "/guide-draft"
        assert client.get(path, headers=_login(client, "purespring_cs")).status_code == 403
        assert client.get(path, headers=_login(client, "nordheat_boss")).status_code == 404
        assert client.get("/api/h5/models/" + d["product_id"] + "/published").status_code in (403, 404, 409)
