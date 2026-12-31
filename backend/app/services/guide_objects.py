"""仅负责向导原文核对和 T10–T14 对象编排。不得直接执行发布。"""
from __future__ import annotations

import re
from app.services import guide_parse as parse, knowledge_studio_svc as studio
from app.services.guide_sources import require, check_rights, scope

KINDS = {"install": {"checklist", "professional", "action"},
         "use": {"checklist", "professional", "action", "reference"},
         "manual": {"diagram", "reference", "professional"},
         "fault": {"diagnose", "professional"}}
SCENES = {"install": "unboxing_install", "use": "daily_operation", "fault": "fault_diagnosis"}
EXIT = "不能确认时请保留现状，联系原店铺核实。"
EXIT_EN = "If you cannot confirm, keep the product as is and contact the original store to verify."
ALLOWED_EXITS = {EXIT, EXIT_EN}


def context_of(src, code, number):
    """一条主证据定位正文，T13 的范围说明另固定同一原件中的型号和可选标题行。"""
    require(number not in parse.packaging_limits(src.file), parse._SEPARATE_BOX)
    identity = parse.identity_before(src.file, number)
    require(identity and identity[0] == code, "证据行未指明本款完整型号，不能跨款采用")
    pieces = [("型号", identity[1])]
    heading = parse.numbered_sections(src.file).get(number)
    if heading:
        pieces.append(("标题", heading[0]))
    context = []
    for label, line in pieces:
        text, locator = src.line(line)
        context.append({"label": label, "line": line, "text": text, "locator": locator})
    return context


def context_note(context):
    return "、".join(f'{r["label"]}第{r["line"]}行' for r in context) + " · " + studio._digest(context)


def validate_value(row, src, code, proposal, *, manual):
    number = row["line"]
    text, _ = src.line(number)
    require(src.file["status"] == "read" and parse.approved_line(text), "请选择安全、可核对的原文行")
    context_of(src, code, number)
    require(parse.cover_code(text) is None and not parse._NUMBERED.fullmatch(text), "封面或小节标题不能单独作为可操作正文")
    require(row["kind"] in KINDS[row["category"]], "栏目与指导类型不匹配")
    parts = parse.section_row(src.file, number, text)
    blocked = parse.codes_to_check(text + " " + " ".join(parts), code)
    require(not blocked, f"第 {number} 行含待核实的代号 {'、'.join(blocked[:4])}，请另走适配核对")
    if (manual and not proposal and number in parse.numbered_sections(src.file) and row["title"] in text
            and row["kind"] == "reference"):
        parts = [text]
    if len(parts) > 1:
        require(parse.approved_line("｜".join(parts)), "栏目与正文不完整，请重新核对原文")
        # 手工与自动整理均不得改写结论、数字、单位、适用范围、前提或否定。
        require(proposal is not None or manual, "该行不在本次可采用的候选范围")
        original = parse._target(code, row["binding_id"], number, parts)
        require((row["category"], row["kind"], row["scope"]) ==
                (original["category"], original["kind"], original["scope"]),
                "不能改变原文的指导类型")
        require(row["summary"] == original["summary"], "摘要与原文不一致，请补充新依据")
        require(len(row["steps"]) == len(original["steps"]), "步骤与原件的数量不符，请重新整理")
        for step, source in zip(row["steps"], original["steps"]):
            require(all(step[k] == source[k] for k in ("instruction", "expected_result")),
                    "动作或核对结果有变动，请先更正原文")
            if original["kind"] == "checklist":
                require(step["title"] == source["title"], "清单名称与原文不符")
        title = original["title"]
    else:
        require(manual and row["kind"] in {"reference", "action"}, "未标注的行须手工选定")
        require(len(row["steps"]) == 1 and row["steps"][0]["instruction"] == text
                and row["summary"] == text and not row["steps"][0]["expected_result"],
                "手工整理先保留完整原文，不能补写结果")
        require(row["title"] in text, "手工标题应可在原文定位")
        title = row["title"]
    require(row["title"] and row["title"] in title_choices(src, number, title), "标题请选用原文名称或已核对的页码")
    validate_details(row, text, title)


def title_choices(src, number, title):
    page = src.line(number)[1].get("page")
    if not page:
        for item in src.file["lines"]:
            if item["line"] >= number:
                break
            if parse._PAGE.fullmatch(item["text"]):
                page = int(re.search(r"\d+", item["text"])[0])
    valid_titles = [title]
    if page:
        valid_titles.append(f"{title}（第 {page} 页）")
    return valid_titles


def validate_details(row, text, title):
    require(("wrong_id" in row) == ("wrong_step" in row), "请同时选择错误示例和所对应的步骤")
    if row.get("wrong_id"):
        require(row["kind"] == "action" and row.get("photo_id")
                and row["wrong_id"] != row["photo_id"] and row["wrong_step"] < len(row["steps"]),
                "仅操作步骤可对照，两张示例图必须来自不同的展示原件")
    require(not row["prerequisite"] or row["prerequisite"] in text, "前提缺少依据")
    require(not row["failure"] or row["failure"] == EXIT, "未核实的服务措施不能作为交接承诺")
    for value in row["aliases"]:
        require(value and value in text and parse._safe_text(value), "请使用原文中的别名")
    for step in row["steps"]:
        require(step["title"] and (row["kind"] == "checklist" or step["title"] in (row["title"], title)), "步骤标题无依据")
        require(not step.get("location") or step["location"] in text, "位置描述无依据")
        require(not step.get("help_text") or step["help_text"] == step["instruction"], "解释须引用完整动作")
        require(not step.get("help_question") or parse._safe_text(step["help_question"]), "请核对辅助问题")
        require(("x" in step) == ("y" in step) and ("x" not in step or row.get("photo_id")),
                "热点需要已授权图片和成对坐标")


def confirmations(file, code, row, duties):
    """确认函行约定：型号|目标|职责+职责|姓名|确认|原文行号。绑定同一文件修订。"""
    result = []
    names = {"技术": "tech", "运营": "ops", "售后": "after_sales", "负责人": "owner_auth"}
    for entry in file["lines"]:
        text = entry["text"]
        cells = [s.strip() for s in re.split(r"[|\t]", text)]
        if len(cells) != 6 or cells[:2] != [code, row["title"]] or not parse._safe_text(text):
            continue
        if cells[4:] != ["确认", str(row["line"])] or not 1 <= len(cells[3]) <= 60:
            continue
        if sorted(names.get(tag, "") for tag in cells[2].split("+")) != duties:
            continue
        result.append({"binding_id": row["binding_id"], "line": entry["line"], "text": text})
    return result


def object_id(pid, role, *parts):
    return "gi_" + studio._digest([pid, role, *parts])[:32]


def allows_link(source, destination):
    """只提供同款导航。后续动作始终独立核准、独立走查，并再次核实前提。"""
    if source.get("scope") != "product" or destination.get("scope") != "product":
        return False
    before = (source["category"], source["kind"])
    after = (destination["category"], destination["kind"])
    if before == ("install", "checklist"):
        return after == ("install", "professional")
    return before in {("install", "professional"), ("manual", "diagram"),
                      ("manual", "reference"), ("fault", "diagnose")} and after == ("use", "action")


def group(rows, root):
    """只读当前根的精确强依赖，不把已替换的旧子件纳入核准。"""
    by_id = {it["item_id"]: it for it in rows}
    selected = {root["item_id"]: root}
    pending = [root]
    while pending:
        current = pending.pop()
        for ref in current["refs"]:
            child = by_id.get(ref["target_id"])
            require(child and child["head_rev"] == ref["target_rev"]
                    and child["owner_item_id"] == root["item_id"]
                    and child["revision"]["field_state"].get("gi1")
                    and ref["role"] == "dependency", "依赖已变化，请重新核对整项", 409)
            if child["item_id"] not in selected:
                selected[child["item_id"]] = child
                pending.append(child)
    return list(selected.values())


async def make_operations(sources, pm, channel, row, materials, old, digest, *, root_id, device=None, manual=False):
    pid, category = pm.id, row["category"]
    src = materials[row["binding_id"]]
    check_rights(src.grant, src.version, pid=pid, channel=channel, category=category)
    excerpt, locator = src.line(row["line"])
    ops, links = [], []
    child = await sources.attach(src, pid, category, channel)
    links.append({"parent": src.pin, "child": child, "display": False})
    context = context_of(src, pm.code, row["line"])
    evidence = {"source_role": "manufacturer_doc", "binding_id": child["binding_id"],
                "scope_note": context_note(context),
                "grant_rev": child["grant_rev"], "locator": locator, "excerpt": excerpt}

    def put(iid, kind, payload, ev, refs=(), copy=False):
        previous = old.get(iid)
        require(not previous or previous["item_kind"] == kind, "请新建独立目标，不能改写原有对象类型", 409)
        meta = {"request": digest, "scope": scope(channel), "root": root_id,
                "source": "manual" if manual else "local_rule", "schema": 1}
        op = {"item_id": iid, "item_kind": kind, "expected_rev": previous["head_rev"] if previous else 0,
              "payload": {"guide_kind": "root" if iid == root_id else kind, **payload},
              "field_state": {"gi1": meta}, "source_locale": "zh",
              "origin": "manual" if manual else "ai_adopted", "refs": list(refs),
              "owner_item_id": None if iid == root_id else root_id,
              "origin_binding_id": ev["binding_id"], "origin_grant_rev": ev["grant_rev"], "evidence": [ev]}
        if copy:
            op.update(copy_binding_id=ev["binding_id"], copy_grant_rev=ev["grant_rev"])
        ops.append(op)
        return op

    def edge(slot, op, pos=0):
        return {"slot": slot, "position": pos, "target_id": op["item_id"],
                "target_rev": op["expected_rev"] + 1, "role": "dependency"}

    edges = []
    visible = row.get("visibility", [])
    require(visible in ([], ["public"], ["public", "assistant"]), "请分别确认公开用途和对客引用范围")
    if visible:
        purpose = put(object_id(pid, "visibility", root_id), "presentation",
                      {"visibility": visible}, evidence)
        edges.append(edge("visibility", purpose))
    pictures = {}
    for slot, bid in (("photo", row.get("photo_id")), ("device", device), ("wrong", row.get("wrong_id"))):
        if not bid:
            continue
        require(bid in materials, "请选择本轮已核对的独立图片")
        image = materials[bid]
        pin = await sources.attach(image, pid, category, channel, display=True, allow_manual_fallback=(slot == "device"))
        links.append({"parent": image.pin, "child": pin, "display": True})
        ev = {"source_role": "physical_photo", "binding_id": pin["binding_id"], "grant_rev": pin["grant_rev"],
              "locator": {"type": "image", "x": 0, "y": 0, "w": 1, "h": 1}}
        label = {"photo": row["title"], "device": "产品图", "wrong": "错误示例"}[slot]
        image_op = put(object_id(pid, slot, root_id), "media", {"media_type": "image",
                       "title": label}, ev, copy=True)
        pictures[slot] = image_op
        edges.append(edge(slot, image_op))
    if row["prerequisite"]:
        warning = put(object_id(pid, "warning", root_id), "safety", {"text": row["prerequisite"]}, evidence)
        edges.append(edge("safety", warning))
    for i, step in enumerate(row["steps"]):
        media = [edge("media", pictures["photo"])] if "photo" in pictures else []
        out = put(object_id(pid, "step", root_id, i), "step",
                  {**step, "media_ids": [m["target_id"] for m in media]}, evidence, media)
        edges.append(edge("steps", out, i))
    if category != "manual":
        exit_op = put(object_id(pid, "handoff", root_id), "service", {"summary": EXIT}, evidence)
        edges.append(edge("failure_exit", exit_op))
    payload = {k: row[k] for k in ("title", "summary", "aliases", "scope", "category", "kind", "prerequisite")}
    if category in SCENES:
        payload["scene"] = SCENES[category]
    payload.update(recordable=False, audience_key=scope(channel))
    root = put(root_id, "manual" if category == "manual" else "task", payload, evidence, edges)
    duties = sorted({d for op in ops for d in studio.DEFAULT_REQUIRED_DUTIES[op["item_kind"]]})
    receipts = confirmations(src.file, pm.code, row, duties)
    cells = parse.section_row(src.file, row["line"], src.line(row["line"])[0])
    titles = title_choices(src, row["line"], cells[1].strip()) if len(cells) > 1 else [row["title"]]
    if manual and row["title"] not in titles:
        titles = [row["title"]]
    root["field_state"]["gi1"].update(target=row, links=links, source=src.version.original_name, titles=titles, context=context,
                                     device=device, receipts=receipts)
    # 展示规则来自当前核对的原件行，不接收编辑器回传的规则。
    if guidance := parse.guidance_from_line(excerpt):
        root["field_state"]["gi1"]["guidance"] = guidance
    for receipt in receipts:
        text, where = src.line(receipt["line"])
        root["evidence"].append({**evidence, "source_role": "manufacturer_reply",
                                 "locator": where, "excerpt": text})
    return ops
