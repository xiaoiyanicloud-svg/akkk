"""小灵本地辅助，只取本次发布范围，故障和未核实事实不复用成技术依据。"""
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.schemas.api_schemas import H5AiAssistRequest
from app.services.ling_svc import answer_public
from tests.test_lookup_release import Store, clean_r2_env, _login, app


def ask(question, **kw):
    return H5AiAssistRequest(model_id="test-local", question=question, **kw)


def test_full_title_question_order_and_negation():
    names = ["合上盖板", "调节高度", "展开支架"]
    view = {"model_code": "CX-04", "directory": {"targets": [
        {"item_id": str(i), "category": "use", "title": title, "ai_citable": True,
         "summary": "核准的操作。", "steps": []} for i, title in enumerate(names)
    ]}}
    for i, text in enumerate(["怎么把盖板合上呢", "高度怎么调整呀", "请问展开支架怎么弄"]):
        result = answer_public(view, ask(text))
        assert result.result == "answer" and result.task_ref == str(i)
    for suffix in ("怎么操作", "怎样操作？", "如何操作呢"):
        result = answer_public(view, ask("调节高度" + suffix))
        assert result.result == "answer" and result.task_ref == "1"
    for text in ["调节高度怎么操作，维修收费吗", "调节高度和清洗怎么操作", "别调节高度怎么操作",
                 "别把盖板合上", "不调节高度", "调节高度和展开支架", "展开支架能承重多少",
                 "怎么把盖板合上并清洗", "我的型号是 CX-04-S，调节高度"]:
        result = answer_public(view, ask(text))
        assert result.result == "handoff" and not result.citation


def test_local_assistance_scoped_target_context_and_faults():
    view = {"model_code": "CX-04", "event_id": "current", "directory": {"targets": [
        {"item_id": "1", "category": "use", "title": "打开杯盖", "summary": "按住盖顶。",
         "aliases": ["怎么开盖"], "steps": [{"item_id": "2", "instruction": "找到标记。", "location": "盖顶左侧"}]},
        {"item_id": "3", "category": "fault", "title": "指示灯未熄灭", "summary": "先核实状态。",
         "aliases": ["还亮", "提示还亮"]},
        {"item_id": "4", "category": "fault", "title": "无水", "summary": "检查位置。", "aliases": ["不出水"]},
    ]}}
    for row in view["directory"]["targets"]:
        assert not answer_public(view, ask(row["title"])).citation
        row["ai_citable"] = True
    for question in ("怎么种草", "今天天气怎么样", "不是 CX-04，这个怎么开盖", "款式保修多久"):
        reply = answer_public(view, ask(question))
        assert reply.result == "handoff" and not reply.task_ref and not reply.citation
    assert answer_public(view, ask("如何开启杯盖")).task_ref == "1"
    assert answer_public(view, ask("CX-04-S 如何开启杯盖")).reason == "model"
    assert answer_public(view, ask("我用的是 X88，怎么开盖")).reason == "model"
    assert answer_public(view, ask("在哪里", step_id="2")).answer == "盖顶左侧 找到标记。"
    assert answer_public(view, ask("这个天气好吗", task_ref="1")).result == "handoff"
    assert answer_public(view, ask("打开杯盖试过了还是不行")).reason == "tried"
    assert not answer_public(view, ask("盒子写着 Q7-B")).facts.marking
    assert answer_public(view, ask("怎么开盖", mode="manual")).result == "manual"
    with pytest.raises(HTTPException):
        answer_public(view, ask("具体位置", task_ref="3", step_id="2"))
    with pytest.raises(HTTPException):
        answer_public(view, ask("怎么开盖", event_id="previous"))
    assert answer_public(view, ask("还亮")).reason == "ask_attempted"
    assert answer_public(view, ask("没查过", task_ref="3")).reason == "try_once"
    assert answer_public(view, ask("查过仍亮", task_ref="3")).reason == "tried"
    assert answer_public(view, ask("还亮，冒烟了", task_ref="3")).result == "hazard"
    for question, ref in (("提示灯还是亮着", "3"), ("怎么不出水", "4")):
        reply = answer_public(view, ask(question))
        assert reply.reason == "ask_attempted" and reply.task_ref == ref
        assert answer_public(view, ask("还没查过", task_ref=ref)).reason == "try_once"
        assert answer_public(view, ask("已查，还是一样", task_ref=ref)).reason == "tried"
    assert answer_public(view, ask("已经试过了，还是不出水")).reason == "tried"
    assert answer_public(view, ask("我没试过，但是说错了我已经试过了")).reason == "conflict"
    for question in ("冒 烟了，能打开杯盖吗", "机型不明，有烧焦味", "冒火花，不出水"):
        hazard = answer_public(view, ask(question, mode="manual", task_ref="wrong", event_id="old"))
        assert hazard.result == "hazard" and not hazard.task_ref and not hazard.citation
    view["directory"]["targets"].append({"item_id": "5", "title": "打开杯盖", "category": "install", "ai_citable": True})
    assert answer_public(view, ask("打开杯盖")).result == "handoff"


def test_assist_public_confirmation_isolation_and_copy_checks(clean_r2_env):
    with TestClient(app) as client:
        cs = _login(client, "purespring_cs")
        s = Store(client, "qa-ring")
        s.release(s.prepare(0))
        context = s.handoff()
        assert client.post("/api/h5/ai-assist", json={
            "model_id": s.pid, "event_id": s.base, "question": "外盒写着 Q7-B"}).status_code == 409
        assert client.post(s.support + "/assist", headers=cs, json={
            "question": "核对", "event_id": s.base}).status_code == 409

        def buyer(question, **more):
            return client.post("/api/h5/ai-assist", json={
                "model_id": s.pid, "entry_code": s.pid, "lang": "zh", "event_id": s.base, "question": question, **more})

        def desk(question, **more):
            return client.post(s.support + "/assist", headers=cs, json={
                "question": question, **context, **more})

        first = buyer("外盒写着 Q7-B")
        assert first.status_code == 200 and "no-store" in first.headers["cache-control"]
        assert buyer("哪种雨伞能用吗").json()["reason"] == "no_match"
        assert buyer("买哪种滤芯更好？").json()["reason"] == "ask_variant"
        assert buyer("滤芯型号是什么？").json()["reason"] == "ask_variant"
        assert first.json()["facts"]["marking"] == "Q7-B" and first.json()["options"] == ["圆环"]
        assert buyer("外盒写着 甲-23").json()["facts"]["marking"] == "甲-23"
        assert first.json()["missing"] == "variant" and "Q7-A" not in first.text
        assert buyer("盒子写的是 Q7-B").json()["facts"] == first.json()["facts"]
        second = buyer("我家面板是圆环，包装没拆", facts=first.json()["facts"])
        assert second.json()["result"] == "confirm" and "Q7-A" not in second.text
        facts = second.json()["facts"]
        assert facts["variant"] == "圆环" and facts["sealed"] is True
        request = {"facts": facts, "confirmed": True}
        reply = buyer("核对", **request).json()
        assert buyer("圆环", **request).json()["expected_marking"] == "Q7-A"
        assert buyer("不是圆环", **request).json()["result"] == "handoff"
        assert not buyer("这里能机洗吗", **request).json().get("citation")
        assert reply["result"] == "mismatch" and reply["expected_marking"] == "Q7-A"
        assert "Q7-A" in reply["citation"]["text"]
        assert buyer("不是圆环", facts=facts).json()["result"] == "handoff"
        assert buyer("机身是 F55，外盒写着 Q7-B", **request).json()["result"] == "handoff"
        assert buyer("有烧焦味，外盒是 Q7-B", variant="冲突款", **request).json()["result"] == "hazard"
        danger = desk("有烧焦味，外盒是 Q7-B").json()
        assert danger["result"] == "hazard" and danger["reply"] and not danger["citation"]
        assert not danger["link"] and "Q7-A" not in danger["reply"]
        assert buyer("圆环", event_id=None, **request).status_code == 409
        assert buyer("圆环", entry_code="missing", **request).status_code == 404
        assert desk("订单号 123456789045").status_code == 422
        preview = desk("面板是圆环，外盒印着 Q7-B，未拆封").json()
        assert preview["facts"]["variant"] == "圆环" and not preview["reply"] and not preview["citation"]
        assert desk("型号", **request).json()["reply"].startswith("Q7")
        stale = s.base
        row = s.prepare(1)
        missing = desk("我的是横条，买哪款？").json()
        assert missing["reason"] == "unknown_variant" and missing["facts"]["variant"] == "横条"
        reply = desk("我的是横条，买哪款？", confirmed=True, facts=missing["facts"])
        assert "Q7-B" not in reply.text and reply.status_code == 409
        s.freeze(row)
        assert buyer("我的是横条，买哪款？").json()["result"] == "handoff"
        s.trial()
        s.publish()
        assert desk("型号", event_id=stale, **request).status_code == 409
        assert buyer("型号", event_id=stale, **request).status_code == 409
        assert buyer("圆环或横条").json()["reason"] == "conflict"
        fixed = {**facts, "variant": "横条"}
        context = s.handoff("横条")
        assert not desk("之前是圆环", confirmed=True, facts=fixed, channel="restricted").json().get("citation")
        answer = desk("核对", confirmed=True, facts=fixed, channel="restricted")
        assert answer.status_code == 200 and not answer.json()["link"]
        assert "Q7-B" in answer.json()["reply"] and "Q7-A" not in answer.text
        assert all(word not in answer.text for word in ("技术甲", "技术乙", "成本", "http", "内部"))
        other = Store(client, "qa-two", owner="nordheat_boss", mark="ZA39", channel="AMAZON_PURE_SUPPORT")
        other.release(other.prepare(0))
        assert client.post(other.support + "/assist", headers=cs, json={
            "event_id": other.base, "question": "圆环"}).status_code == 404
        assert buyer("圆环", entry_code=other.pid, **request).status_code == 403
        for owner, foreign in ((s, other), (other, s)):
            photo = client.get(owner.read).json()["lookup"]["panels"][0]["photo_url"]
            foreign_photo = client.get(foreign.read).json()["lookup"]["panels"][0]["photo_url"]
            assert client.get(photo).status_code == 200
            hybrid = photo.split("/media/")[0] + "/media/" + foreign_photo.split("/media/")[1].split("?")[0] + "?" + photo.split("?")[1]
            assert client.get(hybrid).status_code in (403, 404, 409)
            trial = owner.url + owner.candidate + "/preview"
            source = "/api/v1/merchant/sources/" + owner.table["source_version_id"] + "/download"
            for private in (trial, source):
                assert client.get(private, headers=cs).status_code == 403
                assert client.get(private, headers=foreign.owner).status_code in (403, 404)
            assert client.get(owner.url + foreign.candidate + "/preview", headers=owner.owner).status_code in (403, 404)
            assert client.get(source, headers=owner.owner).status_code == 200
        foreign_lang = buyer("圆环", lang="de", **request)
        assert "Q7-A" not in foreign_lang.text and foreign_lang.json()["reason"] == "locale"
        alt = client.post("/api/h5/ai-assist", json={
            "model_id": other.pid, "entry_code": other.pid, "lang": "zh", "question": "盒子写的是 ZA39-X", "event_id": other.base,
        }).json()
        assert alt["facts"]["marking"] == "ZA39-X" and not alt["expected_marking"]
        alt = client.post("/api/h5/ai-assist", json={
            "model_id": other.pid, "entry_code": other.pid, "lang": "zh", "question": "圆环", "event_id": other.base, **request,
        }).json()
        assert alt["expected_marking"] == "ZA39-A" and alt["result"] == "mismatch"
        context = s.handoff()
        s.narrow(0)
        assert desk("型号", **request).status_code == 409
        assert "Q7-A" not in desk("型号", **request).text and "Q7-A" not in buyer("核对", **request).text
        s.post("/suspensions", {"expected_event_id": s.base, "reason": "独立测试停发"})
        assert desk("型号", confirmed=True, facts=fixed).status_code == 423
        assert buyer("圆环", **request).status_code == 423
