"""旧编辑器仅接收能核对的厂家文字。生成演示样板的逻辑与商户入口分开。"""
from __future__ import annotations

import re

from app.schemas.guide import AiManualParseResponse, GuideContentSchema
from app.services import guide_parse

_NUMBER = re.compile(r"^(\d{1,2})[.．、)）]\s*(\S.*)$")
_CONTACT = re.compile(r"^(?:官方|厂家|售后|服务|客服|技术)?(?:热线|专线|联系方式|邮箱|电话|支持)[:： ]")
_DAILY = re.compile(r"保养|日常|使用|复位|清零|更换|换芯")
_INSTALL = re.compile(r"安装|装配|开箱|连接|接入|插入|卡入|插到底|拧紧|通水|固定|组装|装入")


def _numbered(lines, code):
    """旧版粘贴的连续编号清单不能跳过条件、重排动作或把促销电话截进步骤。"""
    steps = []
    for row in lines:
        text = row["text"]
        if _CONTACT.match(text):
            continue
        if (header := guide_parse._INFO.match(text)) and header[2].strip() == code:
            continue
        match = _NUMBER.fullmatch(text)
        if not match or int(match[1]) != len(steps) + 1:
            return []
        body = match[2]
        if (not guide_parse.approved_line(body) or guide_parse.codes_to_check(body, code)
                or len(body) > 500 or guide_parse._PROFESSIONAL.search(body)
                or not (_DAILY.search(body) or _INSTALL.search(body))):
            return []
        steps.append((row["line"], "daily_operation" if _DAILY.search(body) else "unboxing_install", body, body))
    return steps


def draft_from_manual(*, manual, code, contact, coverage, warnings):
    lines = [{"line": i, "text": text.strip()} for i, text in enumerate(manual.splitlines(), start=1) if text.strip()]
    source = {"status": "read", "binding_id": "paste", "name": "粘贴原文", "lines": lines}
    rows = []
    if guide_parse.packaging_limits(source):
        warnings.append(guide_parse._SEPARATE_BOX)
    elif any(not guide_parse._safe_text(r["text"]) for r in lines if not _CONTACT.match(r["text"])):
        warnings.append("存在受限或不完整文字，请先逐段核对。")
    else:
        parsed = guide_parse.parse_files([source], model_code=code, consent=True)
        if len(parsed["models"]) > 1 or (parsed["models"] and not parsed["selected"]):
            warnings.append("原件有多款或与本款不符，请从产品指南按完整型号分别整理。")
        elif parsed["conflicts"] or parsed["pending_codes"]:
            warnings.append("存在冲突或未核实的代号，请在产品指南中核实。")
        else:
            for target in parsed["targets"]:
                if (target["category"] not in {"install", "use"} or target["kind"] != "action"
                        or target["scope"] != "product" or len(target["steps"]) != 1):
                    continue
                line = target["line"]
                # 旧版步骤没有独立的结果栏，保留同一行的结果文本。
                value = target["steps"][0]
                body = value["instruction"] + ("　核对结果：" + value["expected_result"] if value["expected_result"] else "")
                scene = "unboxing_install" if target["category"] == "install" else "daily_operation"
                rows.append((line, scene, target["title"], body))
            if not rows:
                rows = _numbered(lines, code)
    if len(rows) > 40:
        rows = []
        warnings.append("步骤超过 40 项，请按章节核对，不会截取部分步骤。")
    steps = [dict(step_id=f"original_{line}", scene=scene, title={"zh": title}, instruction={"zh": body},
                  poster_url="") for line, scene, title, body in rows]
    if coverage["images_received"]:
        warnings.append(f'收到 {coverage["images_received"]} 张图片，未识别图中事实。')
    if coverage["total_reviews"]:
        warnings.append("反馈不作为操作、故障、价格或售后政策的依据。")
    if not steps:
        warnings.append("没有完整可采用的步骤，请在产品指南按原件定位，或补充包含型号、动作和结果的文字。")
    count = sum(step["scene"] == "unboxing_install" for step in steps)
    return AiManualParseResponse(
        source="structured_fallback",
        summary=f"按原文整理 {len(steps)} 个待核对步骤。" + "".join(warnings),
        content=GuideContentSchema(supported_langs=["zh"], steps=steps), spares=[],
        stats=dict(install_steps=count, daily_operation_steps=len(steps)-count, images_processed=0, fault_cards=0, spares=0),
        emergency_contact=contact, service_commitments=[], safety_notice_preset="general", safety_notice_custom={},
        warnings=warnings, coverage={**coverage, "read_reviews": 0, "images_read": 0},
    )
