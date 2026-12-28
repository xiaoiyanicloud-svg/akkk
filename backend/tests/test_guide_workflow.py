"""资料起步、复核和发布边界。使用原接口注册的空白商品与一次性原件。"""
from copy import deepcopy
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.services import guide_directory, guide_parse
from tests.test_p0_r2_remediation import app, clean_r2_env, _login

V = "/api/v1/merchant"
INSPECT = V + "/guide-intake/inspect"
ADOPT = V + "/guide-intake/adopt"


def key():
    return uuid4().hex


def test_section_requires_explicit_title_after_page_change():
    lines = [{"page": 1, "line": 1, "text": "【安装教程】"},
             {"page": 1, "line": 2, "text": "放好底座：将底座放在平面。"},
             {"page": 2, "line": 3, "text": "另款说明：本页仅作示意。"}]
    assert guide_parse.section_index({"lines": lines}) == {
        2: ["安装教程", "放好底座", "将底座放在平面。"]
    }


def test_heading_and_step_extraction():
    raw = """型号：R35
【使用教程】
展开背板：①提起支架。②展开背板。
【其他说明】
备注：不能放在此处。
开箱清单｜核对配件｜底板：内袋、背板：外盒
型号：R35-S
配件安装｜展开支脚｜按下卡扣。｜支脚固定。"""
    f = {"status": "read", "name": "说明书.txt", "binding_id": "document",
         "lines": [{"line": n, "text": s} for n, s in enumerate(raw.splitlines(), 1)]}
    def parse(code):
        return guide_parse.parse_files([f], model_code=code, consent=True)["targets"]

    assert not parse(None) and not parse("R3")
    use, box = parse("R35")
    assert [s["instruction"] for s in use["steps"]] == ["提起支架。", "展开背板。"]
    assert box["kind"] == "checklist" and [s["location"] for s in box["steps"]] == ["内袋", "外盒"]
    assert len(parse("R35-S")) == 1 and parse("R35-S")[0]["scope"] == "accessory"


def test_category_declarations_require_exact_authorized_scope():
    lines = ["适用性｜安装指南｜不适用", "型号：T-35", "适用性｜配件安装｜不适用",
             "适用性｜安装指南｜适用", "适用性｜安装指南｜不适用", "型号：T-35-S", "适用性｜故障排查｜适用"]
    file = dict(binding_id="x", name="说明书.txt", status="read",
                lines=[dict(line=i, text=s) for i, s in enumerate(lines, 1)])

    def marks(code, consent=True):
        return guide_parse.parse_files([file], model_code=code, consent=consent)["applicability"]

    assert not marks(None) and not marks("T-35", False)
    assert [(m["category"], m["line"]) for m in marks("T-35")] == [("install", 4), ("install", 5)]
    assert [m["category"] for m in marks("T-35-S")] == ["fault"]


def test_authorization_conflict_and_review(clean_r2_env, monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "guide_release_mode", "disabled")
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        cs = _login(client, "purespring_cs")
        other = _login(client, "nordheat_boss")
        def post(path, body, status=200, actor=owner):
            r = client.post(path, headers=actor, json=body)
            assert r.status_code == status, r.text[:200]
            return r.json()

        def material(result):
            content = f"品牌：合成品牌\n产品：折叠画板\n型号：ART-42\n第2页\n使用教程｜展开｜沿导槽展开。｜{result}"
            content += "\n适用性｜安装指南｜" + ("不适用" if "齐平" in result else "适用")
            response = client.post(V + "/sources", headers=owner, data={"receipt_key": key()},
                                   files={"file": ("操作.txt", content.encode("utf-8"))})
            assert response.status_code == 200, response.text
            binding, = response.json()["receipt"]["bindings"]
            assert binding["product_id"] is None
            return binding

        one, two = material("边角齐平。"), material("呈直角。")
        req = {"consent": True, "bindings": [
            {k: b[k] for k in ("binding_id", "grant_rev")} for b in (one, two)]}
        post(INSPECT, req, 401, {})
        post(INSPECT, req, 403, cs)
        post(INSPECT, req, 404, other)
        assert not post(INSPECT, {**req, "consent": False})["targets"]
        view = post(INSPECT, req)
        assert len(view["applicability"]) == 2
        conflict, = view["conflicts"]
        assert len(conflict["keys"]) == len(set(conflict["keys"])) == 2
        selected = conflict["keys"][next(i for i, text in enumerate(conflict["options"]) if "齐平" in text)]
        row, = [t for t in view["targets"] if t["key"] == selected]
        assert row["binding_id"] == one["binding_id"]
        row["visibility"] = ["public", "assistant"]
        payload = dict(**req, model_code="ART-42", name="折叠画板", brand="合成品牌",
                       digest=view["digest"], targets=[row], request_key=key())
        post(ADOPT, {**payload, "targets": view["targets"]}, 422)
        post(ADOPT, payload, 403, cs)
        draft = post(ADOPT, payload)
        mark, = draft["applicability"]
        assert mark["binding_id"] == one["binding_id"] and mark["status"] == "不适用" and mark["line"] == 6
        assert post(ADOPT, payload)["product_id"] == draft["product_id"]
        post(ADOPT, {**payload, "name": "改名"}, 409)
        pid = draft["product_id"]
        url = V + "/products/" + pid
        assert client.get(url + "/guide-draft", headers=other).status_code == 404
        assert client.get(url + "/guide-draft", headers=cs).status_code == 403
        t, = draft["targets"]
        assert t["valid"] and not t["approved"] and not t["online"]
        assert t["titles"] == ["展开", "展开（第 2 页）"]
        row.update(key=t["key"], title=t["titles"][1])
        edit = {"target": row, "expected_revision": draft["revision"], "request_key": key()}
        wrong = deepcopy(edit)
        wrong["target"]["steps"][0]["instruction"] = "用力敲击。"
        post(url + "/guide-edit", wrong, 422)
        fresh = post(url + "/guide-edit", edit)
        assert fresh["applicability"] == [mark]
        post(url + "/guide-edit", {**edit, "request_key": key()}, 409)
        current, = fresh["targets"]
        decision = {"item_id": current["item_id"], "rev": current["rev"], "confirmed": True,
                    "duties": current["required_duties"], "person": "purespring_boss",
                    "visibility": current["visibility"]}
        for fields, status in (({"person": "没有此人"}, 403), ({"rev": t["rev"]}, 409),
                               ({"visibility": ["public"]}, 409), ({"confirmed": False}, 409)):
            post(url + "/guide-review", {"items": [{**decision, **fields}], "request_key": key()}, status)
        review = {"items": [decision], "request_key": key()}
        post(url + "/guide-review", review, 403, cs)
        approved = post(url + "/guide-review", review)
        assert approved["targets"][0]["approved"] and not approved["targets"][0]["online"]
        assert not client.get(url + "/publications", headers=owner).json()["items"]
        assert client.get(f"/api/h5/models/{pid}/published").status_code in (403, 404, 409)
        frozen = {"request_key": key(), "base_event_id": None, "retain_from_base": True,
                  "selected_items": [{"item_id": current["item_id"], "rev": current["rev"],
                                      "audience_keys": approved["audience_keys"]}]}
        assert approved["can_trial"] is False
        post(url + "/candidates", frozen, 422)
        monkeypatch.setattr(settings, "guide_release_mode", "local")
        assert client.get(url + "/guide-draft", headers=owner).json()["can_trial"]
        snap = post(url + "/candidates", {**frozen, "request_key":key()})["snapshot"]
        base = url + "/candidates/" + snap["snapshot_id"]
        preview = client.get(base + "/preview", headers=owner).json()
        cases = preview["required_trials"]
        assert len(cases) == 4
        sign = dict(snapshot_id=snap["snapshot_id"], manifest_digest=snap["manifest_digest"],
                    base_event_id=None, agreed=True, authorized_name="合成负责人", request_key=key())
        post(url+"/publications", sign, 422)
        for case in cases:
            params = dict(case_key=case["case_key"], audience_key=case["audience_key"],
                          manifest_digest=snap["manifest_digest"])
            start = post(base+"/trial-sessions", dict(**params, request_key=key()))
            session = start["session_id"]
            events = base+"/trial-sessions/"+session+"/events"
            check = dict(**params, executor_kind="human_trial", result="pass", trial_session_id=session,
                         observed={"external_links_count":0}, request_key=key())
            if case["path_kind"] == "guide_question":
                answer = post(events, dict(event_type="guide_ask",payload={
                    "question":case["question"] or "能机洗吗"}))
                assert answer["answer"]["result"] == case["expected_terminal"]
            else:
                end = dict(event_type="guide_finish" if case["path_kind"]=="guide_success" else "guide_handoff",
                           payload=dict(item_id=case["task_id"],rev=case["task_rev"]))
                assert client.post(events,headers=owner,json=end).status_code in (409,422)
                for step in case["required_step_ids"]:
                    post(events,dict(event_type="guide_step",payload={"step_id":step}))
                post(events,end)
            post(base+"/checks",check)
        assert not client.get(url + "/publications", headers=owner).json()["items"]
        post(url+"/publications",dict(sign,request_key=key()),403,cs)
        post(url+"/publications",dict(sign,request_key=key(),manifest_digest="0"*64),409)
        monkeypatch.setattr(settings, "guide_release_mode", "disabled")
        post(url+"/publications",dict(sign,request_key=key()),409)
        monkeypatch.setattr(settings, "guide_release_mode", "local")
        body=dict(sign,request_key=key())
        pub=post(url+"/publications",body)["publication"]
        assert post(url+"/publications",body)["publication"] == pub
        monkeypatch.setattr(settings, "guide_release_mode", "disabled")
        public=client.get(f"/api/h5/models/{pid}/published")
        assert public.status_code == 200 and "沿导槽展开" in public.text
        assert len(client.get(url+"/publications",headers=owner).json()["items"]) == 1


def test_links_require_whole_product_and_forward_direction():
    from app.services.guide_objects import allows_link
    box = dict(category="install", kind="checklist", scope="product")
    handover = dict(box, kind="professional")
    use = dict(category="use", kind="action", scope="product")
    assert allows_link(box, handover) and allows_link(handover, use)
    for parent in (handover, dict(box, category="manual", kind="diagram"),
                   dict(box, category="manual", kind="reference"), dict(box, category="fault", kind="diagnose")):
        assert allows_link(parent, use)
        assert not allows_link(parent, dict(use, scope="accessory"))
        assert not allows_link(dict(parent, scope="accessory"), use)
        assert not allows_link(use, parent)
    assert not allows_link(box, use)


def test_linked_private_drafts_pin_the_reviewed_destination(clean_r2_env):
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")

        def post(path, body, status=200):
            response = client.post(path, headers=owner, json=body)
            assert response.status_code == status, response.text[:200]
            return response.json()

        content = ("品牌：合成品牌\n产品：升降画台\n型号：ART-32\n"
                   "开箱清单｜检查附件｜画台：外箱内、夹子：内袋｜数量相符。\n"
                   "安装教程｜现场交付｜必须由专业人员安装，交付前请勿操作。｜安装人员确认交付。\n"
                   "使用教程｜放入画纸｜确认已由专业人员交付，压住纸面。｜纸面平整。")
        upload = client.post(V + "/sources", headers=owner, data={"receipt_key": key()},
                             files={"file": ("手册.txt", content.encode("utf-8"))})
        source, = upload.json()["receipt"]["bindings"]
        req = dict(consent=True, model_code="ART-32",
                   bindings=[{k: source[k] for k in ("binding_id", "grant_rev")}])
        view = post(INSPECT, req)
        box, handover, use = view["targets"]
        for t in view["targets"]:
            t["visibility"] = ["public"]
        handover["related"] = use["key"]
        use["prerequisite"] = "确认已由专业人员交付"
        body = dict(**req, brand="合成品牌", name="升降画台", digest=view["digest"],
                    targets=[use, handover, box])
        for dest, status in ((box["key"], 422), (use["key"], 422), ("missing", 409)):
            box["related"] = dest
            post(ADOPT, dict(**body, request_key=key()), status)
        box["related"] = handover["key"]
        draft = post(ADOPT, dict(**body, request_key=key()))
        by_kind = {t["kind"]: t for t in draft["targets"]}
        for parent, child in (("checklist", "professional"), ("professional", "action")):
            assert by_kind[parent]["related"] == by_kind[child]["item_id"]
            assert by_kind[parent]["related_rev"] == by_kind[child]["rev"]
        url = V + "/products/" + draft["product_id"]
        use.update(key=by_kind["action"]["key"], aliases=["压住纸面"])
        changed = post(url + "/guide-edit", dict(target=use, expected_revision=draft["revision"],
                                                request_key=key()))
        stale, = [t for t in changed["targets"] if t.get("related_stale")]
        assert stale["kind"] == "professional"
        decision = dict(item_id=stale["item_id"], rev=stale["rev"], confirmed=True,
                        duties=stale["required_duties"], person="purespring_boss", visibility=stale["visibility"])
        post(url + "/guide-review", dict(items=[decision], request_key=key()), 409)


def test_release_mode_fails_closed(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "guide_release_mode", "local")
    assert guide_directory.release_enabled()
    for field, value in (("ops_environment","field"), ("database_url","postgresql+asyncpg://invalid"),
                         ("app_secret",type(settings).model_fields["app_secret"].default),
                         ("admin_base_url","https://example.invalid"), ("guide_release_mode","unknown")):
        with monkeypatch.context() as patch:
            patch.setattr(settings,field,value)
            assert not guide_directory.release_enabled()


def test_bare_headings_colon_headings_and_standalone_checklist():
    raw = """品牌：极简光研
产品名称：极简护眼台灯
完整型号：L2-PRO
说明书
产品参数：输入5V/2A，额定功率10W
开箱清单：灯体×1、电源线×1、说明书×1
安装教程
安装底盘：将灯杆插入底座卡槽并顺时针旋紧。
日常操作与保养
日常保养：请使用干燥柔软超细纤维布擦拭灯罩。
故障排查：
通电不亮：请检查电源线是否插紧，若仍不亮请停止使用并联系店铺。"""
    f = {"status": "read", "name": "粘贴资料.txt", "binding_id": "b1",
         "lines": [{"line": n, "text": s} for n, s in enumerate(raw.splitlines(), 1)]}
    parsed = guide_parse.parse_files([f], model_code=None, consent=True)
    assert parsed["selected"] == "L2-PRO"
    assert parsed["notices"] == []
    assert [(t["category"], t["kind"], t["title"]) for t in parsed["targets"]] == [
        ("manual", "reference", "产品参数"),
        ("install", "checklist", "开箱清单"),
        ("install", "action", "安装底盘"),
        ("use", "action", "日常保养"),
        ("fault", "diagnose", "通电不亮"),
    ]
    standalone = """型号：L2-PRO
开箱清单：灯体×1、电源线×1"""
    f2 = {"status": "read", "name": "清单.txt", "binding_id": "b2",
          "lines": [{"line": n, "text": s} for n, s in enumerate(standalone.splitlines(), 1)]}
    parsed2 = guide_parse.parse_files([f2], model_code=None, consent=True)
    assert parsed2["notices"] == []
    assert [(t["category"], t["kind"], t["title"]) for t in parsed2["targets"]] == [
        ("install", "checklist", "开箱清单"),
    ]


def test_device_image_manual_tag_and_live_support_contact(clean_r2_env, monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "guide_release_mode", "local")
    png_1x1 = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0"
        b"\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")

        def post(path, body, status=200):
            r = client.post(path, headers=owner, json=body)
            assert r.status_code == status, r.text[:300]
            return r.json()

        doc = (
            "品牌：极简光研\n"
            "产品名称：极简护眼台灯\n"
            "完整型号：L2-DEV\n"
            "安装教程\n"
            "安装底盘：将灯杆插入底座卡槽。\n"
            "日常操作与保养\n"
            "日常保养：用干布擦拭灯罩。\n"
            "故障排查\n"
            "通电不亮：检查电源线是否插紧。\n"
        )
        txt_res = client.post(V + "/sources", headers=owner, data={"receipt_key": key()},
                              files={"file": ("说明.txt", doc.encode("utf-8"))})
        assert txt_res.status_code == 200, txt_res.text
        txt_b, = txt_res.json()["receipt"]["bindings"]

        img_res = client.post(V + "/sources", headers=owner,
                              data={"receipt_key": key(), "purpose_tags": "manual"},
                              files={"file": ("lamp.png", png_1x1, "image/png")})
        assert img_res.status_code == 200, img_res.text
        img_src = img_res.json()["receipt"]
        img_b, = img_src["bindings"]
        grant = post(f"{V}/sources/{img_src['source_id']}/bindings", {
            "version_no": img_src["version_no"],
            "request_key": key(),
            "decision": "grant",
            "binding_id": img_b["binding_id"],
            "expected_grant_rev": img_b["grant_rev"],
            "product_id": img_b["product_id"],
            "context_key": img_b["context_key"],
            "purpose_tags": ["manual"],
            "redaction_state": img_b["redaction_state"],
            "ai_allowed": False,
            "rights": ["internal_read", "display_copy", "public_display"],
            "allowed_channels": img_b["allowed_channels"],
            "allowed_locales": img_b["allowed_locales"],
        })["binding"]

        req = {"consent": True, "bindings": [
            {k: b[k] for k in ("binding_id", "grant_rev")} for b in (txt_b, grant)
        ]}
        view = post(INSPECT, req)
        assert view["notices"] == ["lamp.png · 图片未提取技术事实"]
        for t in view["targets"]:
            t["visibility"] = ["public", "assistant"]

        # Step photo restricted to ["manual"] must still be rejected for install targets.
        bad_targets = deepcopy(view["targets"])
        bad_targets[0]["photo_id"] = grant["binding_id"]
        post(ADOPT, dict(**req, model_code="L2-DEV", name="极简护眼台灯", brand="极简光研",
                         digest=view["digest"], targets=bad_targets, request_key=key()), 403)

        # Whole-machine device_id with purpose_tags=["manual"] succeeds across install/use/fault.
        draft = post(ADOPT, dict(**req, model_code="L2-DEV", name="极简护眼台灯", brand="极简光研",
                                 digest=view["digest"], targets=view["targets"],
                                 device_id=grant["binding_id"], request_key=key()))
        pid = draft["product_id"]
        url = f"{V}/products/{pid}"
        assert draft["device_id"] == grant["binding_id"]
        assert all(t["valid"] for t in draft["targets"])

        items = [{
            "item_id": t["item_id"], "rev": t["rev"], "confirmed": True,
            "duties": t["required_duties"], "person": "purespring_boss", "visibility": t["visibility"],
        } for t in draft["targets"]]
        approved = post(url + "/guide-review", {"items": items, "request_key": key()})
        selected = [{"item_id": t["item_id"], "rev": t["rev"], "audience_keys": approved["audience_keys"]}
                    for t in approved["targets"]]
        snap = post(url + "/candidates", {
            "request_key": key(), "base_event_id": None, "retain_from_base": True, "selected_items": selected,
        })["snapshot"]
        base = f"{url}/candidates/{snap['snapshot_id']}"
        cases = client.get(base + "/preview", headers=owner).json()["required_trials"]
        for case in cases:
            params = dict(case_key=case["case_key"], audience_key=case["audience_key"],
                          manifest_digest=snap["manifest_digest"])
            session = post(base + "/trial-sessions", dict(**params, request_key=key()))["session_id"]
            events = f"{base}/trial-sessions/{session}/events"
            if case["path_kind"] == "guide_question":
                post(events, {"event_type": "guide_ask", "payload": {"question": case["question"] or "能机洗吗"}})
            else:
                for step in case["required_step_ids"]:
                    post(events, {"event_type": "guide_step", "payload": {"step_id": step}})
                end_type = "guide_finish" if case["path_kind"] == "guide_success" else "guide_handoff"
                post(events, {"event_type": end_type, "payload": {"item_id": case["task_id"], "rev": case["task_rev"]}})
            post(base + "/checks", dict(**params, executor_kind="human_trial", result="pass",
                                        trial_session_id=session, observed={"external_links_count": 0}, request_key=key()))
        pub = post(url + "/publications", dict(
            snapshot_id=snap["snapshot_id"], manifest_digest=snap["manifest_digest"],
            base_event_id=None, agreed=True, authorized_name="purespring_boss", request_key=key(),
        ))["publication"]

        live = client.get(f"/api/h5/models/{pid}/published")
        assert live.status_code == 200, live.text
        live_json = live.json()
        assert "暂停或更新中" not in live_json["support_contact"]["message"]

        # Revoking the device_id image binding must immediately block the published guide.
        post(f"{V}/sources/{img_src['source_id']}/bindings", {
            "version_no": img_src["version_no"],
            "request_key": key(),
            "decision": "revoke",
            "binding_id": grant["binding_id"],
            "expected_grant_rev": grant["grant_rev"],
            "reason": "撤回整机图展示授权",
        })
        revoked = client.get(f"/api/h5/models/{pid}/published")
        assert revoked.status_code in (403, 409, 423) or (
            revoked.status_code == 200
            and revoked.json()["tasks"] == []
            and revoked.json()["directory"]["targets"] == []
            and revoked.json()["items"] == {}
        ), revoked.text
        post(url + "/suspensions", {"request_key": key(), "expected_event_id": pub["event_id"], "reason": "暂停测试"})
        susp = client.get(f"/api/h5/models/{pid}/published")
        assert susp.status_code == 423
        detail = susp.json()["detail"]
        msg = detail["support_contact"]["message"] if isinstance(detail, dict) else str(detail)
        assert "暂停" in msg
