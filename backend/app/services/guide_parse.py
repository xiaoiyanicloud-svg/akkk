"""从已获准读取的行整理本地候选。调用方负责原件、授权、核准和版本校验。"""
from __future__ import annotations

from collections import Counter, defaultdict
import re
from types import SimpleNamespace
import unicodedata

from app.services.ai_assist_svc import is_hazard
from app.services import guide_measurements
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
_MODEL_LABELS = {"型号", "产品型号", "完整型号", "机型", "model", "modell"}
_INFO = re.compile(r"^(产品名称|产品|品名|品牌名称|品牌|完整型号|产品型号|型号|机型|modell?)\s*[:：]\s*(.*)$", re.I)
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


_NUMBERED = re.compile(r"^(?:第[一二三四五六七八九十百\d]+[章节]|[一二三四五六七八九十百\d]+[、.．])\s*([^\n：:。|｜\t]{2,70})$")
_COVER_END = re.compile(r"(?:使用说明书?|产品说明书|使用手册|操作手册|用户手册)\s*$")
_ACCESSORY = re.compile(r"滤芯|耗材|部件|配件|零件|盒标|适配|包装代号|外盒")
_RESULT_LINE = re.compile(r"^(.{2,460}?[。！])\s*(?:核对结果|正常结果|预期结果)[：:]\s*(.{2,240})$")


def cover_code(text: str) -> str | None:
    """只认标题里唯一、独立书写的完整机型。空串表示有封面、范围未明，必须中断沿用。"""
    suffix = _COVER_END.search(text)
    if not suffix or _CELLS.search(text) or _INFO.match(text):
        return None
    prefix = text[:suffix.start()].strip()
    candidates = [tok for tok in _CODE.findall(prefix) if any(c.isdigit() for c in tok)]
    if not candidates:
        return None
    if (len(candidates) != 1 or not _safe_text(text) or not _code(candidates[0])
            or _ACCESSORY.search(prefix) or re.search(r"[、/，,；;或与和及]|系列|通用|兼容", prefix)):
        return ""
    code = candidates[0]
    return code if prefix.split()[-1] == code and _CODE.findall(prefix) == [code] else ""


# L07 当前仅能写入整机默认范围。遇到包装、硬件或替换装分界后，不再把下文默认为整机通用。
_VARIANT_HEADING = re.compile(
    r"^(?:适用)?(?:包装(?:版本|编号|代号|型号|规格)?|套餐|硬件(?:版本|型号)?|款式|配置版本|装箱方案|"
    r"pack(?:age)?|hardware|variant)\s*(?:[：:｜|\t]|[A-Za-z0-9][\w.-]{0,24}(?:\s|版|$))"
    r"|^(?:[A-Za-z0-9]+(?:型|款|版)?(?:包装|套餐)|(?:替换|替换件|替换滤芯|维修|赠品|单售)(?:装|包|套装|清单|包装|随箱|配件))"
    r"(?:$|\s|[:：|｜（(])", re.I)
_OTHER_BOX = re.compile(r"(?:随|仅限|只在|仅在|随附于)(?:单独购买的|另购的)?(?:替换|更换用|维修|单售|补发)|"
                        r"(?:替换装|替换件|维修包|补发包|单独购买|另购|不随(?:箱|主机)|另行提供|选配包)")
_SEPARATE_BOX = "存在单独的包装、硬件或替换件范围，不能按整机通用。请分开核实，补交明确适用本款的原文。"


def packaging_limits(file):
    """按原件行标记受限范围，自动、手工、修订与核准共用。新机型号行本身不能解除上方的套餐限制。"""
    restricted = set()
    scoped = False
    in_box = False
    for row in file["lines"]:
        text = row["text"].strip().strip("【】[] #")
        heading = _VARIANT_HEADING.match(text)
        if heading:
            scoped = True
        if text.rstrip("：:") in _SECTIONS:
            in_box = text.rstrip("：:") in ("开箱清单", "随箱清单")
        if scoped or ((in_box or "随箱清单" in text or "开箱清单" in text) and _OTHER_BOX.search(text)):
            restricted.add(row["line"])
    return restricted


def identity_before(file, number):
    """按文件和行向前定位。型号对照表、模糊封面和多机型声明均切断继承。"""
    active = None
    for row in file["lines"]:
        if row["line"] >= number:
            break
        text = row["text"]
        header = _INFO.match(text)
        if header and header[1].lower() in _MODEL_LABELS:
            value = header[2].strip()
            active = (value, row["line"]) if _code(value) and _safe_text(text) else None
        elif _CELLS.split(text)[0].strip().lower() in _MODEL_LABELS:
            active = None
        elif (cover := cover_code(text)) is not None:
            active = (cover, row["line"]) if cover else None
    return active


def codes_to_check(text, code):
    # 数字、单位及标题中的原款编号不当作另一个机型；部件代码也绝不据此确认适配。
    return sorted({token for token in _CODE.findall(text) if token != code
                   and token[0].isalpha() and any(ch.isdigit() for ch in token)})


def numbered_sections(file):
    """只收标题紧邻的单段，不把含条件的后续段落截断成完整操作。"""
    lines, result = file["lines"], {}
    for i, row in enumerate(lines[:-1]):
        heading = _NUMBERED.fullmatch(row["text"])
        if not heading or not _safe_text(row["text"]):
            continue
        title = heading[1].strip()
        body = lines[i + 1]
        if (body.get("page") != row.get("page") or body["line"] != row["line"] + 1
                or not approved_line(body["text"]) or _CELLS.search(body["text"])
                or cover_code(body["text"]) is not None or _NUMBERED.fullmatch(body["text"])
                or title in _SECTIONS or _PROFESSIONAL.search(body["text"])):
            continue
        after = lines[i + 2] if i + 2 < len(lines) else None
        if after and not (_NUMBERED.fullmatch(after["text"]) or _INFO.match(after["text"])):
            continue
        text = body["text"]
        cells = ["产品说明书", title, text]
        # 无结果时仅作原文阅读；有明确结果且标题明确栏目才拆成可核对的操作。
        match = _RESULT_LINE.fullmatch(text)
        if match and re.match(r"^(?:安装|使用|操作|故障排查)", title):
            section = "安装教程" if title.startswith("安装") else "故障排查" if title.startswith("故障排查") else "使用教程"
            cells = [section, title, match[1], match[2]]
        result[body["line"]] = (row["line"], cells)
    return result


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
    result.update({n: cells for n, (_, cells) in numbered_sections(file).items()})
    return result


def section_row(file, number, text):
    return section_index(file).get(number) or [s.strip() for s in _CELLS.split(text)]


def _checklist_entries(text):
    """预装组件括号里的物品保留在同一行。括号不完整时不拆成独立散件。"""
    pairs = {"（": "）", "(": ")", "【": "】", "[": "]"}
    stack, parts, start = [], [], 0
    for i, ch in enumerate(text):
        if ch in pairs:
            stack.append(pairs[ch])
        elif ch in pairs.values():
            if not stack or stack.pop() != ch:
                return [text]
        elif ch == "、" and not stack:
            parts.append(text[start:i].strip())
            start = i + 1
    return [text] if stack else [*parts, text[start:].strip()]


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
        entries = _checklist_entries(instruction)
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
    """按原文位置整理，型号上下文不跨文件，图片、对照行和文件名不补全任何技术事实。"""
    out = {"models": [], "selected": None, "targets": [], "conflicts": [], "applicability": [],
           "notices": [], "pending_codes": [], "comparisons": [], "source": "local_rule" if consent else "manual"}
    if not consent:
        return out

    notices: dict[str, None] = {}
    identities: dict[str, dict[str, set[str]]] = {}
    rows: list[tuple[str, str, int, str, list[str]]] = []
    declarations = {}
    pending_codes = []
    measurements = []
    origins = {}

    def identify(code: str, fields: dict[str, str]) -> None:
        facts = identities.setdefault(code, {"name": set(), "brand": set()})
        for key, value in fields.items():
            if value:
                facts[key].add(value)

    for file in sorted(files, key=lambda f: f["binding_id"]):
        name, bid = file["name"], file["binding_id"]
        if file["status"] != "read" or not file.get("lines"):
            reason = "图片未提取技术事实" if file["status"] == "image" else file.get("reason") or "未读到可定位的文字，请补传原文"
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
        restricted = packaging_limits(file)
        if restricted:
            notices[f"{name} · 第 {min(restricted)} 行起 · {_SEPARATE_BOX}"] = None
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
            cover = cover_code(text)
            if cover is not None:
                scope, fields, in_table = cover or None, {}, False
                if cover:
                    identify(cover, {})
                    origins.setdefault(cover, dict(binding_id=bid, line=line))
                else:
                    notices[f"{location} · 封面型号不唯一，请补充明确的机型行。"] = None
                continue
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
                            origins.setdefault(code, dict(binding_id=bid, line=line))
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
            if line in restricted:
                continue
            if scope and (unverified := codes_to_check(text, scope)):
                pending_codes.append((scope, bid, line, name, unverified, bool(_ACCESSORY.search(text))))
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
            allowed = file.get("allowed_categories")
            if scope and (allowed is None or "manual" in allowed) and (measure := guide_measurements.observe(cells)):
                origin = dict(binding_id=bid, source=name, line=line, label=cells[1], value=cells[2])
                measurements.append((scope, origin, *measure))
            if cells[0] not in _SECTIONS:
                continue
            if allowed is not None and _SECTIONS[cells[0]][0] not in allowed:
                notices[f"{name} · 存在用途不符的条目，请核对原件用途。"] = None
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
        if code in origins:
            model["origin"] = origins[code]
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
        for scope, bid, line, name, tokens, part in pending_codes:
            if scope == selected:
                out["pending_codes"].append(dict(binding_id=bid, line=line, source=name, codes=tokens,
                                                 reason="accessory" if part else "unknown"))
        out["comparisons"], disputed = guide_measurements.compare(measurements, selected)
        variants: dict[str, dict[tuple[str, ...], str]] = defaultdict(dict)
        for scope, bid, line, location, cells in rows:
            if scope != selected:
                continue
            body = "｜".join(cells[1:])
            codes = _CODE.findall(body)
            if codes_to_check(body, selected) or any(c != selected and (c in identities or c.startswith((selected + "-", selected + "_", selected + ".")))
                   for c in codes):
                notices[f"{location} · 正文还涉及其他型号，未作为本款依据。"] = None
                continue
            target = _target(selected, bid, line, cells)
            measure = guide_measurements.observe(cells)
            if measure and measure[0] in disputed:
                continue
            choices = variants[target["title"]]
            signature = (target["category"], target["kind"], target["scope"], *cells[2:],
                         str(guidance_from_line("｜".join(cells))))
            if measure and measure[1] and measure[2]:
                number, unit = measure[1]
                signature = ("manual", "reference", "product", str(number.normalize()), unit)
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
