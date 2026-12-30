"""从普通商家资料到发布回读的回归。只使用隔离合成库。"""
from io import BytesIO
import json
from types import SimpleNamespace
from zipfile import ZipFile
from uuid import uuid4

from fastapi.testclient import TestClient

from app.services.official_state_svc import resolve_safe_support_contact
from app.services.support_contact import safe_contact
from tests.legacy_sample import authorization
from tests.test_p0_r2_remediation import _login, app, clean_r2_env

V = "/api/v1/merchant"


def key():
    return uuid4().hex


def test_contact_is_typed_and_stale_save_cannot_replace_live_contact(clean_r2_env):
    with TestClient(app) as client:
        auth = _login(client, "purespring_boss")
        created = client.post(V + "/products", headers=auth, json={
            "short_code": "c-" + key()[:12], "model_code": "CK-001",
            "name_i18n": {"zh": "演练产品"}, "brand_name_i18n": {"zh": "测试店"},
            "channel_compliance_profile": "STANDARD_DIRECT",
        }).json()
        pid = created["product_id"]
        url = f"{V}/products/{pid}/support-contact"

        def product():
            return next(p for p in client.get(V + "/workspace", headers=auth).json()["products"] if p["id"] == pid)

        before = product()
        for field in ("label", "phone", "email", "service_hours", "note"):
            assert client.patch(url, headers=auth, json={field: "本款配件全部免费补发"}).status_code == 422
        assert client.patch(url, headers=auth, json={"note": "免费上门"}).status_code == 422
        assert client.patch(url, headers=auth, json={"phone": "400-123-4567", "note": "按住 10 秒"}).status_code == 422
        assert product()["contact_version"] == before["contact_version"]
        data = {"phone": "400-123-4567", "service_hours": "周一至周五 9:00-21:00", "note": "请在原订单内咨询",
                "expected_contact_version": before["contact_version"]}
        res = client.patch(url, headers=auth, json=data)
        assert res.status_code == 200, res.text
        assert res.json()["contact_version"] != before["contact_version"]
        assert client.patch(url, headers=auth, json={**data, "phone": "400-999-9999"}).status_code == 409
        assert product()["live_contact"]["phone"] == data["phone"]
        assert client.patch(url, headers=auth, json={"expected_contact_version": res.json()["contact_version"]}).status_code == 200
        assert product()["live_contact"] == {}


def test_legacy_contact_filtered_without_losing_legitimate_handoff():
    raw = {"label": "任意操作", "phone": "400-800-2026", "service_hours": "随时免费上门", "note": "赔偿保证"}
    pm = SimpleNamespace(code="TEST", config_json={"emergency_contact": raw})
    shop = SimpleNamespace(name="测试", contact_wechat="操作说明")
    contact = resolve_safe_support_contact(pm, shop, channel="STANDARD_DIRECT", suspended=False)
    assert contact["phone"] == raw["phone"]
    assert not set(contact).intersection({"label", "note", "service_hours", "wechat"})
    assert safe_contact(raw, "AMAZON_PURE_SUPPORT") == {}
    assert safe_contact(raw, "UNKNOWN") == {}
    assert safe_contact({"service_hours": "25:00-26:00"}, "STANDARD_DIRECT") == {}


def test_receipt_rechecks_redaction_even_when_bytes_are_unchanged(clean_r2_env):
    with TestClient(app) as client:
        auth = _login(client, "purespring_boss")
        params = {"receipt_key": key(), "pasted_text": "型号：DR-55\n说明书｜查看说明｜原标签位于右侧。"}
        def upload(redaction):
            return client.post(V + "/sources", headers=auth, data={**params, "redaction_state": redaction})
        initial = upload("not_applicable")
        assert initial.is_success
        assert upload("not_applicable").json()["idempotent_replay"]
        assert upload("pending").status_code == upload("redacted").status_code == 409
        assert upload("unknown").status_code == 422
        params["receipt_key"] = key()
        pending = upload("pending")
        assert pending.is_success and upload("not_applicable").status_code == 409
        grant = pending.json()["receipt"]["bindings"][0]
        refusal = client.post(V + "/guide-intake/inspect", headers=auth, json={
            "bindings": [{k: grant[k] for k in ("binding_id", "grant_rev")}], "consent": True,
        })
        assert refusal.status_code == 422


def test_deterministic_answers_skip_generic_body_hits_and_non_citable_parts(monkeypatch):
    import asyncio
    from app.services import ling_llm_svc as ling
    from tests.test_ling_llm_architecture import _ask, _lamp_bundle
    bundle = _lamp_bundle()
    monkeypatch.setattr(ling.settings, "ling_llm_enabled", False)
    items = bundle["directory"]["targets"]
    fault = next(t for t in items if t["category"] == "fault")
    fault.update(title="换过了灯还亮", summary="核对外包装滤芯代号是否与机身标识相同。")
    fault["steps"][0]["instruction"] = fault["summary"]
    bundle["directory"]["targets"] = [fault]
    for question, expected in [("机身能用湿巾擦拭吗", "no_match"), ("换过了灯还亮", "ask_attempted"),
                               ("我已经试过了灯还亮", "tried"), ("能免费补发吗", "no_match")]:
        req = _ask(question)
        local = ling.answer_local(bundle, req)
        live = asyncio.run(ling.answer_public_with_llm(bundle, req))
        assert live == local and local.reason == expected, (question, local)
    box = next(t for t in items if t["kind"] == "checklist")
    box["ai_citable"] = False
    bundle["directory"]["targets"] = [box]
    result = ling.answer_local(bundle, _ask("少了一个螺丝怎么办"))
    assert "六角扳手" not in result.answer and result.citation is None
    assert not any(a.type == "open_target" for a in result.actions)


def _word_bytes(xml, attachment=False):
    from io import BytesIO
    from zipfile import ZipFile
    from app.services.guide_documents import NS
    out = BytesIO()
    with ZipFile(out, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", f'<w:document xmlns:w="{NS[1:-1]}"><w:body>{xml}</w:body></w:document>')
        if attachment:
            archive.writestr("word/media/image.png", b"fake")
    return out.getvalue()


def test_document_layout_and_coverage_are_per_source(clean_r2_env):
    from io import BytesIO
    from pypdf import PdfWriter
    from app.services.guide_documents import word_lines

    def paragraph(text):
        return f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>"

    paragraphs = "".join(map(paragraph, ["品牌：测试商家", "产品：演练款", "型号：WD-18", "产品说明书｜查看标记｜标记位于盒盖。"]))
    source = _word_bytes(paragraphs)
    grid = "<w:tbl><w:tr>" + "".join(f"<w:tc>{paragraph(t)}</w:tc>" for t in ["部件", "数量"]) + "</w:tr></w:tbl>"
    assert word_lines(_word_bytes(grid)) == (["部件\t数量"], {1: "正文第 1 表 · 表内第 1 行"})
    doc = PdfWriter()
    for _ in range(201):
        doc.add_blank_page(width=60, height=60)
    pdf = BytesIO()
    doc.write(pdf)
    with TestClient(app) as client:
        auth = _login(client, "purespring_boss")
        refs, ids = [], []
        for name, data in [("纯文字.docx", source), ("含图.docx", _word_bytes(paragraphs, True)),
                           ("超页.pdf", pdf.getvalue()), ("行太长.txt", b"a"*1801),
                           ("长文.txt", b"x"*160001), ("无效.docx", _word_bytes("<!DOCTYPE xxx>"))]:
            upload = client.post(V + "/sources", data={"receipt_key": key()},
                                 headers=auth, files={"file": (name, data)})
            assert upload.status_code == 200, upload.text
            receipt = upload.json()["receipt"]
            binding, = receipt["bindings"]
            refs.append({k: binding[k] for k in ("binding_id", "grant_rev")})
            ids.append(receipt["source_version_id"])
        req = {"bindings": refs, "consent": True}
        view = client.post(V + "/guide-intake/inspect", headers=auth, json=req).json()
        good, = [f for f in view["files"] if f["status"] == "read"]
        assert good["usable_lines"] == 4 and good["lines"][3]["position"].startswith("正文第 4 段")
        issues = {f["name"]: f["issue"] for f in view["files"] if f["status"] == "unread" and not f["lines"]}
        assert issues == {"含图.docx": "word_layout", "行太长.txt": "line_limit", "长文.txt": "character_limit",
                          "超页.pdf": "page_limit", "无效.docx": "word_layout"}
        row, = view["targets"]
        body = {**req, "model_code": "WD-18", "brand": "测试商家", "name": "演练款", "request_key": key(),
                "targets": [row], "digest": view["digest"]}
        bad = dict(row, binding_id=refs[1]["binding_id"])
        assert client.post(V + "/guide-intake/adopt", headers=auth, json={**body, "targets": [bad]}).status_code == 422
        adopted = client.post(V + "/guide-intake/adopt", headers=auth, json=body)
        assert adopted.status_code == 200, adopted.text
        assert adopted.json()["targets"][0]["valid"]
        # 每页只取两份，新上传不打乱旧游标。原始全量契约保持不变。
        cursor, seen = None, []
        while True:
            params = {"limit": 2, "unfiled": 1}
            if cursor:
                params["before"] = cursor
            chunk = client.get(V + "/sources", headers=auth, params=params).json()
            seen.extend(v["source_version_id"] for v in chunk["items"])
            cursor = chunk["next"]
            if not cursor:
                break
            assert len(seen) < 30
        assert set(ids) <= set(seen) and len(seen) == len(set(seen))
        subset = client.get(V + "/sources", headers=auth, params={"version_id": ids[1:3]}).json()
        assert set(subset) == {"items"} and {v["source_version_id"] for v in subset["items"]} == set(ids[1:3])
        other = _login(client, "nordheat_boss")
        assert client.get(V + "/sources", headers=other, params={"before": ids[0]}).status_code == 404
        assert client.get(V + "/sources?limit=101", headers=auth).status_code == 422


def _source(client, auth, text, name="原文.txt"):
    response = client.post(V+"/sources", data={"receipt_key": key()}, headers=auth,
                           files={"file": (name, text if isinstance(text, bytes) else text.encode())})
    assert response.status_code == 200, response.text
    b, = response.json()["receipt"]["bindings"]
    return {k: b[k] for k in ("binding_id", "grant_rev")}


def _ok(client, auth, path, body, expected=200):
    response = client.post(V+path, headers=auth, json=body)
    assert response.status_code == expected, response.text[:800]
    return response.json()


def _review_and_freeze(client, auth, draft):
    url = f"/products/{draft['product_id']}"
    reviews = [{"item_id": t["item_id"], "rev": t["rev"], "duties": t["required_duties"],
                "confirmed": True, "person": "purespring_boss", "visibility": t["visibility"]}
               for t in draft["targets"] if not t["approved"] and t["visibility"]]
    reviewed = _ok(client, auth, url+"/guide-review", {"items": reviews, "request_key": key()})
    assert all(t["approved"] for t in reviewed["targets"] if t["visibility"])
    items = [dict(item_id=r["item_id"], rev=r["rev"], audience_keys=reviewed["audience_keys"]) for r in reviews]
    return _ok(client, auth, url+"/candidates", dict(base_event_id=draft["state_event_id"], request_key=key(),
                                                     retain_from_base=True, selected_items=items))["snapshot"]


def test_numbered_document_exact_heading_model_and_uncertain_codes(clean_r2_env, monkeypatch):
    from app.core.config import settings
    from app.services import guide_parse
    monkeypatch.setattr(settings, "guide_release_mode", "local")
    raw = """合成澄泉 演练用净水机 CQ-07A 使用说明
一、包装与适配
本机适配滤芯 AU-7，包装内含主机、说明卡和定位片各一。
二、怎么看是否提示换芯
请看面板上标有滤芯字样的区域，观察这里的提示图标。
三、换过了灯还亮
先核对外包装与机身的代号。看不清时，请联系原店铺客服核实。"""
    assert guide_parse.cover_code(raw.splitlines()[0]) == "CQ-07A"
    for title in ["CQ-07A / CQ-07B 使用说明", "替换滤芯 AU-7 使用说明", "CQ-07A 系列 使用说明",
                  "CQ-07A-PRO 及 CQ-07A 使用手册", "CQ-07A/07B 使用说明"]:
        assert not guide_parse.cover_code(title)
    assert guide_parse.cover_code("净水机 CQ-07A-PRO 使用说明") == "CQ-07A-PRO"
    with TestClient(app) as client:
        auth = _login(client, "purespring_boss")
        word = _word_bytes(''.join("<w:p><w:r><w:t>"+t+"</w:t></w:r></w:p>" for t in raw.splitlines()))
        req = {"bindings": [_source(client, auth, word, "原文.docx")], "consent": True}
        view = _ok(client, auth, "/guide-intake/inspect", req)
        assert view["selected"] == "CQ-07A" and len(view["models"]) == 1
        part, = view["pending_codes"]
        assert part["line"] == 3 and part["codes"] == ["AU-7"] and part["reason"] == "accessory"
        assert [t["line"] for t in view["targets"]] == [5, 7]
        assert all(t["kind"] == "reference" and not t["steps"][0]["expected_result"] for t in view["targets"])
        for t in view["targets"]:
            t["visibility"] = ["public"]
        payload = dict(**req, model_code="CQ-07A", name="演练用净水机", brand="合成澄泉", request_key=key(),
                       targets=view["targets"], digest=view["digest"])
        bad = dict(view["targets"][0], line=3, title="包装与适配", summary=raw.splitlines()[2])
        _ok(client, auth, "/guide-intake/adopt", dict(payload, targets=[bad]), 422)
        adopted = _ok(client, auth, "/guide-intake/adopt", payload)
        for t in adopted["targets"]:
            assert [c["line"] for c in t["context"]] == [1, t["line"]-1]
            assert t["excerpt"] == raw.splitlines()[t["line"]-1]
        assert _review_and_freeze(client, auth, adopted)["snapshot_id"]


def test_manual_choice_is_local_and_other_codes_are_not_facts(clean_r2_env):
    with TestClient(app) as client:
        auth = _login(client, "purespring_boss")
        raw = "合成测试 CQ-08A 使用说明\n外盒标记在底面。\n适配滤芯 AX-7。\nCQ-08A / CQ-08B 使用说明\n背板标有型号。"
        req = {"bindings": [_source(client, auth, raw)], "consent": False}
        view = _ok(client, auth, "/guide-intake/inspect", req)
        assert view["source"] == "manual" and not view["targets"] and not view["models"]
        def body(number):
            text = raw.splitlines()[number-1]
            row = dict(key=key(), binding_id=req["bindings"][0]["binding_id"], line=number, category="manual",
                       kind="reference", title=text[:2], summary=text, aliases=[], failure="", visibility=["public"],
                       prerequisite="", scope="product", steps=[dict(title=text[:2], instruction=text, expected_result="")])
            return dict(**req, model_code="CQ-08A", name="合成测试", brand="合成", request_key=key(),
                        targets=[row], digest=view["digest"])
        for n in [1, 3, 4, 5]:
            _ok(client, auth, "/guide-intake/adopt", body(n), 422)
        assert _ok(client, auth, "/guide-intake/adopt", body(2))["targets"][0]["valid"]


def _walk_and_sign(client, auth, draft, snapshot):
    product = f"/products/{draft['product_id']}"
    base = product+"/candidates/"+snapshot["snapshot_id"]
    preview = client.get(V + base + "/preview", headers=auth).json()
    cases = preview["required_trials"]
    compact = client.get(V + base + "/preview?compact=true", headers=auth).json()
    assert compact["required_trials"] == cases and compact["slices"] == preview["slices"]
    assert not compact["snapshot"]["checks"] and not compact["case_views"] and not compact["public_bundle"]
    assert len(json.dumps(compact)) < len(json.dumps(preview))
    def progress():
        return client.get(V + product + "/guide-draft", headers=auth).json()["pending_trial"]
    before = progress()
    assert before["snapshot_id"] == snapshot["snapshot_id"] and not before["passed"] and before["total"] == len(cases)
    for case in cases:
        params = dict(case_key=case["case_key"], audience_key=case["audience_key"],
                      manifest_digest=snapshot["manifest_digest"])
        session = _ok(client, auth, base+"/trial-sessions", dict(**params, request_key=key()))["session_id"]
        events = base+"/trial-sessions/"+session+"/events"
        if case["path_kind"] == "guide_question":
            resp = _ok(client, auth, events, dict(event_type="guide_ask",
                                                  payload={"question": case["question"] or "能机洗吗"}))
            assert resp["answer"]["result"] == case["expected_terminal"]
        else:
            for step in case["required_step_ids"]:
                _ok(client, auth, events, dict(event_type="guide_step", payload={"step_id": step}))
            event = "guide_finish" if case["path_kind"] == "guide_success" else "guide_handoff"
            _ok(client, auth, events, dict(event_type=event, payload={"item_id": case["task_id"], "rev": case["task_rev"]}))
        _ok(client, auth, base+"/checks", dict(**params, executor_kind="human_trial", result="pass",
            trial_session_id=session, observed={"external_links_count": 0}, request_key=key()))
    assert progress()["passed"] == len(cases)
    sign = dict(snapshot_id=snapshot["snapshot_id"], manifest_digest=snapshot["manifest_digest"],
                base_event_id=draft["state_event_id"], agreed=True, authorized_name="合成负责人", request_key=key())
    result = _ok(client, auth, product+"/publications", sign)["publication"]
    assert _ok(client, auth, product+"/publications", sign)["publication"] == result
    assert progress() is None
    return result


def test_replacement_preserves_three_live_targets_and_fences_stale_editors(clean_r2_env, monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "guide_release_mode", "local")
    raw = """型号：QQ-42
产品说明书｜查看标记｜核对外盒右侧的标记。
开箱清单：主机、说明卡、定位片
使用教程｜查看提示｜观察面板图标。｜可以看清图标。
故障排查｜换过了灯还亮｜核对外盒的标记。｜提示消失。"""
    with TestClient(app) as client:
        auth = _login(client, "purespring_boss")

        def prepared(text):
            req = {"bindings": [_source(client, auth, text)], "consent": True}
            result = _ok(client, auth, "/guide-intake/inspect", req)
            for row in result["targets"]:
                row["visibility"] = ["public", "assistant"]
            return dict(**req, model_code="QQ-42", name="演练款", brand="合成品牌", request_key=key(),
                        targets=result["targets"], digest=result["digest"])

        body = prepared(raw)
        assert len(body["targets"]) == 4
        first = _ok(client, auth, "/guide-intake/adopt", body)
        pid = first["product_id"]
        path = "/api/h5/models/"+pid+"/published"
        draft_path = V + f"/products/{pid}/guide-draft"
        assert not client.get(draft_path, headers=auth).json()["has_published_guide"]
        one = _walk_and_sign(client, auth, first, _review_and_freeze(client, auth, first))
        assert client.get(draft_path, headers=auth).json()["has_published_guide"]
        def offline():
            result = client.get(V + "/backup/offline.zip", headers=auth)
            assert result.status_code == 200, result.status_code
            with ZipFile(BytesIO(result.content)) as z:
                assert not any(name.startswith(("private-", "uploads/")) for name in z.namelist())
                data = json.loads(z.read("data.json"))
                assert json.loads(z.read("manifest.json")) == data
                html = z.read("index.html").decode("utf-8")
                assert "official(m, bIdx)" in html and "导出时点" in html
                assert "unit_return_loss" not in html and "binding_id" not in html
            row = next(r for r in data["models"] if r["id"] == pid)
            history = client.get(V + "/backup/status", headers=auth).json()["last_backup"]["inventory"]
            item = next(i for i in history if i["product_id"] == pid)
            assert item["availability"] == row["availability"]
            if row["published_v1"]:
                version = row["published_v1"]
                assert version["event_id"] == item["event_id"]
                assert item["slices"][0]["count"] == 4
                assert len(next(iter(version["slices"].values()))["directory"]["targets"]) == 4
                assert len(row["stickers"]) == 2
            return row

        before = client.get(path).json()["directory"]["targets"]
        assert len(before) == 4 and all(t["rev"] == 1 for t in before)
        row = next(t for t in first["targets"] if t["title"] == "查看标记")
        revision = prepared("型号：QQ-42\n产品说明书｜查看标记｜核对外盒左侧的标记。")
        revision.update(product_id=pid, expected_revision=first["revision"])
        new_key = revision["targets"][0]["key"]
        mapping = {"item_id": row["item_id"], "expected_rev": row["rev"]}
        _ok(client, auth, "/guide-intake/adopt", revision, 409)
        for wrong in [dict(mapping, expected_rev=2), dict(mapping, item_id=key()),
                      dict(mapping, replace_restricted=True),
                      dict(mapping, item_id=next(t["item_id"] for t in first["targets"] if t["category"] == "use"))]:
            _ok(client, auth, "/guide-intake/adopt", dict(revision, replacements={new_key: wrong}), 409)
        revision["replacements"] = {new_key: mapping}
        second = _ok(client, auth, "/guide-intake/adopt", revision)
        assert _ok(client, auth, "/guide-intake/adopt", revision)["revision"] == second["revision"]
        _ok(client, auth, "/guide-intake/adopt", dict(revision, request_key=key()), 409)
        same = next(t for t in second["targets"] if t["item_id"] == row["item_id"])
        assert not same["approved"] and not same["online"] and same["rev"] == 2 and "左侧" in same["excerpt"]
        assert same["binding_id"] != row["binding_id"] and not same["receipts"]
        assert sum(t["online"] and t["approved"] and t["rev"] == 1 for t in second["targets"]) == 3
        snap = _review_and_freeze(client, auth, second)
        still = client.get(path)
        assert still.json()["event_id"] == one["event_id"] and "右侧" in still.text and "左侧" not in still.text
        export1 = offline()
        assert export1["published_v1"]["event_id"] == one["event_id"] and "左侧" not in str(export1)
        two = _walk_and_sign(client, auth, second, snap)
        changed = client.get(path)
        assert two["event_id"] != one["event_id"] and changed.json()["event_id"] == two["event_id"]
        assert "左侧" in changed.text and "右侧" not in changed.text
        after = changed.json()["directory"]["targets"]
        assert {t["item_id"]: t["rev"] for t in after} == {
            t["item_id"]: (2 if t["item_id"] == row["item_id"] else 1) for t in before}
        export2 = offline()
        assert export2["published_v1"]["event_id"] == two["event_id"]
        assert "右侧" not in str(export2) and "左侧" in str(export2)
        _ok(client, auth, f"/products/{pid}/suspensions", {
            "expected_event_id": two["event_id"], "request_key": key(), "reason": "确认临时停用"})
        stopped = offline()
        assert not stopped["published_v1"] and not stopped["batches"] and not stopped["stickers"]
        assert "左侧" not in str(stopped) and "右侧" not in str(stopped)


def test_offline_copy_projects_only_public_text_and_escapes_html():
    from app.services.offline_content import _legacy_copy
    from app.services.backup_svc import _build_offline_viewer_html
    sample = {"unknown": "私有", "draft_content": "私有", "steps": [{
        "poster_url": "/uploads/test.png", "instruction": {"zh": "公开", "misc": "私有"},
        "extra": "私有", "internal_id": "私有", "warehouse_cost": 50,
    }]}
    safe = _legacy_copy(sample, "STANDARD_DIRECT")
    assert safe == {"steps": [{"poster_url": "", "instruction": {"zh": "公开"}}]}
    marker = "</script><strong>示例</strong>"
    html = _build_offline_viewer_html(marker, {"models": [], "merchant_name": marker})
    assert marker not in html and html.count("</script>") == 1


def test_manual_addition_keeps_real_origin_when_mixed_with_local_suggestions(clean_r2_env):
    with TestClient(app) as client:
        auth = _login(client, "purespring_boss")
        raw = ("型号：QQ-71\n外盒标记在底面。\n产品说明书｜看包装｜说明卡装在外盒中。\n" +
               "\n".join(f"适配滤芯 AX-{i}。" for i in range(101, 144)))
        req = {"bindings": [_source(client, auth, raw)], "consent": True}
        view = _ok(client, auth, "/guide-intake/inspect", req)
        assert [t["title"] for t in view["targets"]] == ["看包装"]
        assert len(view["pending_codes"]) == 43
        text = raw.splitlines()[1]
        extra = dict(key=key(), binding_id=req["bindings"][0]["binding_id"], line=2, category="manual",
                     kind="reference", title="外盒标记", summary=text, aliases=[], failure="", visibility=[],
                     prerequisite="", scope="product", steps=[dict(title="外盒标记", instruction=text, expected_result="")])
        body = dict(**req, model_code="QQ-71", name="合成测试", brand="合成", request_key=key(),
                    targets=view["targets"]+[extra], digest=view["digest"])
        _ok(client, auth, "/guide-intake/adopt", body, 422)
        result = _ok(client, auth, "/guide-intake/adopt", dict(body, manual_keys=[extra["key"]]))
        assert {t["title"]: t["origin"] for t in result["targets"]} == {"看包装": "ai_adopted", "外盒标记": "manual"}
        assert len(result["pending_codes"]) == 40 and result["pending_codes_total"] == 43
        assert result["image_sources"] == {}


def test_intake_preassembled_group_and_replacement_tools_are_not_loose_items(clean_r2_env):
    from app.services import guide_parse as engine

    with TestClient(app) as client:
        auth = _login(client, "purespring_boss")
        raw = ("型号：CP-80\n"
               "随箱清单：主机组件（管线、接头已接好）、说明卡\n"
               "包装：B\n随箱清单：520 mm 料管\n"
               "包装：C\n型号：CP-80\n随箱清单：580 mm 料管、700 mm 料管\n")
        alt = "型号：CP-80\n随箱清单：扳手随替换滤芯提供。\n说明书｜铭牌位置｜铭牌在背面。"
        third = "套餐：A\n型号：CP-80\n外包装标有红色标记。"
        req = dict(bindings=[_source(client, auth, raw), _source(client, auth, alt, "维修.txt"),
                             _source(client, auth, third, "套餐.txt")], consent=True)
        view = _ok(client, auth, "/guide-intake/inspect", req)
        assert view["selected"] == "CP-80"
        assert {t["title"] for t in view["targets"]} == {"随箱清单", "铭牌位置"}
        box = next(t for t in view["targets"] if t["kind"] == "checklist")
        assert [s["title"] for s in box["steps"]] == ["主机组件（管线、接头已接好）", "说明卡"]
        assert len([s for s in view["notices"] if "不能按整机通用" in s]) == 3
        req["consent"] = False
        manual = _ok(client, auth, "/guide-intake/inspect", req)
        bid = req["bindings"][0]["binding_id"]
        copied = engine._target("CP-80", bid, 4, ["随箱清单", "随箱清单", "520 mm 料管"])
        copied["visibility"] = ["public"]
        payload = dict(**req, model_code="CP-80", name="合成用具", brand="合成", request_key=key(),
                       targets=[copied], digest=manual["digest"])
        assert "整机通用" in _ok(client, auth, "/guide-intake/adopt", payload, 422)["detail"]
        for marker in ("包装 B", "C套餐", "替换装", "硬件：第2版", "Pack: B", "款式｜A"):
            restricted = engine.packaging_limits({"lines": [{"line": 1, "text": marker},
                                                            {"line": 2, "text": "型号：CP-80"}]})
            assert restricted == {1, 2}, marker
        assert engine._checklist_entries("组件（主体、接头、卡片") == ["组件（主体、接头、卡片"]


def test_pdf_artwork_reports_page_numbers_without_calling_them_read():
    from app.services.guide_sources import read_lines
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, NameObject

    pdf, stream = PdfWriter(), BytesIO()
    for page in range(1, 38):
        obj = pdf.add_blank_page(width=200, height=200)
        content = DecodedStreamObject()
        content.set_data(b"10 10 m 50 60 l S\n" if page == 37 else b"")
        obj[NameObject("/Contents")] = content
    pdf.write(stream)
    file = read_lines(SimpleNamespace(binding_id="synthetic"), SimpleNamespace(
        mime="application/pdf", original_name="合成.pdf"), stream.getvalue()).file
    assert file["visual_pages"] == [37] and file["page_count"] == 37
    assert file["status"] == "unread" and len(file["unread_pages"]) == 37 and not file["lines"]


def test_legacy_empty_or_wrong_template_keeps_reserved_and_spares_opt_out(clean_r2_env):
    from tests.legacy_sample import save_sample_content

    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        for i, name in enumerate(("合成 3D 打印机", "合成净水机")):
            data = _ok(client, owner, "/products", dict(
                model_code=f"CP-{81+i}", short_code=f"cp{81+i}", name_i18n={"zh": name},
                brand_name_i18n={"zh": "合成"}, template_type="water_v1"))
            pid, gid = data["product_id"], data["guide_id"]
            path = f"/guides/{gid}/authorize"
            _ok(client, owner, path, dict(confirmed_by="核对员"), 422)
            save_sample_content(client, owner, pid, gid)
            _ok(client, owner, path, dict(confirmed_by="  "), 422)
            if i == 0:
                assert "打印" in _ok(client, owner, path, dict(confirmed_by="核对员"), 422)["detail"]
                entries = client.get(V + "/entries?product_id=" + pid, headers=owner).json()["items"]
                assert entries and {e["status"] for e in entries} == {"reserved"}
                assert client.get("/api/h5/models/" + pid).status_code == 403
                continue
            item = dict(name_i18n={"zh": "合成卡片"}, sku="SP-T", part_cost=5)
            for flag in (1, "false", "true"):
                invalid = client.put(V+"/products/"+pid, json=dict(unit_return_loss=50,
                                     spares=[dict(item, allow_free_claim=flag)]), headers=owner)
                assert invalid.status_code == 422
            result = client.put(V+"/products/"+pid, json=dict(unit_return_loss=50, spares=[item]), headers=owner)
            assert result.status_code == 200
            _ok(client, owner, path, authorization(client, owner, gid, "核对员"))
            response = client.get("/api/h5/models/"+pid)
            assert response.status_code == 200 and response.json()["config"]["spares"][0]["allow_free_claim"] is False
            view = client.get(V+"/workspace", headers=owner).json()
            printer = next(product for product in view["products"] if product["id"] == "cp81")
            assert "水饮" in printer["legacy_template_issue"] and printer["guides"][0]["content"]["unboxing_items"]


def test_old_import_does_not_guess_sku_contact_or_walkthrough(clean_r2_env, monkeypatch):
    from app.services import ai_assist_svc as ai

    with TestClient(app) as client:
        auth = _login(client, "purespring_boss")
        path = "/ai/parse-manual"
        req = dict(model_code="CP-123", manual_text="型号：CP-123\n外壳印有产品标识。", reviews=["能免费补发吗？"])
        _ok(client, auth, path, dict(req, product_id="ro600"), 409)
        for value in ("", "一张纸", "型号：CP-456\n安装指南｜安装底座｜将底座放在桌面。｜底座平稳。",
                      "1.固定底座。\n3.安装卡片。", "包装：B\n安装指南｜安装底座｜将底座放在桌面。｜底座平稳。"):
            data = _ok(client, auth, path, dict(req, manual_text=value))
            assert not data["content"]["steps"] and not data["spares"] and not data["service_commitments"]
            assert not data["emergency_contact"].get("phone") and data["warnings"]
        manual = "型号：CP-123\n安装指南｜安装底座｜将底座放在桌面。｜底座平稳。"
        parsed = _ok(client, auth, path, dict(req, manual_text=manual))
        step, = parsed["content"]["steps"]
        assert "底座平稳" in step["instruction"]["zh"] and not step["poster_url"] and not step["photo_check"]

        async def simulated(**kwargs):
            return {"summary": "可免费领取", "service_commitments": [{"title": {"zh": "免费寄送"}}],
                    "content": {"steps": [dict(step, poster_url="fake", video_url="fake", photo_check={"enabled": True})]},
                    "spares": [dict(sku="S", name_i18n={"zh": "底座"}, part_cost=1, allow_free_claim=True)]}
        monkeypatch.setattr(ai.settings, "dashscope_api_key", "synthetic-only")
        monkeypatch.setattr(ai, "_call_openai_compat_json", simulated)
        monkeypatch.setattr(ai, "_call_gemini_json", simulated)
        checked = _ok(client, auth, path, dict(req, manual_text=manual))
        assert checked["source"] == "live_llm" and checked["spares"][0]["allow_free_claim"] is False
        assert not checked["service_commitments"] and "免费" not in checked["summary"]
        result, = checked["content"]["steps"]
        assert not result["poster_url"] and not result["video_url"] and not result["photo_check"]


def test_every_legacy_commitment_requires_policy_and_same_channel(clean_r2_env):
    from tests.legacy_sample import save_sample_content
    from app.services.legacy_public import _sanitize_cross_border_config

    merchant = SimpleNamespace(id="commitment-owner", cross_border_mode=False, deploy_config_json={})
    plain = {"title": {"zh": "核对配件"}, "desc": {"zh": "请提供型号。"}}
    rows = [plain, {"title": {"zh": "小件免 费直补"}}, {"desc": {"en": "Free replacement"}},
            {"title": {"de": "Kostenloser Ersatz"}}, {"title": {"zh": "联系"}, "desc": {"zh": "service@example.test"}}]
    for limited in (True, False):
        channel = "AMAZON_PURE_SUPPORT" if limited else "STANDARD_DIRECT"
        cfg = dict(service_commitments=rows, channel_compliance_profile=channel)
        projected = _sanitize_cross_border_config(cfg, merchant)
        assert projected["service_commitments"] == ([plain] if limited else [plain, rows[4]])
        assert len(cfg["service_commitments"]) == 5
    with TestClient(app) as client:
        auth = _login(client, "purespring_boss")
        data = _ok(client, auth, "/products", dict(model_code="AP-7", short_code="ap7",
                   name_i18n={"zh": "验收机"}, brand_name_i18n={"zh": "合成"}))
        pid, gid = data["product_id"], data["guide_id"]
        save_sample_content(client, auth, pid, gid)
        path = f"/guides/{gid}/authorize"
        params = dict(unit_return_loss=100, service_commitments=[plain, rows[1]])
        assert client.put(V+"/products/"+pid, headers=auth, json=params).status_code == 200
        assert "第 2 条" in _ok(client, auth, path, authorization(client, auth, gid, "核对"), 422)["detail"]
        assert client.get("/api/h5/models/"+pid).status_code == 403
        params["service_commitments"] = [plain]
        assert client.put(V+"/products/"+pid, headers=auth, json=params).status_code == 200
        _ok(client, auth, path, authorization(client, auth, gid, "核对"))
        assert client.get("/api/h5/models/"+pid).json()["config"]["service_commitments"] == [plain]


def test_exact_translated_measurements_compare_only_within_model_and_permission(clean_r2_env):
    with TestClient(app) as client:
        auth = _login(client, "purespring_boss")
        docs = [
            "型号：QP-6\n说明书｜容量｜250 毫升\n产品说明书｜容量｜250.0 mL\n说明书｜铭牌｜在侧面。",
            "Model: QP-6\nManual|Capacity|250 mL\nModel: QP-6B\nManual|Capacity|550 mL",
            "Modell: QP-6\nHandbuch|Fassungsvermögen|250 ml",
            "Model: QP-6\nManual|Capacity|500 mL",
        ]
        pins = [_source(client, auth, t, f"第{i}件.txt") for i,t in enumerate(docs, start=1)]
        def read(n):
            return _ok(client, auth, "/guide-intake/inspect", dict(bindings=pins[:n], model_code="QP-6", consent=True))

        first = read(3)
        one, = first["comparisons"]
        assert not one["conflict"] and one["total"] == 4 and not first["conflicts"]
        assert sorted(t["title"] for t in first["targets"]) == ["容量", "铭牌"]
        second = read(4)
        diff, = second["comparisons"]
        assert diff["total"] == 5 and diff["conflict"]
        assert [t["title"] for t in second["targets"]] == ["铭牌"]
        assert "500 mL" in [o["value"] for o in diff["origins"]]
        assert "550 mL" not in str(diff) and first["digest"] != second["digest"]
        payload = dict(bindings=pins, consent=True, model_code="QP-6", name="合成机", brand="合成", request_key=key(),
                       targets=first["targets"], digest=first["digest"])
        _ok(client, auth, "/guide-intake/adopt", payload, 409)
        _ok(client, auth, "/guide-intake/adopt", dict(payload, digest=second["digest"]), 422)
        saved = _ok(client, auth, "/guide-intake/adopt", dict(payload, digest=second["digest"], targets=second["targets"]))
        assert [t["title"] for t in saved["targets"]] == ["铭牌"]
        from app.services import guide_parse as parser
        a = dict(status="read", name="一.txt", binding_id="1", allowed_categories={"install"},
                 lines=[dict(line=1, text="型号：QP-6"), dict(line=2, text="说明书｜容量｜250 mL"),
                        dict(line=3, text="Manual|Capacity|500 mL")])
        b = dict(a, name="二.txt", binding_id="2", allowed_categories={"manual"}, lines=a["lines"][:2])
        same = parser.parse_files([a,b], model_code="QP-6", consent=True)
        assert not same["comparisons"] and same["targets"][0]["binding_id"] == "2"


def test_catalog_only_lists_builtin_demo_tenants_in_local_demo_mode(clean_r2_env, monkeypatch):
    from app.core.config import settings
    from app.services import seed_svc
    from app.core.database import AsyncSessionLocal
    from sqlalchemy import select
    from app.models.db_models import ProductModel
    from copy import deepcopy
    import asyncio

    async def ordinary_shop():
        async with AsyncSessionLocal() as db:
            src = await db.scalar(select(ProductModel).where(ProductModel.id == "ro600"))
            payload = {"merchant": {"id": "qa_store", "name": "非样板企业"}, "users": [], "models": []}
            await seed_svc.upsert_merchant_seed(db, payload)
            db.add(ProductModel(id="qa-catalog", merchant_id="qa_store", code="QA-CATALOG", config_json=deepcopy(src.config_json)))
            await db.commit()

    with TestClient(app) as client:
        asyncio.run(ordinary_shop())
        assert client.get("/api/h5/models/qa-catalog").status_code == 200
        url = "/api/h5/models"
        initial = client.get(url)
        assert initial.status_code == 200 and initial.headers["cache-control"] == "no-store"
        assert {p["id"] for p in initial.json()["items"]} == {"ro600", "h1heat"}
        for key, value in (("load_demo_data", False), ("ops_environment", "field"),
                           ("public_base_url", "https://example.test"), ("admin_base_url", "http://[invalid")):
            with monkeypatch.context() as env:
                env.setattr(settings, key, value)
                assert client.get(url, params={"demo": 1}).json() == {"items": []}
                assert client.get("/api/h5/models/qa-catalog").status_code == 200


def test_legacy_compound_save_and_confirmation_are_bound_to_current_draft(clean_r2_env, monkeypatch):
    from app.services import merchant_svc
    from fastapi import HTTPException

    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        created = _ok(client, owner, "/products", dict(model_code="LC-09", short_code="lc09",
              name_i18n={"zh": "合成器材"}, brand_name_i18n={"zh": "合成"}))
        gid, pid = created["guide_id"], created["product_id"]
        url = f"/guides/{gid}/authorize"
        name = "核对值班员"

        def current():
            return authorization(client, owner, gid, name)

        def save(before, title="蓝卡", loss=909):
            return client.put(V+"/guides/"+gid, headers=owner, json={
                "product_id": pid, "batch_code": "QA-1", "batch_label_i18n": {"zh": "核对版"},
                "commercials": {"unit_return_loss": loss, "spares": []},
                "expected_review": before["expected_review"],
                "content": {"supported_langs": ["zh"], "unboxing_items": [
                    {"id": "item", "name": {"zh": title}, "thumb_url": ""}]}})

        first = current()
        assert save(first, loss=-1).status_code == 422
        assert current() == first
        updated = save(first)
        assert updated.status_code == 200
        basis = current()
        assert updated.json()["review_digest"] == basis["expected_review"] != first["expected_review"]
        assert save(first, "黄卡", 99).status_code == 409
        assert current() == basis
        _ok(client, owner, url, dict(confirmed_by=name), 422)
        for flag in (False, 1, "true", 0):
            _ok(client, owner, url, dict(basis, agreed=flag), 422)
        _ok(client, owner, url, first, 409)
        assert client.get("/api/h5/models/"+pid).status_code == 403

        async def simulated_failure(*args, **kwargs):
            raise HTTPException(409, "模拟入口提交前中止")

        with monkeypatch.context() as m:
            m.setattr(merchant_svc, "ensure_product_entries", simulated_failure)
            _ok(client, owner, url, basis, 409)
        assert current() == basis and client.get("/api/h5/models/"+pid).status_code == 403
        ok = _ok(client, owner, url, basis)
        replay = _ok(client, owner, url, basis)
        assert replay["idempotent_replay"] and ok["content_confirmed_at"] == replay["content_confirmed_at"]
        public = client.get("/api/h5/models/"+pid).json()["config"]
        assert "蓝卡" in str(public) and name not in str(public)
        assert all(s not in str(public) for s in ["confirmed_review", "has_unpublished_draft", "draft_content"])
        assert save(current(), "黄卡").status_code == 200
        _ok(client, owner, url, basis, 409)
        assert "黄卡" not in client.get("/api/h5/models/"+pid).text
        now = current()
        changed = client.put(V+"/products/"+pid, headers=owner, json=dict(unit_return_loss=789, spares=[]))
        assert changed.status_code == 200
        _ok(client, owner, url, now, 409)
        _ok(client, owner, url, current())
        assert "黄卡" in client.get("/api/h5/models/"+pid).text


def test_legacy_result_belongs_to_confirmed_batch_spec_scene_and_one_device(clean_r2_env):
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        created = _ok(client, owner, "/products", dict(model_code="LC-10", short_code="lc10",
              name_i18n={"zh": "合成器材"}, brand_name_i18n={"zh": "合成"}))
        gid, pid = created["guide_id"], created["product_id"]
        product = next(p for p in client.get(V+"/workspace", headers=owner).json()["products"] if p["id"] == pid)
        assert product["safety_notice_preset"] == "general"

        def save(title):
            draft = authorization(client, owner, gid, "本店核准人")
            r = client.put(V+"/guides/"+gid, headers=owner, json={
                "product_id": pid, "batch_code": "A-1", "batch_label_i18n": {"zh": "第一批"},
                "expected_review": draft["expected_review"],
                "content": {"spec_options": [{"key": k, "label": {"zh": k}} for k in ("左", "右")],
                    "steps": [{"step_id": "one", "scene": "unboxing_install", "apply_specs": ["右"],
                               "title": {"zh": title}, "instruction": {"zh": "请核对标志"}, "poster_url": ""}]}})
            assert r.status_code == 200
            return authorization(client, owner, gid, "本店核准人")

        def ref():
            return client.get("/api/h5/models/"+pid).json()["config"]["batches"][0]["result_ref"]

        _ok(client, owner, f"/guides/{gid}/authorize", save("蓝卡"))
        first = ref()
        body = dict(model_id=pid, device_fp_hash="qa1", event_type="INSTALL_DONE",
                    client_event_id=key(), result_basis="user_explicit_confirmed", task_ref=first, spec="右")

        def send(code, **changes):
            response = client.post("/api/h5/events", json=dict(body, **changes))
            assert response.status_code == code, response.text
            return response.json()

        send(409, task_ref=None)
        send(409, spec="未知")
        send(422, spec="左")
        send(422, event_type="FAULT_SOLVED", fault_id="不存在")
        send(422, result_basis=None)
        send(422, client_event_id=None)
        one = send(201)
        assert not one["deduplicated"] and one["task_ref"] == first and one["audience_key"] == "右"
        assert send(201)["id"] == one["id"]
        assert "qa1" not in str(send(409, device_fp_hash="qa2"))
        send(409, event_type="REORDER_CLICK", task_ref=None)
        next_draft = save("绿卡")
        assert ref() == first and send(201)["deduplicated"]
        _ok(client, owner, f"/guides/{gid}/authorize", next_draft)
        assert ref() != first
        send(409)
        send(409, task_ref=ref())
        assert send(201, task_ref=ref(), client_event_id=key())["id"] != one["id"]


def test_legacy_media_follows_current_published_columns_and_owner_only_preview(clean_r2_env):
    from tests.test_p0_r2_remediation import _make_png
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        other = _login(client, "nordheat_boss")
        cs = _login(client, "purespring_cs")

        def upload(actor, color):
            result = client.post(V + "/media/upload", headers=actor,
                                 files={"file": ("panel.png", _make_png(color), "image/png")})
            assert result.status_code == 200
            return result.json()["url"]

        one, two, foreign = upload(owner, "blue"), upload(owner, "gray"), upload(other, "white")
        assert client.get(one).status_code == client.head(one).status_code == 404
        assert client.get(one, headers=other).status_code == client.get(one, headers=cs).status_code == 404
        preview = client.get(one, headers=owner)
        assert preview.status_code == 200 and "no-store" in preview.headers["cache-control"]
        assert client.get(one, headers={**owner, "Range": "bytes=0-15"}).content == preview.content[:16]
        created = _ok(client, owner, "/products", dict(model_code="LC-18", short_code="lc18",
                      name_i18n={"zh": "合成标识"}, brand_name_i18n={"zh": "模拟"}))
        gid, pid = created["guide_id"], created["product_id"]

        def body(tag, url):
            return dict(product_id=pid, batch_code=tag, batch_label_i18n={"zh": tag},
                        content={"supported_langs": ["zh"], "unboxing_items": [
                            {"id": "card", "name": {"zh": "合成卡片"}, "thumb_url": url}]})

        def sign(which=gid, expected=200):
            return _ok(client, owner, f"/guides/{which}/authorize",
                       authorization(client, owner, which, "演练核对人"), expected)

        def save(url):
            result = client.put(f"{V}/guides/{gid}", headers=owner, json=body("LC-18-A", url))
            assert result.status_code == 200

        save(foreign)
        sign(expected=422)
        assert client.get(foreign).status_code == 404
        save(one)
        assert client.get(one).status_code == 404
        sign()
        assert client.get(one).content == preview.content
        save(two)
        assert client.get(two).status_code == 404 and client.get(one).status_code == 200
        sign()
        assert client.get(one).status_code == 404 and client.get(two).status_code == 200
        second = _ok(client, owner, "/guides", body("LC-18-B", ""))
        sign(second["guide_id"])
        url = f"{V}/guides/{gid}/status"
        assert client.patch(url, headers=owner, json={"is_active": False}).status_code == 200
        assert client.get(two).status_code == 404 and client.get(two, headers=owner).status_code == 200
        assert client.patch(url, headers=owner, json={"is_active": True}).status_code == 200
        assert client.get(two).status_code == 200


def test_coach_word_uses_grounded_positions_matching_product_and_atomic_retry(clean_r2_env, monkeypatch):
    from fastapi import HTTPException
    from app.services import knowledge_studio_svc as studio

    body = "<w:p><w:r><w:t>合成手册</w:t></w:r></w:p><w:p><w:r><w:t>型号：RO-600G</w:t></w:r></w:p>"
    with TestClient(app) as client:
        auth = _login(client, "purespring_boss")
        second = _ok(client, auth, "/products", dict(model_code="RO-601G", short_code="ro601test",
                    name_i18n={"zh": "核对"}, brand_name_i18n={"zh": "合成"}))["product_id"]
        raw = _source(client, auth, _word_bytes(body), "正文.docx")
        binary = _source(client, auth, _word_bytes(body, True), "带图.docx")
        start = dict(binding_id=raw["binding_id"], run_id=key(), mode="offline_rule", process_first_chunk=True)
        run = _ok(client, auth, "/extractions", start)
        assert run["coverage"]["unit"] == "char" and run["coverage"]["unread_units"] == 0
        assert run["usage"]["requests"] == 1 and run["usage"]["cost_status"] == "not_billed"
        assert run["provider"] == "local_rule" and run["already_sent_ranges"] == []
        identity, = run["candidates"]
        assert identity["locator"]["paragraph"].startswith("正文第 2 段")
        assert run["coach"]["model_code"] == "RO-600G"
        assert "图片" in _ok(client, auth, "/extractions", dict(start, binding_id=binary["binding_id"],
                              run_id=key()), 422)["detail"]
        url = f"/extractions/{run['run_id']}/adopt"
        request = dict(product_id="ro600", request_key=key(), candidate_ids=[identity["candidate_id"]])
        _ok(client, auth, url, dict(request, product_id=second), 422)

        def current():
            return client.get(V+"/sources", headers=auth, params={"product_id": "ro600"}).json()["items"]
        before = current()
        async def interrupted(*args, **kwargs):
            raise HTTPException(409, "模拟草稿冲突")
        with monkeypatch.context() as mp:
            mp.setattr(studio, "apply_product_changes", interrupted)
            assert "模拟" in _ok(client, auth, url, request, 409)["detail"]
        assert current() == before
        assert _ok(client, auth, url, request)["adopted_count"] == 1
        assert _ok(client, auth, url, request)["change_result"]["idempotent_replay"]
        assert len(current()) == len(before) + 1


def test_coach_six_models_and_source_revision_read_fence(clean_r2_env):
    with TestClient(app) as client:
        auth = _login(client, "purespring_boss")
        text = "\n".join(f"型号：QC-10{i}" for i in range(6))
        raw = client.post(V+"/sources", data={"receipt_key": key()}, headers=auth,
                          files={"file": ("型号.txt", text.encode())}).json()["receipt"]
        pin, = raw["bindings"]
        create = dict(binding_id=pin["binding_id"], run_id=key(), mode="offline_rule", process_first_chunk=True)
        run = _ok(client, auth, "/extractions", create)
        q = run["next_question"]
        assert len([o for o in q["options"] if o["key"].startswith("pick:")]) == 6
        url = f"/extractions/{run['run_id']}"
        answer = _ok(client, auth, url+"/answers", dict(question_key=q["question_key"], option_key="pick:QC-105"))
        assert {c["proposed_value"]["model_code"] for c in answer["candidates"]} == {"QC-105"}
        path = f"/sources/{raw['source_id']}/bindings"
        restrict = dict(version_no=1, request_key=key(), binding_id=pin["binding_id"],
                        expected_grant_rev=1, decision="restrict", rights=["internal_read"],
                        permitted_ranges=[dict(start=0, end=5, unit="page")])
        _ok(client, auth, path, restrict)
        for check in (client.get(V+url, headers=auth).json(), _ok(client, auth, "/extractions", create),
                      _ok(client, auth, url+"/continue", {})):
            assert check["revoked_restricted"] and not check["candidates"] and not check["coach"]
            assert not check["next_question"] and not check["conflicts"] and not check["rejections"]
        assert client.get(V+"/extractions", headers=auth).json()["items"][0]["revoked_restricted"]
        _ok(client, auth, url+"/adopt", dict(product_id="ro600", request_key=key(),
            candidate_ids=[answer["candidates"][0]["candidate_id"]]), 409)
        _ok(client, auth, "/extractions", dict(create, run_id=key()), 403)
        for rights,extra,status in ((["ai_extract"], {}, 403), (["internal_read"], {"valid_from":"2090-01-01T00:00:00Z"},409)):
            binding = _ok(client,auth,path,dict(version_no=1,request_key=key(),decision="grant",rights=rights,
                         ai_allowed="ai_extract" in rights, **extra))["binding"]
            _ok(client,auth,"/extractions",dict(create, binding_id=binding["binding_id"],run_id=key()),status)


def test_direct_proof_image_requires_uploader_ticket_or_own_shop_and_no_cache(clean_r2_env, monkeypatch):
    from app.services import claim_photo
    from tests.test_e6_service_claims_and_accounting import _upload_clear_photo
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        cs = _login(client, "purespring_cs")
        other = _login(client, "nordheat_boss")
        photo = _upload_clear_photo(client)
        assert client.get(photo).status_code == 200
        assert client.get(photo, headers=owner).status_code == 404
        assert client.get(photo, headers=cs).status_code == 404
        assert client.get(photo, headers=other).status_code == 404
        body = dict(model_id="ro600", part_name="卡扣", part_sku="SP-CLIP-06", photo_url=photo,
                    request_key="proof_in_current_browser", consent=True)
        issue = client.post("/api/h5/claims", json=body)
        assert issue.status_code == 201, issue.text
        for actor in (owner, cs):
            viewed = client.get(photo, headers=actor)
            assert viewed.status_code == 200 and viewed.headers["content-type"] == "image/jpeg"
            assert "no-store" in viewed.headers["cache-control"]
        assert client.get(photo, headers=other).status_code == 404
        with monkeypatch.context() as mp:
            mp.setattr(claim_photo, "TTL", -1)
            assert client.get(photo).status_code == 404
        client.cookies.clear()
        for verb in (client.get, client.head):
            denied = verb(photo)
            assert denied.status_code == 404 and "no-store" in denied.headers["cache-control"]
        assert client.post("/api/h5/claims", json=body).status_code == 400
        assert client.post("/api/h5/step-inspect", json=dict(model_id="ro600",step_id="verify",photo_url=photo)).status_code == 400
        track = "/api/h5/claims/" + issue.json()["code"]
        progress = client.get(track)
        assert set(progress.json()) == {"code", "status"} and "set-cookie" not in progress.headers
        assert client.get(photo).status_code == 404
        restored = client.get(track, headers={"X-AK-Claim":issue.json()["id"]})
        assert restored.json()["photo_url"] == photo and "httponly" in restored.headers["set-cookie"].lower()
        assert client.get(photo).status_code == 200
        assert client.post("/api/h5/claims", json=body).status_code == 400
        assert client.post("/api/h5/step-inspect", json=dict(model_id="ro600",step_id="verify",photo_url=photo)).status_code == 400
