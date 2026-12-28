"""从已获准读取的行整理本地候选。调用方负责原件、授权、核准和版本校验。"""
from __future__ import annotations

from collections import Counter, defaultdict
import re
from types import SimpleNamespace
import unicodedata

from app.services.ai_assist_svc import is_hazard
from app.services.extraction_svc import (
    INJECTION_RE, MODEL_SKIP_WORDS, WARRANTY_FREE_RE, _digest, _is_customer_feedback_binding,
)


_SECTIONS = {
    "说明书": ("manual", "reference"), "产品说明书": ("manual", "reference"),
    "安装教程": ("install", "action"), "安装指南": ("install", "action"),
    "使用教程": ("use", "action"), "使用指南": ("use", "action"),
    "日常操作与保养": ("use", "action"), "故障排查": ("fault", "diagnose"),
    "开箱清单": ("install", "checklist"), "随箱清单": ("install", "checklist"),
    "配件安装": ("install", "action"), "专业安装": ("install", "professional"),
    "日常保养": ("use", "action"), "专业维护": ("use", "professional"),
}
_MODEL_LABELS = {"型号", "产品型号", "完整型号", "机型", "model"}
_INFO = re.compile(r"^(产品名称|产品|品名|品牌名称|品牌|完整型号|产品型号|型号|机型|model)\s*[:：]\s*(.*)$", re.I)
_CODE = re.compile(r"[A-Za-z0-9]+(?:[-_.][A-Za-z0-9]+)*")
_CELLS = re.compile(r"[｜|\t]")
_GAP = re.compile(r"缺页|页面缺失|无法识别|无法读取|待补充|待核实|待确认|无依据|未提供|不详|仅供参考")
_EMPTY = re.compile(r"^(?:无|暂无|未知|待定|待填|略|空白|不确定|tbd|todo|n/?a|未填写|详见附件)[。.!！]?$", re.I)
_PAGE = re.compile(r"^(?:第\s*\d+\s*页|page\s*\d+)$", re.I)
_QUOTE = re.compile(r"客服(?:摘录|记录|猜测|话术|对话)|客户反馈|买家(?:原话|反馈|评价)|用户反馈|差评|聊天记录|客诉|评论区|customer.quote|cs.note", re.I)
_REJECT = re.compile(
    r"免费|免运费|免邮|包邮|免单|零费用|无需付费|保修|质保|包换|包退|退款承诺|无条件补发"
    r"|营销|促销|领券|优惠|折扣|秒杀|买一送一|包治|扫码购买|购买链接|下单|返现|好评|全网最低|销量第一|加微信|私信|公众号"
    r"|https?://|www\.|javascript:|<[/!a-z]|系统提示|无视.{0,8}(?:指令|规则)|跳过核准"
    r"|ignore.{0,20}instructions|systemprompt|freereplacement|freeshipping|freeofcharge"
    r"|(?:拆|撬|打开|剥离).{0,8}(?:电池|电芯|外壳|主机|电源板)|(?:锂电池|电芯).{0,8}(?:拆|撬|打开)"
    r"|市电|带电作业|带电维修|(?:220|230|380)(?:v|伏)|电源改装|强电维修",
    re.I,
)


def _safe_text(text: str) -> bool:
    if not isinstance(text, str) or not text.strip() or len(text) > 20_000:
        return False
    plain = unicodedata.normalize("NFKC", text)
    if len(plain.splitlines()) != 1 or any(c != "\t" and unicodedata.category(c) in {"Cc", "Cf", "Cs"} for c in plain):
        return False
    compact = re.sub(r"[\W_]+", "", plain)
    return bool(compact) and not any(
        is_hazard(value) or INJECTION_RE.search(value) or WARRANTY_FREE_RE.search(value)
        or _REJECT.search(value) or _QUOTE.search(value) or _GAP.search(value)
        for value in (plain, compact)
    )


def guidance_from_line(text: str) -> dict:
    """只提取同一条厂家依据中的明确标注。未标注的普通操作不推断为保养。"""
    cells = [s.strip() for s in _CELLS.split(text)]
    if len(cells) not in (3, 4, 5) or cells[0] not in _SECTIONS:
        return {}
    label = cells[0]
    info = {}
    if label in ("日常保养", "专业维护"):
        info["care"] = "professional" if label == "专业维护" or _PROFESSIONAL.search(cells[2]) else "personal"
    if len(cells) != 5:
        return info
    tag, _, value = cells[4].partition("：")
    if label == "专业安装" and tag == "准备":
        parts = [s.strip() for s in value.split("、")]
        if (1 <= len(parts) <= 8 and len(set(parts)) == len(parts)
                and all(0 < len(p) <= 70 and _safe_text(p) and not _EMPTY.fullmatch(p) for p in parts)):
            return {"preparation": parts}
    if (tag == "异常" and _SECTIONS[label] == ("use", "action") and not _PROFESSIONAL.search(cells[2])
            and re.fullmatch(r"[\w\u4e00-\u9fff、 ]{2,36}", value)
            and _safe_text(value) and not _EMPTY.fullmatch(value)
            and not re.search(r"继续|重试|请|自行|拆卸|修理|维修|恢复操作|忽略", value)):
        return {**info, "stop_condition": value}
    return {}


_PROFESSIONAL = re.compile(r"(?:必须|应|仅可|请)由专业人员|仅限专业人员")


def approved_line(text: str) -> bool:
    """仅检查一行内容。通过不代表该行已获授权、适用本款或足以支持某项改写。"""
    if not _safe_text(text):
        return False
    text = text.strip()
    if _INFO.match(text) or _PAGE.fullmatch(text) or _EMPTY.fullmatch(text) or text.endswith(("?", "？")):
        return False
    cells = [s.strip() for s in _CELLS.split(text)]
    if len(cells) == 1:
        return text not in _SECTIONS and not _CODE.fullmatch(text)
    # 型号对照表和目录只能辅助辨识。动作或说明必须有明确的正文列。
    return ((len(cells) in (3, 4) or (len(cells) == 5 and bool(guidance_from_line(text)) and bool(cells[3])))
            and cells[0] in _SECTIONS and bool(cells[1])
            and bool(re.search(r"\w", cells[2])) and not cells[2].endswith(("?", "？"))
            and not any(_EMPTY.fullmatch(value) for value in cells[1:]))


def _code(value: str) -> bool:
    # 只在明确的型号字段中识别，按完整单元格校验，避免截掉后缀。
    return (2 <= len(value) <= 64 and value.upper() not in MODEL_SKIP_WORDS
            and bool(_CODE.fullmatch(value)) and any(c.isalpha() for c in value))


def section_index(file):
    """一次索引原件的栏目正文。换页、换款、表格和未知栏目均终止当前栏目。"""
    section = page = None
    result = {}
    for row in file["lines"]:
        if page != row.get("page"):
            section, page = None, row.get("page")
        text = row["text"].strip()
        if not text:
            continue
        pair = re.fullmatch(r"([^：:]{1,90})[：:]\s*(.{1,500})", text)
        head = text.strip("【】[] #：:") if not pair else ""
        if head in _SECTIONS:
            section = head
        elif (pair and pair[1].strip() in ("开箱清单", "随箱清单")
              and not _INFO.match(text) and not _CELLS.search(text)
              and not text.startswith(("【", "[", "#")) and _safe_text(text)):
            # 无论是否写在“说明书”标题下，开箱/随箱清单统一归入 install/checklist，自动驱动点检与补件 Tab。
            label = pair[1].strip()
            result[row["line"]] = [label, label, pair[2].strip()]
        elif section:
            if (not pair or _INFO.match(text) or _CELLS.search(text)
                    or text.startswith(("【", "[", "#")) or not _safe_text(text)):
                section = None
            else:
                result[row["line"]] = [section, pair[1].strip(), pair[2].strip()]
    return result


def section_row(file, number, text):
    return section_index(file).get(number) or [s.strip() for s in _CELLS.split(text)]


def _target(code: str, binding_id: str, line: int, cells: list[str]) -> dict:
    label, title, instruction = cells[:3]
    result = cells[3] if len(cells) >= 4 else ""
    category, kind = _SECTIONS[label]
    if category == "manual" and re.search(r"图\s*\d+|图解|示意图", title + instruction):
        kind = "diagram"
    if _PROFESSIONAL.search(instruction):
        kind = "professional"
    steps = [{"title": title, "instruction": instruction, "expected_result": result}]
    if kind == "checklist":
        entries = [v.strip() for v in instruction.split("、")]
        if 1 <= len(entries) <= 20 and all(0 < len(v) <= 90 for v in entries):
            steps = []
            for entry in entries:
                part, _, place = entry.partition("：")
                steps.append({"title": part or entry, "instruction": entry, "location": place,
                              "expected_result": result})
    elif kind == "action" and instruction.startswith("①"):
        numbers = re.findall(r"[①-⑳]", instruction)
        parts = [s.strip() for s in re.split(r"[①-⑳]", instruction)[1:]]
        if all(parts) and numbers == [chr(ord("①") + i) for i in range(len(parts))]:
            steps = [{"title": title, "instruction": part,
                      "expected_result": result if i + 1 == len(parts) else ""} for i, part in enumerate(parts)]
    return {
        "key": "line_" + _digest([code, binding_id, line, cells])[:24],
        "binding_id": binding_id, "line": line, "scope": "accessory" if label == "配件安装" else "product",
        "category": category, "kind": kind, "title": title, "summary": instruction,
        "prerequisite": "", "aliases": [], "failure": "",
        "steps": steps,
    }


def parse_files(files: list[dict], *, model_code: str | None, consent: bool) -> dict:
    """只接受标注文本。型号上下文不跨文件，图片、对照行和文件名不补全任何技术事实。"""
    out = {"models": [], "selected": None, "targets": [], "conflicts": [], "applicability": [],
           "notices": [], "source": "local_rule" if consent else "manual"}
    if not consent:
        return out

    notices: dict[str, None] = {}
    identities: dict[str, dict[str, set[str]]] = {}
    rows: list[tuple[str, str, int, str, list[str]]] = []
    declarations = {}

    def identify(code: str, fields: dict[str, str]) -> None:
        facts = identities.setdefault(code, {"name": set(), "brand": set()})
        for key, value in fields.items():
            if value:
                facts[key].add(value)

    for file in sorted(files, key=lambda f: f["binding_id"]):
        name, bid = file["name"], file["binding_id"]
        if file["status"] != "read" or not file.get("lines"):
            reason = "图片未提取技术事实" if file["status"] == "image" else "未读到可定位的文字，请补传原文"
            notices[f"{name} · {reason}"] = None
            continue
        # 本函数只有文件名。调用方还须按实际来源角色排除客服、评价等非厂家资料。
        if _QUOTE.search(name) or _is_customer_feedback_binding(
            SimpleNamespace(context_key="", purpose_tags=()), SimpleNamespace(original_name=name)
        ):
            notices[f"{name} · 反馈资料仅供核对提问，未生成技术事实。"] = None
            continue

        scope: str | None = None
        fields: dict[str, str] = {}
        in_table = False
        line_counts = Counter(row["line"] for row in file["lines"])
        sections = section_index(file)
        for row in sorted(file["lines"], key=lambda r: r["line"]):
            line, text = row["line"], row["text"].strip()
            location = f"{name} · 第 {line} 行"
            if line < 1 or line_counts[line] != 1:
                notices[f"{location} · 位置不唯一或无效，请重新定位。"] = None
                scope, fields, in_table = None, {}, False
                continue
            if not text or _PAGE.fullmatch(text):
                continue
            metadata = _INFO.match(text)
            cells = [s.strip() for s in _CELLS.split(text)]
            if not _safe_text(text):
                notices[f"{location} · 该行缺失、受限或不适合作为技术依据，请核对原件。"] = None
                if metadata or cells[0].lower() in _MODEL_LABELS:
                    scope, fields, in_table = None, {}, False
                continue
            if metadata:
                label, value = metadata[1].lower(), metadata[2].strip()
                in_table = False
                if label in _MODEL_LABELS:
                    codes = [c.strip() for c in re.split(r"[、,，/;；]", value)]
                    scope = codes[0] if len(codes) == 1 and _code(codes[0]) else None
                    for code in codes:
                        if _code(code):
                            identify(code, fields)
                    if not scope:
                        notices[f"{location} · 型号范围不唯一或不完整，请逐款补充依据。"] = None
                    fields = {}
                else:
                    key = "brand" if label.startswith("品牌") else "name"
                    fields[key] = "" if _EMPTY.fullmatch(value) else value
                continue
            if len(cells) > 1 and cells[0].lower() in _MODEL_LABELS:
                scope, fields, in_table = None, {}, True
                continue
            if in_table and len(cells) > 1 and _code(cells[0]):
                identify(cells[0], {})
                continue
            # 只认整栏明确声明。配件、清单的局部说明不能代替整栏判断。
            if cells[0] == "适用性":
                if (scope and len(cells) == 3 and cells[1] in _SECTIONS
                        and _SECTIONS[cells[1]][1] != "checklist" and cells[1] != "配件安装"
                        and cells[2] in ("适用", "不适用")):
                    declarations.setdefault((scope, bid, _SECTIONS[cells[1]][0], cells[2]), (line, name))
                else:
                    notices[f"{location} · 请核对型号、指南栏目和适用性标注。"] = None
                continue
            if (len(cells) == 1 and not re.fullmatch(r"([^：:]{1,90})[：:]\s*(.{1,500})", text)
                    and text.strip("【】[] #：:") in _SECTIONS):
                continue
            cells = sections.get(line, cells)
            if cells[0] not in _SECTIONS:
                continue
            if (not scope or not approved_line("｜".join(cells)) or len(cells[1]) > 90
                    or any(len(part) > 500 for part in cells[2:])):
                notices[f"{location} · 缺少明确的型号、标题或正文，请手工核对。"] = None
                continue
            identify(scope, fields)
            fields = {}
            rows.append((scope, bid, line, location, cells))

    for code, fields in sorted(identities.items()):
        model = {"code": code}
        for key, values in fields.items():
            model[key] = next(iter(values)) if len(values) == 1 else ""
            if len(values) > 1:
                notices[f"{code} · 名称或品牌存在不同记载，请核对后填写。"] = None
        out["models"].append(model)

    selected = (model_code or "").strip()
    if not selected and len(identities) == 1:
        selected = next(iter(identities))
    if selected not in identities:
        notices["请选择原件中明确记载的完整型号，或手工指定依据。"] = None
    else:
        out["selected"] = selected
        out["applicability"] = [
            dict(binding_id=bid, category=category, status=status, line=line, source=name)
            for (code, bid, category, status), (line, name) in declarations.items() if code == selected
        ]
        variants: dict[str, dict[tuple[str, ...], str]] = defaultdict(dict)
        for scope, bid, line, location, cells in rows:
            if scope != selected:
                continue
            body = "｜".join(cells[1:])
            codes = _CODE.findall(body)
            if any(c != selected and (c in identities or c.startswith((selected + "-", selected + "_", selected + ".")))
                   for c in codes):
                notices[f"{location} · 正文还涉及其他型号，未作为本款依据。"] = None
                continue
            target = _target(selected, bid, line, cells)
            choices = variants[target["title"]]
            signature = (target["category"], target["kind"], target["scope"], *cells[2:],
                         str(guidance_from_line("｜".join(cells))))
            if signature in choices:
                continue
            choices[signature] = f"{location} · {'｜'.join(cells)}"
            out["targets"].append(target)
        out["conflicts"] = [{"title": title, "options": list(choices.values())}
                            for title, choices in variants.items() if len(choices) > 1]
        if not out["targets"]:
            notices["本款没有可直接采用的标注行，请补充原文或手工定位。"] = None
    out["notices"] = list(notices)
    return out
