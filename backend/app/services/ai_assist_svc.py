from __future__ import annotations

import base64
import copy
import io
import json
from pathlib import Path
import re
import unicodedata
from typing import Any, Callable, Literal
import uuid

import httpx
from PIL import Image, ImageFilter, ImageOps, ImageStat

from app.core.config import GENERATED_CDN_DIR, UPLOAD_DIR, settings
from app.schemas.api_schemas import (
    AiGenerateFaultResponse,
    AiPolishContentResponse,
    AiRecommendPartsResponse,
    H5AiAssistResponse,
    H5StepInspectResponse,
    InspectVerdict,
    LangCode,
    MatchedCardDTO,
    MatchedCardType,
    RecommendedSparePart,
)
from app.schemas.guide import (
    AiManualParseResponse,
    GuideContentSchema,
    ServiceCommitmentItem,
    SparePartItem,
)

HAZARD_PATTERNS = re.compile(
    r"(冒烟|起火|焦味|焦糊|烧焦|焦臭|糊味|火星|火花|漏电|触电|电击|电池鼓包|烫手|异常发热|燃气泄漏|煤气味"
    r"|smok(?:e|ing)|on fire|sparks?|electric shock|smells? burnt|Brandgeruch|Rauch|Stromschlag"
    r"|拆锂电|拆电池|剥开电池|电池开盖|拆机|拆开主机|拆外壳|拆主板|拆电路板|短接220|短接|高压电|强电|220V接线"
    r"|火烧|打火机烤|明火加热|剪断电源线|改装燃气|改装油路|油路改装|改油路|改装电路|改装电源|液化气|冒烟起火|电火花"
    r"|disassemble\s+battery|disassemble\s+unit|disassemble\s+motor|open\s+lithium|open\s+casing"
    r"|bypass\s+fuse|short\s+circuit|high\s+voltage|open\s+flame|use\s+lighter|cut\s+mains|burning\s+smell"
    r"|fuel\s+mod|gas\s+mod|Akku\s+öffnen|Gehäuse\s+öffnen|Hochspannung|Kurzschluss|offene\s+Flamme|Feuerzeug|Kabel\s+durchschneiden)",
    re.I,
)


def is_hazard(text: str) -> bool:
    compact = re.sub(r"[\s·，,。./\-_\u200b]+", "", unicodedata.normalize("NFKC", text))
    return bool(HAZARD_PATTERNS.search(text) or HAZARD_PATTERNS.search(compact)
                or re.search(r"鼓包|短路|明火|漏水|过热|烧糊|烧塑料|塑料(?:烧|焦|糊|融)|冒[白黑浓青]烟|燃气味|burning|burntplastic|electricshock|shortcircuit|onfire|highvoltage", compact, re.I))


MISSING_PART_PATTERNS = re.compile(
    r"(少件|缺件|少发|漏发|少配件|缺配件|配件坏|卡扣断|裂了|破损|断了|碎了|补发|补寄"
    r"|missing|broken|crack|damaged|spare|replacement|fehlteil|defekt|ersatz)",
    re.I,
)

INSTALL_CUE_PATTERNS = re.compile(
    r"(哪个口|接哪|怎么接|接进水|进水口|出水口|怎么装|怎么安装|插哪|插到|插不动|拔出来|生料带|缠几圈|三通|安装|哪一步"
    r"|which\s+port|inlet|outlet|how\s+to\s+install|setup|insert|connect|ptfe|how\s+to\s+remove|welcher\s+anschluss|einbau)",
    re.I,
)

DAILY_OPS_CUE_PATTERNS = re.compile(
    r"(换完|换芯|换滤芯|滤芯|复位|清零|消灯|怎么消|灭灯|长按|保养|清洗|除垢|散热|收纳|关机"
    r"|reset|filter|replace|care|descale|clean|cooldown|timer|wartung|zurücksetzen)",
    re.I,
)

FAULT_CUE_PATTERNS = re.compile(
    r"(不出水|制水慢|嗡嗡|异响|声音|响声|漏水|渗水|闪灯|红灯常亮|闪烁|报错|故障|打不着|点不着|白烟|熄火|不加热|没反应"
    r"|error|blink|leak|drip|no\s+water|buzz|noise|smoke|fail|fehler|blinkt|leck|kein\s+wasser)",
    re.I,
)

SEMANTIC_SYNONYMS: dict[str, set[str]] = {
    "进水": {"进水口", "水源", "冷水", "pe管", "水管", "接头", "快接", "三通", "inlet", "feed"},
    "安装": {"装机", "连接", "接管", "插管", "接口", "拧紧", "setup", "install"},
    "卡扣": {"c型", "锁扣", "防漏", "卡箍", "clip", "clamp"},
    "漏水": {"渗水", "滴水", "漏", "湿", "drip", "leak"},
    "复位": {"清零", "消灯", "灭灯", "长按", "重设", "reset"},
    "滤芯": {"换芯", "ppc", "ro膜", "滤网", "filter", "cartridge"},
    "不出水": {"气堵", "空气", "排空", "冲洗", "喷气", "慢", "红灯", "air", "flow"},
    "嗡嗡": {"异响", "噪音", "气堵", "水泵", "轰鸣", "noise", "buzz"},
    "柴暖": {"油泵", "排油", "点火", "电压", "白烟", "heater", "fuel"},
}

ERROR_CODE_RE = re.compile(r"\b([A-Z]{1,4}[-_]?\d{1,3})\b")


def _pick_i18n(val: Any, lang: LangCode) -> str:
    if isinstance(val, str):
        return val.strip()
    if not isinstance(val, dict):
        return ""
    return str(val.get(lang) or val.get("en") or val.get("zh") or next(iter(val.values()), "")).strip()


def _clean_step_title(title: str) -> str:
    return re.sub(r"^(第\s*\d+\s*步[：:\s]*|Step\s*\d+[：:\s]*|Schritt\s*\d+[：:\s]*)", "", title, flags=re.I).strip()


def _truncate(text: str, max_len: int = 68) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    if len(clean) <= max_len:
        return clean
    return clean[: max_len - 1].rstrip() + "…"


def _extract_raw_tokens(text: str) -> set[str]:
    tokens: set[str] = set()
    for word in re.findall(r"[a-zA-Z0-9_-]{2,}", text.lower()):
        tokens.add(word)
    for run in re.findall(r"[\u4e00-\u9fff]+", text):
        if len(run) == 1:
            tokens.add(run)
            continue
        for n in (2, 3):
            for i in range(0, len(run) - n + 1):
                tokens.add(run[i : i + n])
        if 2 <= len(run) <= 6:
            tokens.add(run)
    return tokens


def _extract_tokens(text: str) -> set[str]:
    expanded = set(_extract_raw_tokens(text))
    lowered = text.lower()
    for anchor, syns in SEMANTIC_SYNONYMS.items():
        if anchor in lowered or any(s in lowered for s in syns):
            expanded.add(anchor)
            expanded.update(syns)
    return expanded


def _has_free_claim_policy(config: dict[str, Any]) -> bool:
    comp_opts = config.get("compliance_options") or {}
    if comp_opts.get("show_no_return_notice") is False:
        return False
    return any(
        isinstance(sp, dict) and sp.get("allow_free_claim") is True
        for sp in (config.get("spares") or [])
    )


def _all_steps(config: dict[str, Any]) -> list[dict[str, Any]]:
    """Read steps strictly from the scoped single batch (never aggregate multiple distinct batches)."""
    batches = list(config.get("batches") or [])
    if len(batches) != 1:
        return []
    content = batches[0].get("content") or {}
    return list(content.get("steps") or [])


def _all_faults(config: dict[str, Any]) -> list[dict[str, Any]]:
    """Read fault cards strictly from the scoped single batch (never aggregate multiple distinct batches)."""
    batches = list(config.get("batches") or [])
    if len(batches) != 1:
        return []
    content = batches[0].get("content") or {}
    return list(content.get("fault_cards") or [])


def _find_spare_name(config: dict[str, Any], sku: str | None, lang: LangCode) -> str | None:
    if not sku:
        return None
    for sp in config.get("spares", []):
        if sp.get("sku") == sku:
            return _pick_i18n(sp.get("name_i18n"), lang) or sku
    return sku


def _strip_json_fences(raw: str) -> str:
    txt = raw.strip()
    if txt.startswith("```"):
        txt = re.sub(r"^```(?:json)?\s*", "", txt, flags=re.I)
        txt = re.sub(r"\s*```$", "", txt)
    return txt.strip()


async def _call_openai_compat_json(
    *,
    model: str,
    messages: list[dict[str, Any]],
    timeout: float = 15.0,
) -> dict[str, Any] | None:
    if not settings.dashscope_api_key.strip():
        return None
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            r = await client.post(
                f"{settings.dashscope_base_url.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {settings.dashscope_api_key.strip()}"},
                json={
                    "model": model,
                    "messages": messages,
                    "temperature": 0.15,
                    "response_format": {"type": "json_object"},
                },
            )
            if r.status_code == 200:
                content = r.json()["choices"][0]["message"]["content"]
                return json.loads(_strip_json_fences(content))
    except Exception:
        return None
    return None


async def _call_gemini_json(
    *,
    model: str,
    system_prompt: str,
    parts: list[dict[str, Any]],
    timeout: float = 15.0,
) -> dict[str, Any] | None:
    if not settings.gemini_api_key.strip():
        return None
    try:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={settings.gemini_api_key.strip()}"
        )
        async with httpx.AsyncClient(timeout=timeout) as client:
            r = await client.post(
                url,
                json={
                    "system_instruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"parts": parts}],
                    "generationConfig": {
                        "temperature": 0.15,
                        "responseMimeType": "application/json",
                    },
                },
            )
            if r.status_code == 200:
                content = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(_strip_json_fences(content))
    except Exception:
        return None
    return None


# =============================================================================
# Engine 2: C-End Semantic & Operational Triage AI (Zero-Hallucination Routing)
# =============================================================================


def _build_card_catalog(config: dict[str, Any], lang: LangCode) -> dict[str, Any]:
    steps = _all_steps(config)
    faults = _all_faults(config)
    spares = list(config.get("spares") or [])

    install_steps: list[dict[str, Any]] = []
    daily_ops: list[dict[str, Any]] = []
    install_idx = 0
    for st in steps:
        scene = st.get("scene") or "unboxing_install"
        sid = str(st.get("step_id") or "").strip()
        if not sid:
            continue
        title = _clean_step_title(_pick_i18n(st.get("title"), lang) or sid)
        instr = _pick_i18n(st.get("instruction"), lang)
        pitfall = _pick_i18n(st.get("pitfall_tip"), lang)
        faq_texts = [
            f"{_pick_i18n(fq.get('q'), lang)} {_pick_i18n(fq.get('q'), 'zh')} {_pick_i18n(fq.get('a'), lang)}"
            for fq in st.get("quick_faqs", [])
        ]
        hotspot_texts = [
            f"{_pick_i18n(hs.get('label'), lang)} {_pick_i18n(hs.get('label'), 'zh')}"
            for hs in st.get("hotspots", [])
        ]
        search_blob = " ".join(
            [
                title,
                _pick_i18n(st.get("title"), "zh"),
                instr,
                _pick_i18n(st.get("instruction"), "zh"),
                pitfall,
                *faq_texts,
                *hotspot_texts,
            ]
        )
        if scene == "daily_operation":
            daily_ops.append(
                {
                    "id": sid,
                    "scene": "daily_operation",
                    "title": title,
                    "instruction": instr,
                    "pitfall": pitfall,
                    "linked_fault_id": st.get("linked_fault_id"),
                    "quick_faqs": st.get("quick_faqs", []),
                    "search_blob": search_blob,
                }
            )
        else:
            install_idx += 1
            install_steps.append(
                {
                    "id": sid,
                    "step_num": install_idx,
                    "scene": "unboxing_install",
                    "title": title,
                    "instruction": instr,
                    "pitfall": pitfall,
                    "linked_fault_id": st.get("linked_fault_id"),
                    "quick_faqs": st.get("quick_faqs", []),
                    "search_blob": search_blob,
                }
            )

    fault_items: list[dict[str, Any]] = []
    for fc in faults:
        fid = str(fc.get("fault_id") or "").strip()
        if not fid:
            continue
        err_code = str(fc.get("error_code") or "").strip()
        title = _pick_i18n(fc.get("symptom_title"), lang) or err_code or fid
        desc = _pick_i18n(fc.get("symptom_desc"), lang)
        precheck_texts = [
            f"{_pick_i18n(pq.get('q'), lang)} {_pick_i18n(pq.get('q'), 'zh')}"
            for pq in fc.get("prechecks", [])
        ]
        search_blob = " ".join(
            [
                err_code,
                title,
                _pick_i18n(fc.get("symptom_title"), "zh"),
                desc,
                _pick_i18n(fc.get("symptom_desc"), "zh"),
                *precheck_texts,
            ]
        )
        fault_items.append(
            {
                "id": fid,
                "error_code": err_code,
                "title": title,
                "desc": desc,
                "prechecks": fc.get("prechecks", []),
                "fix_steps_ref": fc.get("fix_steps_ref", []),
                "fallback_spare_sku": fc.get("fallback_spare_sku"),
                "search_blob": search_blob,
                "raw": fc,
            }
        )

    spare_items: list[dict[str, Any]] = []
    for sp in spares:
        sku = str(sp.get("sku") or "").strip()
        if not sku:
            continue
        name = _pick_i18n(sp.get("name_i18n"), lang) or sku
        spare_items.append(
            {
                "id": sku,
                "name": name,
                "search_blob": f"{sku} {name} {_pick_i18n(sp.get('name_i18n'), 'zh')}",
            }
        )

    return {
        "install_steps": install_steps,
        "daily_ops": daily_ops,
        "fault_cards": fault_items,
        "spares": spare_items,
    }


def _make_matched_card(
    catalog: dict[str, Any],
    card_type: MatchedCardType | None,
    card_id: str | None,
    lang: LangCode,
) -> MatchedCardDTO | None:
    if not card_type or not card_id:
        return None
    if card_type == "install_step":
        st = next((x for x in catalog["install_steps"] if x["id"] == card_id), None)
        if not st:
            return None
        badge = (
            f"安装第 {st['step_num']} 步"
            if lang == "zh"
            else f"Schritt {st['step_num']}"
            if lang == "de"
            else f"Setup Step {st['step_num']}"
        )
        return MatchedCardDTO(
            card_type="install_step",
            card_id=st["id"],
            title=st["title"],
            summary=_truncate(st["instruction"] or st["pitfall"], 66),
            scene="unboxing_install",
            badge=badge,
        )
    if card_type == "daily_operation":
        st = next((x for x in catalog["daily_ops"] if x["id"] == card_id), None)
        if not st:
            return None
        badge = "日常操作/复位" if lang == "zh" else "Pflege & Reset" if lang == "de" else "Care & Reset"
        return MatchedCardDTO(
            card_type="daily_operation",
            card_id=st["id"],
            title=st["title"],
            summary=_truncate(st["instruction"] or st["pitfall"], 66),
            scene="daily_operation",
            badge=badge,
        )
    if card_type == "fault_card":
        fc = next((x for x in catalog["fault_cards"] if x["id"] == card_id), None)
        if not fc:
            return None
        return MatchedCardDTO(
            card_type="fault_card",
            card_id=fc["id"],
            title=fc["title"],
            summary=_truncate(fc["desc"] or fc["error_code"], 66),
            scene="fault_diagnosis",
            badge=fc["error_code"] or ("排障卡" if lang == "zh" else "Fix Card"),
        )
    if card_type == "spare_claim":
        sp = next((x for x in catalog["spares"] if x["id"] == card_id), None)
        if card_id != "__SPARE__" and not sp:
            return None
        badge = "免费补件" if lang == "zh" else "Gratis-Ersatz" if lang == "de" else "Free Part"
        title = (
            sp["name"]
            if sp
            else ("开箱少件 / 破损拍照补发" if lang == "zh" else "Missing / Damaged Part Support")
        )
        summary = (
            "拍照上传现场图即可领 4 位免费补寄口令，无需退整机"
            if lang == "zh"
            else "Foto hochladen für 4-stelligen Gratis-Ersatzcode"
            if lang == "de"
            else "Snap 1 photo for a 4-char free replacement code"
        )
        return MatchedCardDTO(
            card_type="spare_claim",
            card_id=sp["id"] if sp else "__SPARE__",
            title=title,
            summary=summary,
            scene=None,
            badge=badge,
        )
    return None


def _score_text_match(q_raw: set[str], q_exp: set[str], blob: str) -> float:
    b_raw = _extract_raw_tokens(blob)
    b_exp = _extract_tokens(blob)
    exact_hits = len(q_raw & b_raw)
    syn_hits = len((q_exp & b_exp) - (q_raw & b_raw))
    return exact_hits * 2.0 + syn_hits * 0.6


def _rule_fallback_answer(
    config: dict[str, Any],
    *,
    question: str,
    step_id: str | None,
    lang: LangCode,
) -> H5AiAssistResponse:
    q_lower = question.lower().strip()
    q_raw_tokens = _extract_raw_tokens(question)
    q_tokens = _extract_tokens(question)
    catalog = _build_card_catalog(config, lang)
    emergency = config.get("emergency_contact") or None

    has_missing_cue = bool(MISSING_PART_PATTERNS.search(question))
    has_install_cue = bool(INSTALL_CUE_PATTERNS.search(question))
    has_ops_cue = bool(DAILY_OPS_CUE_PATTERNS.search(question))
    has_fault_cue = bool(FAULT_CUE_PATTERNS.search(question))

    # 1. Missing/damaged part priority when explicitly asking for spare replacement
    free_claim_ok = _has_free_claim_policy(config)
    if has_missing_cue and not has_ops_cue:
        eligible_spares = [
            sp for sp in catalog["spares"]
            if any(
                raw_sp.get("sku") == sp["id"] and raw_sp.get("allow_free_claim") is True
                for raw_sp in (config.get("spares") or [])
                if isinstance(raw_sp, dict)
            )
        ]
        if free_claim_ok and eligible_spares:
            best_spare: dict[str, Any] | None = None
            best_sp_score = 0
            for sp in eligible_spares:
                sp_tokens = _extract_tokens(sp["search_blob"])
                score = len(q_tokens & sp_tokens)
                if score > best_sp_score:
                    best_sp_score = score
                    best_spare = sp
            spare_card_id = best_spare["id"] if best_spare and best_sp_score >= 1 else "__SPARE__"
            matched_card = _make_matched_card(catalog, "spare_claim", spare_card_id, lang)
            spare_names = ", ".join(sp["name"] for sp in eligible_spares[:3])
            if lang == "zh":
                ans = (
                    f"如发现开箱少件或配件破损，请点击下方卡片核对适用政策，按提示上传现场图，"
                    f"系统将生成 4 位补件核销口令（适用配件：{spare_names}）。"
                )
            elif lang == "de":
                ans = (
                    f"Bei Fehlteilen oder Defekten laden Sie bitte unten ein Foto hoch, "
                    f"um Ihren 4-stelligen Service-Code zu erhalten."
                )
            else:
                ans = (
                    f"For eligible missing or damaged parts, tap the card below to upload 1 site photo "
                    f"and generate a 4-char support code."
                )
            return H5AiAssistResponse(
                status="ANSWERED",
                answer=ans,
                source="rule_fallback",
                intent="spare_claim",
                matched_card=matched_card,
                suggested_part=(best_spare["name"] if best_spare else spare_names) or None,
                emergency_contact=emergency,
            )

        if lang == "zh":
            ans = "如发现配件缺失或破损，请联系官方客服提供型号与现场照片核实处理（当前机型未开通自动免费补件承诺）。"
        elif lang == "de":
            ans = "Bei fehlenden oder beschädigten Teilen wenden Sie sich bitte mit Modell und Foto an den offiziellen Kundendienst."
        else:
            ans = "For missing or damaged parts, please contact official support with your model code and a photo for verification."
        return H5AiAssistResponse(
            status="ANSWERED",
            answer=ans,
            source="rule_fallback",
            intent="unknown",
            matched_card=None,
            emergency_contact=emergency,
        )

    # 2. Score across Fault Cards, Daily Operations, and Install Steps
    best_candidate: tuple[float, MatchedCardType, dict[str, Any]] | None = None

    for fc in catalog["fault_cards"]:
        err_code = fc["error_code"]
        score = _score_text_match(q_raw_tokens, q_tokens, fc["search_blob"])
        if err_code and err_code.lower() in q_lower:
            score += 15.0
        if has_fault_cue:
            score += 2.0
        if score >= 3.0 and (best_candidate is None or score > best_candidate[0]):
            best_candidate = (score, "fault_card", fc)

    for op in catalog["daily_ops"]:
        score = _score_text_match(q_raw_tokens, q_tokens, op["search_blob"])
        if has_ops_cue and score > 0:
            score += 3.0
        if score >= 3.0 and (best_candidate is None or score > best_candidate[0]):
            best_candidate = (score, "daily_operation", op)

    for st in catalog["install_steps"]:
        base_score = _score_text_match(q_raw_tokens, q_tokens, st["search_blob"])
        score = base_score
        if has_install_cue:
            score += 2.5
        if step_id and st["id"] == step_id and base_score >= 1.5:
            score += 1.0
        if score >= 3.0 and (best_candidate is None or score > best_candidate[0]):
            best_candidate = (score, "install_step", st)

    if best_candidate:
        _score, ctype, item = best_candidate
        matched_card = _make_matched_card(catalog, ctype, item["id"], lang)

        if ctype == "fault_card":
            raw_fc = item["raw"]
            err_code = item["error_code"]
            sym_title = item["title"]
            sym_desc = item["desc"]
            prechecks = [
                f"{idx + 1}. {_pick_i18n(pq.get('q'), lang)}"
                for idx, pq in enumerate(raw_fc.get("prechecks", [])[:2])
            ]
            spare_name = _find_spare_name(config, raw_fc.get("fallback_spare_sku"), lang)
            if lang == "zh":
                parts = [f"已为您定位排查卡【{err_code} · {sym_title}】：{sym_desc}"]
                if prechecks:
                    parts.append("先核对：" + "；".join(prechecks))
                if spare_name and free_claim_ok:
                    parts.append(f"若自检后仍未恢复，可点开卡片提交现场照片联系客服核实配件【{spare_name}】。")
                answer = "\n".join(parts)
            elif lang == "de":
                parts = [f"Passende Hilfe [{err_code} · {sym_title}]: {sym_desc}"]
                if prechecks:
                    parts.append("Prüfpunkte: " + " | ".join(prechecks))
                answer = "\n".join(parts)
            else:
                parts = [f"Matched fix card [{err_code} · {sym_title}]: {sym_desc}"]
                if prechecks:
                    parts.append("Quick checks: " + " | ".join(prechecks))
                if spare_name and free_claim_ok:
                    parts.append(f"If still unresolved, open the card below to submit a photo for [{spare_name}].")
                answer = "\n".join(parts)
            return H5AiAssistResponse(
                status="ANSWERED",
                answer=answer,
                source="rule_fallback",
                intent="fault",
                matched_card=matched_card,
                matched_fault_id=item["id"],
                suggested_part=spare_name,
                emergency_contact=emergency,
            )

        if ctype == "daily_operation":
            # Prefer matching quick FAQ answer if very close
            faq_ans = ""
            best_faq_ov = 0
            for fq in item.get("quick_faqs", []):
                ov = len(q_tokens & _extract_tokens(f"{_pick_i18n(fq.get('q'), lang)} {_pick_i18n(fq.get('q'), 'zh')}"))
                if ov > best_faq_ov:
                    best_faq_ov = ov
                    faq_ans = _pick_i18n(fq.get("a"), lang)
            body = faq_ans if best_faq_ov >= 2 and faq_ans else item["instruction"]
            pitfall = item["pitfall"]
            if lang == "zh":
                ans = f"已定位到操作与保养指引【{item['title']}】：\n{body}" + (f"\n提示：{pitfall}" if pitfall else "")
            elif lang == "de":
                ans = f"Pflege- & Reset-Anleitung [{item['title']}]:\n{body}"
            else:
                ans = f"Care & operation guide [{item['title']}]:\n{body}"
            return H5AiAssistResponse(
                status="ANSWERED",
                answer=ans,
                source="rule_fallback",
                intent="daily_operation",
                matched_card=matched_card,
                matched_fault_id=item.get("linked_fault_id"),
                emergency_contact=emergency,
            )

        # install_step
        faq_ans = ""
        best_faq_ov = 0
        for fq in item.get("quick_faqs", []):
            ov = len(q_tokens & _extract_tokens(f"{_pick_i18n(fq.get('q'), lang)} {_pick_i18n(fq.get('q'), 'zh')}"))
            if ov > best_faq_ov:
                best_faq_ov = ov
                faq_ans = _pick_i18n(fq.get("a"), lang)
        body = faq_ans if best_faq_ov >= 2 and faq_ans else item["instruction"]
        pitfall = item["pitfall"]
        if lang == "zh":
            ans = f"对应安装第 {item['step_num']} 步【{item['title']}】：\n{body}" + (f"\n避坑提醒：{pitfall}" if pitfall else "")
        elif lang == "de":
            ans = f"Aufbau Schritt {item['step_num']} [{item['title']}]:\n{body}"
        else:
            ans = f"Setup Step {item['step_num']} [{item['title']}]:\n{body}"
        return H5AiAssistResponse(
            status="ANSWERED",
            answer=ans,
            source="rule_fallback",
            intent="install",
            matched_card=matched_card,
            matched_fault_id=item.get("linked_fault_id"),
            emergency_contact=emergency,
        )

    # 3. Unmatched query: zero hallucination, never promise free replacement without policy
    codes_preview = " / ".join(fc["error_code"] for fc in catalog["fault_cards"][:4] if fc["error_code"])
    if lang == "zh":
        ans = (
            "暂未在当前机型官方安装与排障库中匹配到完全对应的条目。"
            + (f"您可输入具体报错码（如 {codes_preview}）或描述具体部位；" if codes_preview else "")
            + (
                "若是适用范围内的配件缺失或损坏，可在「补件」页提交现场照片申请核实。"
                if free_claim_ok
                else "如需进一步帮助，请联系官方客服提供型号与现象核实。"
            )
        )
    elif lang == "de":
        ans = (
            "Kein exakter Eintrag in der offiziellen Anleitung gefunden. "
            + (f"Geben Sie einen Fehlercode ({codes_preview}) ein " if codes_preview else "")
            + (
                "oder nutzen Sie den Ersatzteil-Tab für berechtigte Teile."
                if free_claim_ok
                else "oder kontaktieren Sie den offiziellen Kundendienst."
            )
        )
    else:
        ans = (
            "No exact match in this model's official guide yet. "
            + (f"Try an error code ({codes_preview}) or ask about setup/care, " if codes_preview else "")
            + (
                "or open the Parts tab for eligible replacement parts."
                if free_claim_ok
                else "or contact official support with your model code for verification."
            )
        )
    return H5AiAssistResponse(
        status="ANSWERED",
        answer=ans,
        source="rule_fallback",
        intent="unknown",
        matched_card=None,
        emergency_contact=emergency,
    )


async def _call_live_triage_llm(
    config: dict[str, Any],
    *,
    question: str,
    step_id: str | None,
    lang: LangCode,
) -> H5AiAssistResponse | None:
    if not (settings.dashscope_api_key.strip() or settings.gemini_api_key.strip()):
        return None

    catalog = _build_card_catalog(config, lang)
    compact_context = {
        "install_steps": [
            {"card_id": x["id"], "step_num": x["step_num"], "title": x["title"], "instruction": x["instruction"]}
            for x in catalog["install_steps"]
        ],
        "daily_operation_cards": [
            {"card_id": x["id"], "title": x["title"], "instruction": x["instruction"]}
            for x in catalog["daily_ops"]
        ],
        "fault_cards": [
            {"card_id": x["id"], "error_code": x["error_code"], "title": x["title"], "desc": x["desc"]}
            for x in catalog["fault_cards"]
        ],
        "spares": [{"sku": x["id"], "name": x["name"]} for x in catalog["spares"]],
    }
    system_prompt = (
        "You are an official hardware support triage router. "
        "Your ONLY job is intent classification and deterministic routing based strictly on the provided catalog.\n"
        "Rules:\n"
        "1. NEVER invent repair steps, electrical/battery disassembly, or parameters outside the catalog.\n"
        "2. Return valid JSON ONLY with keys: "
        '{"intent": "install|daily_operation|fault|spare_claim|unknown", '
        '"card_type": "install_step|daily_operation|fault_card|spare_claim|null", '
        '"card_id": "exact id from catalog or __SPARE__ or null", '
        '"answer": "concise grounded reply <= 90 words in target language"}.\n'
        "3. If the user asks about missing/broken parts, use card_type='spare_claim'.\n"
        "4. If nothing in the catalog matches, set intent='unknown', card_type=null, card_id=null, "
        "and instruct the buyer to snap a photo for a free replacement part code.\n"
        f"Target language: {lang}\n"
        f"Current step_id hint: {step_id or 'none'}\n"
        f"Catalog JSON: {json.dumps(compact_context, ensure_ascii=False)}"
    )

    parsed = await _call_openai_compat_json(
        model=settings.dashscope_text_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        timeout=9.0,
    )
    if parsed is None:
        parsed = await _call_gemini_json(
            model=settings.gemini_text_model,
            system_prompt=system_prompt,
            parts=[{"text": question}],
            timeout=9.0,
        )
    if not isinstance(parsed, dict) or not parsed.get("answer"):
        return None

    answer_text = str(parsed.get("answer") or "").strip()
    if HAZARD_PATTERNS.search(answer_text):
        return None

    raw_intent = str(parsed.get("intent") or "unknown")
    intent: Any = raw_intent if raw_intent in ("install", "daily_operation", "fault", "spare_claim", "unknown") else "unknown"
    raw_ctype = parsed.get("card_type")
    raw_cid = parsed.get("card_id")
    matched_card: MatchedCardDTO | None = None
    if raw_ctype in ("install_step", "daily_operation", "fault_card", "spare_claim") and isinstance(raw_cid, str):
        matched_card = _make_matched_card(catalog, raw_ctype, raw_cid.strip(), lang)

    # Zero-hallucination guard: model may ONLY route to a verified catalog card.
    # Reject both unknown card IDs AND ungrounded free-text replies with no matched card.
    if matched_card is None:
        return None
    if matched_card.card_type == "spare_claim" and not _has_free_claim_policy(config):
        return None

    matched_fault_id = matched_card.card_id if matched_card and matched_card.card_type == "fault_card" else None
    suggested_part = matched_card.title if matched_card and matched_card.card_type == "spare_claim" else None

    return H5AiAssistResponse(
        status="ANSWERED",
        answer=answer_text,
        source="live_llm",
        intent=intent,
        matched_card=matched_card,
        matched_fault_id=matched_fault_id,
        suggested_part=suggested_part,
        emergency_contact=config.get("emergency_contact") or None,
    )


def _parse_strict_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return val == 1
    if isinstance(val, str):
        return val.strip().lower() in ("true", "1", "yes")
    return False


async def answer_with_model_config(
    config: dict[str, Any],
    *,
    question: str,
    step_id: str | None,
    lang: LangCode,
    allow_live_llm: bool = True,
    allow_live_fn: Callable[[], bool] | None = None,
) -> H5AiAssistResponse:
    emergency = config.get("emergency_contact") or None
    if is_hazard(question):
        abort_msg = (
            "请停止操作，远离异常物品并联系厂家专业人员处理。"
            if lang == "zh"
            else "Sicherheitsstopp: Abstand halten und den offiziellen Kundendienst kontaktieren."
            if lang == "de"
            else "Safety hazard detected! Stop immediately, keep clear and contact official support."
        )
        return H5AiAssistResponse(
            status="HAZARD_ABORT",
            answer=abort_msg,
            source="rule_hazard",
            intent="hazard",
            matched_card=None,
            emergency_contact=emergency,
        )

    can_call_live = allow_live_llm and (allow_live_fn() if allow_live_fn else True)
    if can_call_live:
        live_res = await _call_live_triage_llm(config, question=question, step_id=step_id, lang=lang)
        if live_res is not None:
            return live_res

    return _rule_fallback_answer(config, question=question, step_id=step_id, lang=lang)


# =============================================================================
# Engine 1: Delivery-Side AI (Manual + Bad Reviews -> Standard Config JSON)
# =============================================================================

_ZH_TO_EN_PHRASES: list[tuple[str, str]] = [
    ("小件损坏免费直补", "Free Small-Part Replacement"),
    ("免拆整机退换指导", "No-Return Troubleshooting First"),
    ("官方质保支持", "Official Warranty Support"),
    ("开箱少件或运输小件破损，拍照生成口令即可免费补寄，免寄整机", "Missing or damaged small parts are dispatched free with a photo code — no full return"),
    ("优先提供水路自查与图文复位方案，减少不必要的拆装与退换耗时", "Step-by-step water path checks and visual resets resolve issues without repacking"),
    ("优先提供油路/电路自查与图文复位方案，减少不必要拆卸与退换耗时", "Step-by-step fuel/circuit checks and visual resets resolve issues without repacking"),
    ("机身专属二维码通道长期有效，随时查阅安装指南与售后技术支持", "Your unit QR support channel stays active for setup, care, and technical help"),
    ("拆装水路接口与更换滤芯前请务必先断电、关紧进水角阀", "Always power off and shut the cold water angle valve before servicing water joints or filters"),
    ("拆装油路/管线前请务必先断电停机待机身冷却", "Always power off and let the unit cool down before servicing fuel lines or hoses"),
    ("请务必确认电源开关已开启", "Confirm the power switch is turned ON"),
    ("请务必确认电源/水阀开关打开", "Confirm power and feed valve switches are ON"),
    ("请先关闭冷水角阀", "Close the cold water angle valve first"),
    ("关闭冷水角阀", "Shut off the cold water angle valve"),
    ("顺时针缠生料带拧紧", "Wrap PTFE tape clockwise and tighten firmly"),
    ("顺时针拧紧", "Tighten clockwise"),
    ("垂直用力插到底", "Push straight in firmly until fully seated"),
    ("垂直插到底", "Insert straight in until fully seated"),
    ("插到底并卡入", "Insert fully and snap in"),
    ("插到底", "insert fully until seated"),
    ("长按复位键3秒", "hold RESET for 3 seconds"),
    ("长按复位键", "hold the RESET button"),
    ("长按【复位】键 3 秒", "hold RESET for 3 seconds"),
    ("清零红灯", "clear the red indicator light"),
    ("清零报警灯", "clear the alert indicator"),
    ("红灯常亮", "solid red LED"),
    ("红灯快闪", "fast-blinking red LED"),
    ("红绿交替闪烁", "alternating red/green LED"),
    ("嗡嗡响不出水", "pump buzzing with no water flow"),
    ("排尽空气", "purge trapped air"),
    ("排空空气", "purge trapped air"),
    ("排空气", "air purge"),
    ("进水角阀", "cold water angle valve"),
    ("三通球阀", "3-way feed valve"),
    ("防漏卡扣", "anti-leak locking clip"),
    ("C型卡扣", "C-type locking clip"),
    ("蓝色卡扣", "blue locking clip"),
    ("复合滤芯", "composite filter cartridge"),
    ("反渗透膜", "RO membrane"),
    ("密封圈", "silicone seal ring"),
    ("生料带", "PTFE tape"),
    ("不锈钢卡箍", "stainless hose clamp"),
    ("供油软管", "fuel supply hose"),
    ("排气管", "exhaust pipe"),
    ("进水口", "water inlet port"),
    ("出水口", "water outlet port"),
    ("白色PE管", "white PE tube"),
    ("PE水管", "PE water tube"),
    ("进水管", "inlet tube"),
    ("漏水", "water leak"),
    ("渗水", "water seepage"),
    ("不出水", "no water flow"),
    ("不点火", "ignition failure"),
    ("冒白烟", "white exhaust smoke"),
    ("断电", "disconnect power"),
    ("关阀", "shut off the valve"),
    ("滤芯", "filter cartridge"),
    ("滤网", "strainer mesh"),
    ("复位", "reset"),
    ("卡扣", "locking clip"),
    ("卡箍", "hose clamp"),
    ("胶圈", "O-ring seal"),
    ("水管", "water tube"),
    ("油管", "fuel line"),
    ("油泵", "fuel pump"),
    ("三通", "3-way valve"),
    ("球阀", "shutoff valve"),
    ("角阀", "angle valve"),
    ("水泵", "water pump"),
    ("电源", "power supply"),
    ("接口", "connector"),
    ("接头", "fitting"),
    ("堵塞", "clogged"),
    ("卡死", "jammed"),
    ("报错", "error code"),
    ("异响", "abnormal noise"),
    ("红灯", "red LED"),
    ("闪烁", "blinking"),
    ("常亮", "solid"),
    ("损坏", "damaged"),
    ("破损", "damaged"),
    ("缺失", "missing"),
    ("免费补寄", "free replacement"),
    ("免费补发", "free replacement"),
    ("无需退回整机", "no whole-unit return required"),
    ("免寄整机", "no full return required"),
    ("拍照", "snap a photo"),
    ("检查", "check"),
    ("确认", "confirm"),
    ("冲洗", "flush"),
    ("清洗", "clean"),
    ("更换", "replace"),
    ("安装", "install"),
    ("拧紧", "tighten"),
    ("锁紧", "lock securely"),
    ("散热", "cool down"),
    ("通水", "turn on water"),
    ("通电", "power on"),
    ("分钟", "minutes"),
    ("秒", "seconds"),
    ("半年", "6 months"),
    ("个月", "months"),
]

_ZH_TO_EN_TERMS: list[tuple[str, str]] = _ZH_TO_EN_PHRASES


def _translate_zh_to_en_rule(zh_text: str, prefix: str = "") -> str:
    clean = re.sub(r"^[⚠️⚠❗\s]+", "", (zh_text or "")).strip()
    if not clean:
        return ""
    if re.fullmatch(r"[a-zA-Z0-9\s\-_./:()%°℃]+", clean):
        return f"{prefix}{clean}".strip()

    # Exact phrase hit
    for zh_k, en_v in _ZH_TO_EN_PHRASES:
        if clean.rstrip("。！？!.") == zh_k:
            return f"{prefix}{en_v}".strip()

    # Clause-by-clause substitution for rich readable English
    clauses = [c.strip() for c in re.split(r"[。；;\n]+", clean) if c.strip()]
    translated_clauses: list[str] = []
    for clause in clauses[:6]:
        # Remove leading step numbering like 第1步： / 1.
        clause_clean = re.sub(r"^(第\s*\d+\s*步[：:\s]*|\d+[、.)\s]+)", "", clause).strip()
        # Extract sub-phrases matched in order of appearance
        matched_spans: list[tuple[int, str]] = []
        occupied = [False] * len(clause_clean)
        for zh_k, en_v in _ZH_TO_EN_PHRASES:
            start = clause_clean.find(zh_k)
            if start != -1 and not any(occupied[start : start + len(zh_k)]):
                for pos in range(start, start + len(zh_k)):
                    occupied[pos] = True
                matched_spans.append((start, en_v))
        matched_spans.sort(key=lambda x: x[0])

        codes = ERROR_CODE_RE.findall(clause_clean)
        nums = re.findall(r"\b\d+(?:\.\d+)?\s*(?:mm|cm|min|s|V|W|KW|G|个|圈)?\b", clause_clean, flags=re.I)

        parts = [en for _, en in matched_spans]
        if parts:
            joined = ", ".join(parts)
            # Capitalize first letter
            joined = joined[0].upper() + joined[1:]
            for code in codes[:2]:
                if code not in joined:
                    joined = f"[{code}] {joined}"
            for num in nums[:2]:
                if num.strip() and num.strip() not in joined:
                    joined = f"{joined} ({num.strip()})"
            translated_clauses.append(joined)
        elif codes:
            translated_clauses.append(f"Check error {', '.join(codes)} and verify connections")

    if translated_clauses:
        result = "; ".join(translated_clauses)
        return f"{prefix}{result}".strip()

    codes = ERROR_CODE_RE.findall(clean)
    code_str = f"[{codes[0]}] " if codes else ""
    return f"{prefix}{code_str}Follow standard setup and inspect joint connection".strip()


def _rough_en_label(zh_text: str, prefix: str = "") -> str:
    return _translate_zh_to_en_rule(zh_text, prefix=prefix)


def _normalize_base64_images(images: list[str] | None, *, max_count: int = 4) -> list[str]:
    normalized: list[str] = []
    for raw in (images or [])[:max_count]:
        if not isinstance(raw, str):
            continue
        txt = raw.strip()
        if not txt:
            continue
        if "," in txt and txt.lower().startswith("data:image/"):
            txt = txt.split(",", 1)[1].strip()
        try:
            raw_bytes = base64.b64decode(txt, validate=True)
            with Image.open(io.BytesIO(raw_bytes)) as img:
                rgb = ImageOps.exif_transpose(img).convert("RGB")
                rgb.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
                buf = io.BytesIO()
                rgb.save(buf, format="JPEG", quality=84)
                normalized.append(base64.b64encode(buf.getvalue()).decode("ascii"))
        except Exception:
            continue
    return normalized


def _split_reviews(
    bad_reviews: list[str] | None,
    bad_reviews_text: str,
    reviews: list[str] | None = None,
) -> list[str]:
    merged: list[str] = []
    for item in [*(bad_reviews or []), *(reviews or [])]:
        if item and str(item).strip():
            merged.append(str(item).strip())
    if bad_reviews_text.strip():
        for part in re.split(r"[\r\n|；;]+", bad_reviews_text):
            cleaned = re.sub(r"^[\d一二三四五六七八九十]+[、.)\s]+", "", part).strip()
            if cleaned:
                merged.append(cleaned)
    deduped: list[str] = []
    seen: set[str] = set()
    for r in merged:
        if r not in seen:
            seen.add(r)
            deduped.append(r)
    return deduped


def _extract_contact_from_text(text: str) -> dict[str, str]:
    phone = ""
    email = ""
    phone_m = re.search(r"(400[-\s]?\d{3,4}[-\s]?\d{3,4}|0\d{2,3}[-\s]?\d{7,8}|1[3-9]\d{9})", text)
    if phone_m:
        phone = re.sub(r"\s+", "-", phone_m.group(1).strip())
    email_m = re.search(r"([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)", text)
    if email_m:
        email = email_m.group(1).strip()
    out: dict[str, str] = {"label": "官方售后技术专线"}
    if phone:
        out["phone"] = phone
    if email:
        out["email"] = email
    return out


def _extract_spares_from_text(
    text: str,
    *,
    short_code_prefix: str,
    template_type: Literal["water_v1", "mech_v1"],
    region_profile: Literal["cn", "global"],
) -> list[dict[str, Any]]:
    candidates: list[tuple[str, str, str, float, str, str, str, bool]] = [
        ("卡扣", "蓝色防漏C型卡扣", "Locking C-Clips", 5.0, "/cdn/part_clip.webp", "3分/2分快接通用 · 售后政策待确认", "Universal quick-fit clip · Policy pending", False),
        ("密封圈", "食品级硅胶密封圈", "Silicone Seal Ring", 4.0, "/cdn/part_clip.webp", "食品级耐压密封 · 售后政策待确认", "Food-grade seal ring · Policy pending", False),
        ("胶圈", "耐压密封胶圈", "Pressure Gasket Ring", 4.0, "/cdn/part_clip.webp", "耐压防渗胶圈 · 售后政策待确认", "Pressure gasket ring · Policy pending", False),
        ("三通", "进水三通球阀", "3-Way Feed Valve", 16.0, "/cdn/part_valve.webp", "标准4分转3分接口 · 铜质防爆", "Brass 3-way feed valve", False),
        ("球阀", "进水控制球阀", "Feed Control Valve", 15.0, "/cdn/part_valve.webp", "进水控制开关 · 含密封垫片", "Feed control shutoff valve", False),
        ("滤芯", "原厂前置复合滤芯", "OEM Pre-Filter Cartridge", 79.0, "/cdn/ro_ops_filter.webp", "建议每6个月更换 · 换芯后长按复位3秒", "Replace every 6 months · Hold RESET 3s", False),
        ("滤网", "可拆洗不锈钢滤网", "Stainless Strainer Mesh", 9.0, "/cdn/part_clamp.webp", "建议每3个月清洗 · 售后政策待确认", "Clean every 3 months · Policy pending", False),
        ("卡箍", "不锈钢紧固卡箍", "Stainless Hose Clamp", 6.0, "/cdn/part_clamp.webp", "耐高温高强度紧固 · 售后政策待确认", "Heavy-duty hose clamp · Policy pending", False),
        ("油管", "耐寒供油软管", "Cold-Resistant Fuel Line", 12.0, "/cdn/part_tube.webp", "耐-40℃防裂供油管 · 定期检查无折痕", "Cold-resistant fuel line", False),
        ("气管", "耐压硅胶导气管", "Silicone Air Hose", 10.0, "/cdn/part_tube.webp", "耐压硅胶管 · 弯折老化建议更换", "Silicone air hose", False),
        ("水管", "PE 快接水路管", "PE Quick-Fit Tube", 10.0, "/cdn/part_tube.webp", "食品级PE管 · 插入18mm锁紧", "Food-grade PE tube", False),
        ("垫片", "加厚密封垫片", "Thickened Seal Washer", 3.5, "/cdn/part_clip.webp", "通用加厚垫片 · 售后政策待确认", "Thickened seal washer · Policy pending", False),
        ("喷嘴", "可拆洗雾化/蒸汽喷嘴", "Detachable Nozzle Tip", 14.0, "/cdn/part_clamp.webp", "定期除垢清理 · 售后政策待确认", "Detachable nozzle tip · Policy pending", False),
        ("传感器", "温度/流量传感器", "Temp / Flow Sensor", 18.0, "/cdn/part_clamp.webp", "原厂精密传感组件 · 售后政策待确认", "OEM sensor module · Policy pending", False),
    ]
    found: list[dict[str, Any]] = []
    used_names: set[str] = set()
    reorder_base = None
    for idx, (kw, zh_name, en_name, cost, img_url, spec_zh, spec_en, free_claim) in enumerate(candidates, start=1):
        if kw in text and zh_name not in used_names:
            used_names.add(zh_name)
            found.append(
                {
                    "sku": f"SP-{short_code_prefix}-{idx:02d}",
                    "name_i18n": {"zh": zh_name, "en": en_name},
                    "part_cost": cost,
                    "reorder_url": reorder_base,
                    "image_url": img_url,
                    "spec_desc": {"zh": spec_zh, "en": spec_en},
                    "allow_free_claim": free_claim,
                }
            )
        if len(found) >= 4:
            break

    if not found:
        if template_type == "water_v1":
            found = [
                {
                    "sku": f"SP-{short_code_prefix}-SEAL",
                    "name_i18n": {"zh": "专用密封圈/快接卡扣备件包", "en": "Seal & Quick-Clip Kit"},
                    "part_cost": 0.0,
                    "reorder_url": reorder_base,
                    "image_url": "/cdn/part_clip.webp",
                    "spec_desc": {"zh": "待厂家核实适用规格与售后政策", "en": "Specs & support policy pending confirmation"},
                    "allow_free_claim": False,
                },
                {
                    "sku": f"SP-{short_code_prefix}-FILT",
                    "name_i18n": {"zh": "原厂替换滤芯/滤网", "en": "OEM Replacement Filter"},
                    "part_cost": 0.0,
                    "reorder_url": reorder_base,
                    "image_url": "/cdn/ro_ops_filter.webp",
                    "spec_desc": {"zh": "待厂家核实替换周期与型号", "en": "Cycle & model compatibility pending"},
                    "allow_free_claim": False,
                },
            ]
        else:
            found = [
                {
                    "sku": f"SP-{short_code_prefix}-CLAMP",
                    "name_i18n": {"zh": "原厂紧固卡箍/卡扣包", "en": "OEM Clamp & Fastener Kit"},
                    "part_cost": 0.0,
                    "reorder_url": reorder_base,
                    "image_url": "/cdn/part_clamp.webp",
                    "spec_desc": {"zh": "待厂家核实适用规格与售后政策", "en": "Specs & support policy pending confirmation"},
                    "allow_free_claim": False,
                },
                {
                    "sku": f"SP-{short_code_prefix}-SEAL",
                    "name_i18n": {"zh": "耐高温密封垫片/软管", "en": "High-Temp Seal & Hose"},
                    "part_cost": 0.0,
                    "reorder_url": reorder_base,
                    "image_url": "/cdn/part_tube.webp",
                    "spec_desc": {"zh": "待厂家核实适用规格与售后政策", "en": "Specs & support policy pending confirmation"},
                    "allow_free_claim": False,
                },
            ]
    return found


def _default_service_commitments(template_type: Literal["water_v1", "mech_v1"]) -> list[dict[str, dict[str, str]]]:
    # Never fabricate free-replacement or warranty promises without explicit merchant policy.
    return []


def _default_safety_notice(template_type: Literal["water_v1", "mech_v1"]) -> tuple[Literal["water", "mech"], dict[str, str]]:
    if template_type == "mech_v1":
        return (
            "mech",
            {
                "zh": "拆装油路/管线前请务必先断电停机待机身冷却，严禁私自拆解锂电池或改装强电电路。",
                "en": "Always power off and let the unit cool before servicing fuel lines or wiring. Never disassemble batteries or modify mains wiring.",
            },
        )
    return (
        "water",
        {
            "zh": "拆装水路接口与更换滤芯前请务必先断电、关紧进水角阀，防止带压喷水或漏电风险。",
            "en": "Always disconnect power and close the cold water valve before servicing water joints or filters.",
        },
    )


def _local_structured_parse_manual(
    *,
    model_code: str,
    product_name: str,
    template_type: Literal["water_v1", "mech_v1"],
    region_profile: Literal["cn", "global"],
    manual_text: str,
    reviews: list[str],
    images_count: int = 0,
    pass_img: str,
    fail_img: str,
    diagram_img: str,
) -> AiManualParseResponse:
    slug = re.sub(r"[^a-z0-9]", "", model_code.lower())[:8] or "akkk"
    sku_prefix = slug.upper()[:6]
    combined = f"{manual_text}\n" + "\n".join(reviews)
    spares = _extract_spares_from_text(
        combined,
        short_code_prefix=sku_prefix,
        template_type=template_type,
        region_profile=region_profile,
    )
    primary_spare = spares[0]
    consumable_spare = spares[-1]

    raw_lines = [
        re.sub(r"^[\d一二三四五六七八九十]+[、.)）:\s]+", "", ln).strip()
        for ln in re.split(r"[\r\n]+", manual_text)
        if ln.strip()
    ]
    ops_lines: list[str] = []
    fault_lines: list[str] = []
    install_lines: list[str] = []

    for ln in raw_lines:
        if HAZARD_PATTERNS.search(ln):
            continue
        if re.search(r"(换芯|滤芯|保养|清洗|除垢|复位|清零|关机|散热|收纳|日常|定期|每周|每月|半年)", ln):
            ops_lines.append(ln)
        elif ERROR_CODE_RE.search(ln) or re.search(r"(报错|故障|闪灯|排查|原因|解决|不出|漏水|熄火)", ln):
            fault_lines.append(ln)
        else:
            install_lines.append(ln)

    display_name = product_name or model_code
    default_installs = (
        [
            f"核对 {display_name} 主机与随箱PE水管、三通球阀及防漏卡扣，拆除进出水口运输堵头。",
            "关闭冷水角阀后顺时针缠生料带拧紧三通，将白色进水管垂直插到底并卡入蓝色卡扣。",
            "打开水源与龙头冲洗 3 分钟排尽内部空气，观察各接口 10 秒确认无渗漏后再通电。",
        ]
        if template_type == "water_v1"
        else [
            f"核对 {display_name} 主机与不锈钢卡箍、供油软管及排气管，拆除外包装保护塞。",
            "按接口标识接好供油管与进排气通道，不锈钢卡箍越过凸肩拧紧锁死防止松脱。",
            "首次开机先排空管路并空载试运行 2 分钟建立稳定工况，确认面板无异常闪烁。",
        ]
    )
    selected_installs = install_lines[:4]
    while len(selected_installs) < 3:
        selected_installs.append(default_installs[len(selected_installs)])
    selected_installs = selected_installs[:4]

    photo_idx = next(
        (
            i
            for i, line in enumerate(selected_installs)
            if re.search(r"(插到底|卡扣|漏水|渗水|接口|三通|油管|卡箍|密封|拧紧)", line)
        ),
        1 if len(selected_installs) >= 2 else 0,
    )

    # Pre-build fault sources so step.linked_fault_id always points to a valid fault_id
    fault_sources: list[str] = []
    for item in [*reviews, *fault_lines]:
        if item and item not in fault_sources:
            fault_sources.append(item)
    if not fault_sources:
        fault_sources = (
            [
                "新机开机嗡嗡响不出水 / 管路气堵",
                "快接接口轻微渗水 / 卡扣未压紧",
                "面板红灯闪烁 / 滤芯计数器未复位",
            ]
            if template_type == "water_v1"
            else [
                "首次点火失败 / 报错 E08 冒白烟",
                "油管接口轻微渗油 / 卡箍未锁紧",
                "关机直接拔电后报错 E04 / 过热保护",
            ]
        )

    fault_count = min(5, len(fault_sources))
    steps: list[dict[str, Any]] = []
    for idx, instr_zh in enumerate(selected_installs):
        step_id = f"{slug}_s{idx + 1}"
        title_zh = _truncate(f"第{idx + 1}步：{instr_zh.split('，')[0].split('。')[0]}", 26)
        pitfall_zh = (
            f"差评高发提醒：{reviews[idx % len(reviews)]}，请确认推进到底并锁紧。"
            if reviews
            else "务必确认接口插到底并锁紧后再通电或通水。"
        )
        step_obj: dict[str, Any] = {
            "step_id": step_id,
            "scene": "unboxing_install",
            "apply_specs": ["std_spec"],
            "title": {
                "zh": title_zh,
                "en": _rough_en_label(title_zh, f"Step {idx + 1}: "),
            },
            "instruction": {
                "zh": instr_zh,
                "en": _rough_en_label(instr_zh),
            },
            "pitfall_tip": {
                "zh": pitfall_zh,
                "en": _rough_en_label(pitfall_zh, "Note: "),
            },
            "poster_url": diagram_img,
            "estimated_mins": 2 if idx != photo_idx else 3,
            "hotspots": (
                [{"x_pct": 48.0, "y_pct": 50.0, "label": {"zh": "关键接口对齐处", "en": "Align & Lock Joint"}}]
                if idx == photo_idx
                else []
            ),
            "quick_faqs": [
                {
                    "q": {"zh": "这一步插紧/接好怎么判断？", "en": "How to confirm this step is seated?"},
                    "a": {"zh": instr_zh, "en": _rough_en_label(instr_zh)},
                }
            ],
            "linked_fault_id": f"{slug}_f{min(idx + 1, fault_count)}" if fault_count > 0 else None,
        }
        if idx == photo_idx:
            diff_zh = (
                "唯一观察点：正确=管口完全插到底且卡扣锁死；错误=管口留缝或卡扣未卡入！"
                if template_type == "water_v1"
                else "唯一观察点：正确=卡箍/接头完全越过凸肩锁死；错误=留出缝隙或歪斜！"
            )
            diff_en = "Key Check: PASS = fully seated & locked; FAIL = visible gap or missing clip!"
            step_obj["photo_check"] = {
                "enabled": True,
                "svg_mask_type": "tube_connector_horizontal",
                "pass_ref_img_url": pass_img,
                "fail_ref_img_url": fail_img,
                "difference_highlight": {"zh": diff_zh, "en": diff_en},
                "min_confidence": 0.80,
                "physical_verify_tip": {
                    "zh": "接口外观核验通过后，请试机运行 10 秒确认无渗漏/松脱。",
                    "en": "After fit check, test run 10s to confirm zero leaks.",
                },
                "check_prompt": f"Inspect {model_code} main joint photo against PASS/FAIL reference.",
            }
        steps.append(step_obj)

    # Build 1-2 daily_operation / reset cards
    ops_primary = (
        ops_lines[0]
        if ops_lines
        else (
            "定期更换滤芯/清洗滤网后，通电状态下长按【复位/冲洗】键 3 秒听到提示音即可清零报警灯。"
            if template_type == "water_v1"
            else "日常停机前先散热 2–3 分钟再断电；定期清理进气/进油滤网，按复位键 3 秒清零保养灯。"
        )
    )
    ops_step: dict[str, Any] = {
        "step_id": f"{slug}_ops_1",
        "scene": "daily_operation",
        "apply_specs": ["std_spec"],
        "title": {
            "zh": "日常操作与保养复位指引",
            "en": "Daily Operation & Care Reset",
        },
        "instruction": {
            "zh": ops_primary,
            "en": _rough_en_label(ops_primary),
        },
        "pitfall_tip": {
            "zh": "更换耗材后若面板仍闪灯，通常为未长按复位键 3 秒清零计数器。",
            "en": "Still blinking after service? Hold RESET 3s to clear timer.",
        },
        "poster_url": diagram_img,
        "estimated_mins": 3,
        "hotspots": [],
        "quick_faqs": [
            {
                "q": {"zh": "换完滤芯/保养后红灯怎么消？", "en": "How to clear red light after service?"},
                "a": {"zh": ops_primary, "en": _rough_en_label(ops_primary)},
            }
        ],
    }
    if len(ops_lines) >= 2:
        steps.append(
            {
                "step_id": f"{slug}_ops_2",
                "scene": "daily_operation",
                "apply_specs": ["std_spec"],
                "title": {
                    "zh": _truncate(f"周期维护：{ops_lines[1].split('，')[0].split('。')[0]}", 26),
                    "en": _rough_en_label(ops_lines[1], "Routine Care: "),
                },
                "instruction": {"zh": ops_lines[1], "en": _rough_en_label(ops_lines[1])},
                "pitfall_tip": {
                    "zh": "维护保养前请务必先关闭电源与相关阀门。",
                    "en": "Disconnect power and close valves before routine care.",
                },
                "poster_url": diagram_img,
                "estimated_mins": 4,
                "hotspots": [],
                "quick_faqs": [],
            }
        )
    steps.append(ops_step)

    fault_cards: list[dict[str, Any]] = []
    led_cycle = ["red_solid", "red_fast_blink_3", "red_green_alt"]
    for idx, src in enumerate(fault_sources[:5]):
        codes = ERROR_CODE_RE.findall(src.upper())
        err_code = codes[0] if codes else f"ERR-0{idx + 1}"
        if re.search(r"(漏水|渗水|渗油|滴水|胶圈|卡扣|卡箍|生料带)", src):
            pre_zh = "是否已确认接头完全推到底（约18mm）且卡扣/胶圈安装到位？"
            target_step = steps[photo_idx]["step_id"]
            spare_sku = primary_spare["sku"]
        elif re.search(r"(复位|滤芯|红灯|消灯|清零|保养)", src):
            pre_zh = "更换或清理后是否已通电长按【复位】键 3 秒听到提示音？"
            target_step = ops_step["step_id"]
            spare_sku = consumable_spare["sku"]
        else:
            pre_zh = "是否已确认电源/阀门开启，并排除新机管路内部空气未排空？"
            target_step = steps[0]["step_id"]
            spare_sku = primary_spare["sku"]

        fault_cards.append(
            {
                "fault_id": f"{slug}_f{idx + 1}",
                "error_code": err_code,
                "led_anim_type": led_cycle[idx % len(led_cycle)],
                "symptom_title": {
                    "zh": _truncate(src, 36),
                    "en": _rough_en_label(src),
                },
                "symptom_desc": {
                    "zh": "高发可自排场景，90% 无需整机退换，按下方步骤自检即可恢复",
                    "en": "Common self-fix issue — check items below before requesting replacement",
                },
                "prechecks": [
                    {
                        "q": {"zh": pre_zh, "en": _rough_en_label(pre_zh)},
                        "expected_answer": "yes",
                    },
                    {
                        "q": {"zh": "核对对应配件无断裂或缺失？", "en": "Confirmed parts are intact and not missing?"},
                        "expected_answer": "yes",
                    },
                ],
                "fix_steps_ref": [target_step],
                "fallback_spare_sku": spare_sku,
            }
        )

    unboxing_items = [
        {
            "id": f"{slug}_u1",
            "name": {"zh": f"{model_code} 主机 ×1", "en": f"{model_code} Main Unit ×1"},
            "thumb_url": "/cdn/part_host.webp",
            "spare_sku": None,
        }
    ]
    for idx, sp in enumerate(spares[:3], start=2):
        unboxing_items.append(
            {
                "id": f"{slug}_u{idx}",
                "name": sp["name_i18n"],
                "thumb_url": "/cdn/part_clip.webp" if template_type == "water_v1" else "/cdn/part_clamp.webp",
                "spare_sku": sp["sku"],
            }
        )

    langs: list[LangCode] = ["zh", "en", "de"] if region_profile == "global" else ["zh", "en"]
    content_dict = {
        "schema_version": "1.2",
        "supported_langs": langs,
        "spec_options": [
            {
                "key": "std_spec",
                "label": {"zh": "标准出厂配置", "en": "Standard Configuration"},
            }
        ],
        "unboxing_items": unboxing_items,
        "steps": steps,
        "fault_cards": fault_cards,
    }
    validated_content = GuideContentSchema.model_validate(content_dict)
    validated_spares = [SparePartItem.model_validate(sp) for sp in spares]

    safety_preset, safety_custom = _default_safety_notice(template_type)
    extracted_contact = _extract_contact_from_text(combined)
    extracted_contact.setdefault("note", safety_custom["zh"])
    commitments = [ServiceCommitmentItem.model_validate(c) for c in _default_service_commitments(template_type)]

    install_cnt = sum(1 for s in validated_content.steps if s.scene == "unboxing_install")
    ops_cnt = sum(1 for s in validated_content.steps if s.scene == "daily_operation")
    stats = {
        "install_steps": install_cnt,
        "daily_operation_steps": ops_cnt,
        "fault_cards": len(validated_content.fault_cards),
        "spares": len(validated_spares),
        "images_processed": images_count,
    }
    img_prefix = f"已结合 {images_count} 张说明书图片与文本，" if images_count > 0 else "已"

    return AiManualParseResponse(
        source="structured_fallback",
        summary=(
            f"{img_prefix}提炼 {install_cnt} 步安装指引、{ops_cnt} 步保养复位卡、"
            f"{len(validated_content.fault_cards)} 条高频假故障排查卡与 {len(validated_spares)} 项易损配件。"
        ),
        stats=stats,
        content=validated_content,
        spares=validated_spares,
        emergency_contact=extracted_contact,
        service_commitments=commitments,
        safety_notice_preset=safety_preset,
        safety_notice_custom=safety_custom,
    )


async def parse_manual_and_reviews_to_config(
    *,
    model_code: str,
    product_name: str = "",
    template_type: Literal["water_v1", "mech_v1"] = "water_v1",
    region_profile: Literal["cn", "global"] = "cn",
    manual_text: str = "",
    bad_reviews: list[str] | None = None,
    reviews: list[str] | None = None,
    bad_reviews_text: str = "",
    images: list[str] | None = None,
    pass_img: str | None = None,
    fail_img: str | None = None,
    diagram_img: str | None = None,
) -> AiManualParseResponse:
    merged_reviews = _split_reviews(bad_reviews, bad_reviews_text, reviews=reviews)
    normalized_images = _normalize_base64_images(images, max_count=6)
    if template_type == "water_v1":
        eff_pass = pass_img or "/cdn/ro_s2_pass.webp"
        eff_fail = fail_img or "/cdn/ro_s2_fail.webp"
        eff_diagram = diagram_img or "/cdn/ro_s2_diagram.webp"
    else:
        eff_pass = pass_img or "/cdn/h1_s1_pass.webp"
        eff_fail = fail_img or "/cdn/h1_s1_fail.webp"
        eff_diagram = diagram_img or "/cdn/h1_s1_diagram.webp"

    # 1. Explicit coverage tracking — never silently truncate manual text or reviews
    input_chars = len(manual_text or "")
    total_reviews = len(merged_reviews)
    llm_text_limit = 12000
    llm_review_limit = 12
    coverage: dict[str, Any] = {
        "input_chars": input_chars,
        "read_chars": input_chars,
        "unread_chars": 0,
        "truncated": False,
        "total_reviews": total_reviews,
        "read_reviews": total_reviews,
        "images_received": len(images or []),
        "images_valid": len(normalized_images),
    }
    warnings: list[str] = []

    if settings.dashscope_api_key.strip() or settings.gemini_api_key.strip():
        slug = re.sub(r"[^a-z0-9]", "", model_code.lower())[:8] or "akkk"
        system_prompt = (
            "You are a hardware after-sales knowledge architect. Convert raw product manual text, manual page photos, "
            "and e-commerce bad reviews into a strict JSON object matching AKKK config_json.\n"
            "Requirements:\n"
            "1. Output JSON ONLY with top-level keys: 'summary', 'spares', 'content', 'emergency_contact', 'service_commitments', 'safety_notice_preset', 'safety_notice_custom'.\n"
            "2. 'spares': ONLY parts explicitly grounded in input [{sku, name_i18n:{zh,en}, part_cost:float, reorder_url:null, "
            "spec_desc:{zh,en}, allow_free_claim:false}]. Never promise free replacement.\n"
            "3. 'emergency_contact': {label, phone, email, note} extracted from manual if present.\n"
            "4. 'content': {schema_version:'1.2', supported_langs:['zh','en'], spec_options:[{key:'std_spec',label:{zh:'标准配置',en:'Standard'}}], "
            "unboxing_items:[...], steps:[...], fault_cards:[...]}.\n"
            "5. NEVER fabricate steps, parts, SKUs, or free-claim commitments absent from input.\n"
            "6. NEVER output lithium battery disassembly or high-voltage mains repair steps.\n"
            f"Model code: {model_code} | Product: {product_name or model_code} | Template: {template_type} | Region: {region_profile} | ID prefix: {slug}"
        )
        sliced_text = (manual_text or "")[:llm_text_limit]
        sliced_reviews = merged_reviews[:llm_review_limit]
        user_payload = (
            f"=== RAW MANUAL ===\n{(sliced_text or '(See attached manual page images)')}\n\n"
            f"=== TOP BAD REVIEWS ===\n" + ("\n".join(f"- {r}" for r in sliced_reviews) or "- none")
        )
        parsed: dict[str, Any] | None = None
        if normalized_images:
            oai_content: list[dict[str, Any]] = [{"type": "text", "text": user_payload}]
            gemini_parts: list[dict[str, Any]] = [{"text": user_payload}]
            for b64 in normalized_images:
                oai_content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}})
                gemini_parts.append({"inline_data": {"mime_type": "image/jpeg", "data": b64}})
            parsed = await _call_openai_compat_json(
                model=settings.dashscope_vision_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": oai_content},
                ],
                timeout=24.0,
            )
            if parsed is None:
                parsed = await _call_gemini_json(
                    model=settings.gemini_vision_model,
                    system_prompt=system_prompt,
                    parts=gemini_parts,
                    timeout=24.0,
                )
        else:
            parsed = await _call_openai_compat_json(
                model=settings.dashscope_text_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_payload},
                ],
                timeout=20.0,
            )
            if parsed is None:
                parsed = await _call_gemini_json(
                    model=settings.gemini_text_model,
                    system_prompt=system_prompt,
                    parts=[{"text": user_payload}],
                    timeout=20.0,
                )
        if input_chars > llm_text_limit:
            unread = input_chars - llm_text_limit
            coverage["read_chars"] = llm_text_limit
            coverage["unread_chars"] = unread
            coverage["truncated"] = True
            warnings.append(
                f"文本共 {input_chars} 字，当前模型单次仅读取前 {llm_text_limit} 字，末尾 {unread} 字尚未解析，请分段提交核对。"
            )
        if total_reviews > llm_review_limit:
            coverage["read_reviews"] = llm_review_limit
            coverage["truncated"] = True
            warnings.append(
                f"反馈共 {total_reviews} 条，当前模型单次仅读取前 {llm_review_limit} 条，剩余 {total_reviews - llm_review_limit} 条尚未解析。"
            )
        if isinstance(parsed, dict) and isinstance(parsed.get("content"), dict):
            try:
                content_raw = parsed["content"]
                for st in content_raw.get("steps", []):
                    st.setdefault("poster_url", eff_diagram)
                    st.setdefault("apply_specs", ["std_spec"])
                    if isinstance(st.get("photo_check"), dict) and st["photo_check"].get("enabled"):
                        st["photo_check"].setdefault("pass_ref_img_url", eff_pass)
                        st["photo_check"].setdefault("fail_ref_img_url", eff_fail)
                        st["photo_check"].setdefault("check_prompt", f"Inspect {model_code} joint.")
                        st["photo_check"].setdefault(
                            "difference_highlight",
                            {"zh": "确认接头插到底且锁紧无间隙", "en": "Confirm joint fully seated & locked"},
                        )
                if region_profile == "global":
                    for sp in parsed.get("spares", []):
                        sp["reorder_url"] = None
                    for st in content_raw.get("steps", []):
                        st["consumable_reorder"] = None
                validated_content = GuideContentSchema.model_validate(content_raw)
                validated_spares = [SparePartItem.model_validate(sp) for sp in parsed.get("spares", [])]
                if validated_content.steps or validated_spares:
                    default_preset, default_custom = _default_safety_notice(template_type)
                    ec_raw = parsed.get("emergency_contact") if isinstance(parsed.get("emergency_contact"), dict) else {}
                    extracted = _extract_contact_from_text(manual_text)
                    merged_ec = {
                        "label": str(ec_raw.get("label") or extracted.get("label") or "官方售后技术专线"),
                        "phone": str(ec_raw.get("phone") or extracted.get("phone") or ""),
                        "email": str(ec_raw.get("email") or extracted.get("email") or ""),
                        "note": str(ec_raw.get("note") or default_custom["zh"]),
                    }
                    install_cnt = sum(1 for s in validated_content.steps if s.scene == "unboxing_install")
                    ops_cnt = sum(1 for s in validated_content.steps if s.scene == "daily_operation")
                    raw_commits = parsed.get("service_commitments")
                    commitments = (
                        [ServiceCommitmentItem.model_validate(c) for c in raw_commits[:3]]
                        if isinstance(raw_commits, list) and raw_commits
                        else []
                    )
                    preset = parsed.get("safety_notice_preset")
                    eff_preset: Any = preset if preset in ("water", "mech", "general", "custom") else default_preset
                    raw_custom = parsed.get("safety_notice_custom") if isinstance(parsed.get("safety_notice_custom"), dict) else default_custom
                    base_summary = str(
                        parsed.get("summary")
                        or f"AI 已提炼 {install_cnt} 步安装指引、{ops_cnt} 步保养复位卡、{len(validated_content.fault_cards)} 条排查卡与 {len(validated_spares)} 项配件。"
                    )
                    if warnings:
                        base_summary = f"⚠️ {'；'.join(warnings)} | {base_summary}"
                    return AiManualParseResponse(
                        source="live_llm",
                        summary=base_summary,
                        stats={
                            "install_steps": install_cnt,
                            "daily_operation_steps": ops_cnt,
                            "fault_cards": len(validated_content.fault_cards),
                            "spares": len(validated_spares),
                            "images_processed": len(normalized_images),
                        },
                        coverage=coverage,
                        warnings=warnings,
                        content=validated_content,
                        spares=validated_spares,
                        emergency_contact=merged_ec,
                        service_commitments=commitments,
                        safety_notice_preset=eff_preset,
                        safety_notice_custom={"zh": str(raw_custom.get("zh") or default_custom["zh"]), "en": str(raw_custom.get("en") or default_custom["en"])},
                    )
            except Exception:
                warnings.append("模型返回结构未通过校验，已回退到本地结构化解析（仅保留可核实范围）。")

    if not manual_text.strip() and not merged_reviews and normalized_images:
        warnings.append("当前未启用在线视觉识别或识别无结果，仅接收图片但未读取图中文字，请补充文字说明或人工录入。")
        empty_content = GuideContentSchema(
            schema_version="1.2",
            supported_langs=["zh", "en", "de"] if region_profile == "global" else ["zh", "en"],
            spec_options=[],
            unboxing_items=[],
            steps=[],
            fault_cards=[],
        )
        return AiManualParseResponse(
            source="structured_fallback",
            summary=f"已接收 {len(normalized_images)} 张图片，但当前离线环境未解析图片正文，未生成任何虚构步骤或配件。",
            stats={
                "install_steps": 0,
                "daily_operation_steps": 0,
                "fault_cards": 0,
                "spares": 0,
                "images_processed": len(normalized_images),
            },
            coverage={
                **coverage,
                "read_chars": 0,
                "unread_chars": 0,
                "truncated": False,
            },
            warnings=warnings,
            content=empty_content,
            spares=[],
            emergency_contact={},
            service_commitments=[],
            safety_notice_preset="mech" if template_type == "mech_v1" else "water",
            safety_notice_custom={},
        )

    fallback = _local_structured_parse_manual(
        model_code=model_code,
        product_name=product_name,
        template_type=template_type,
        region_profile=region_profile,
        manual_text=manual_text,
        reviews=merged_reviews,
        images_count=len(normalized_images),
        pass_img=eff_pass,
        fail_img=eff_fail,
        diagram_img=eff_diagram,
    )
    fallback.coverage = {
        "input_chars": input_chars,
        "read_chars": input_chars,
        "unread_chars": 0,
        "truncated": False,
        "total_reviews": total_reviews,
        "read_reviews": total_reviews,
        "images_received": len(images or []),
        "images_valid": len(normalized_images),
    }
    if warnings:
        fallback.warnings = warnings
        fallback.summary = f"⚠️ {'；'.join(warnings)} | {fallback.summary}"
    return fallback


# =============================================================================
# Engine 3: Spare-Part Photo Visual Pre-Audit AI
# =============================================================================


def _resolve_local_image_path(photo_url: str) -> Path | None:
    clean = photo_url.split("?")[0].strip()
    if clean.startswith("/uploads/"):
        candidate = (UPLOAD_DIR / Path(clean).name).resolve()
        if candidate.is_relative_to(UPLOAD_DIR.resolve()) and candidate.is_file():
            return candidate
    elif clean.startswith("/cdn/"):
        rel = clean[len("/cdn/") :].lstrip("/")
        candidate = (GENERATED_CDN_DIR / rel).resolve()
        if candidate.is_relative_to(GENERATED_CDN_DIR.resolve()) and candidate.is_file():
            return candidate
    return None


def _local_pixel_audit(img: Image.Image) -> dict[str, Any]:
    w, h = img.size
    if w < 64 or h < 64:
        return {"ok": False, "reason": "TOO_SMALL", "mean_luma": 0.0, "std_luma": 0.0, "edge_mean": 0.0}

    probe = ImageOps.exif_transpose(img).convert("L")
    probe.thumbnail((256, 256), Image.Resampling.BILINEAR)
    stat = ImageStat.Stat(probe)
    mean_luma = float(stat.mean[0])
    std_luma = float(stat.stddev[0])

    edges = probe.filter(ImageFilter.FIND_EDGES)
    pw, ph = edges.size
    if pw > 6 and ph > 6:
        edges = edges.crop((2, 2, pw - 2, ph - 2))
    edge_mean = float(ImageStat.Stat(edges).mean[0])

    if mean_luma < 22.0:
        return {"ok": False, "reason": "TOO_DARK", "mean_luma": mean_luma, "std_luma": std_luma, "edge_mean": edge_mean}
    if mean_luma > 246.0 and std_luma < 5.0:
        return {"ok": False, "reason": "OVEREXPOSED", "mean_luma": mean_luma, "std_luma": std_luma, "edge_mean": edge_mean}
    if edge_mean < 1.5 or (edge_mean < 2.5 and std_luma < 10.0):
        return {"ok": False, "reason": "TOO_BLURRY", "mean_luma": mean_luma, "std_luma": std_luma, "edge_mean": edge_mean}

    return {"ok": True, "reason": "OK", "mean_luma": mean_luma, "std_luma": std_luma, "edge_mean": edge_mean}


def _reject_message(reason: str, lang: LangCode) -> str:
    messages: dict[str, dict[str, str]] = {
        "TOO_SMALL": {
            "zh": "图片分辨率过低，无法辨认配件细节，请重新拍摄清晰近照。",
            "en": "Image resolution is too low. Please upload a clearer close-up photo.",
            "de": "Bildauflösung ist zu niedrig. Bitte laden Sie ein klares Nahaufnahme-Foto hoch.",
        },
        "TOO_DARK": {
            "zh": "照片过暗或呈全黑画面，无法看清配件情况，请开启照明或闪光灯后重新拍摄。",
            "en": "Photo is too dark or pitch black. Please turn on flash/lighting and retake.",
            "de": "Foto ist zu dunkel oder schwarz. Bitte Blitz einschalten und neu aufnehmen.",
        },
        "OVEREXPOSED": {
            "zh": "照片严重过曝或为空白画面，无法辨认配件，请调整角度后重拍。",
            "en": "Photo is blank or severely overexposed. Please adjust lighting and retake.",
            "de": "Foto ist überbelichtet oder leer. Bitte neu aufnehmen.",
        },
        "TOO_BLURRY": {
            "zh": "照片严重模糊或无有效硬件细节，请拿稳手机对焦损坏/缺件部位后重拍。",
            "en": "Photo is too blurry or lacks hardware detail. Hold steady and focus on the part.",
            "de": "Foto ist zu unscharf. Bitte Kamera ruhig halten und auf das Bauteil fokussieren.",
        },
    }
    bucket = messages.get(reason, messages["TOO_BLURRY"])
    return bucket.get(lang) or bucket["en"]


async def _call_live_vision_audit(
    img: Image.Image,
    *,
    model_code: str,
    product_name: str,
    part_name: str,
    fault_trace: str | None,
    lang: LangCode = "zh",
) -> dict[str, Any] | None:
    if not (settings.dashscope_api_key.strip() or settings.gemini_api_key.strip()):
        return None

    rgb = ImageOps.exif_transpose(img).convert("RGB")
    rgb.thumbnail((768, 768), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    rgb.save(buf, format="JPEG", quality=82)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    prompt = (
        "You are an after-sales visual pre-auditor for hardware spare-part claims.\n"
        f"Product: {product_name} ({model_code}) | Claimed part: {part_name} | Trace: {fault_trace or 'none'}.\n"
        f"Target buyer language for reject_reason: {lang}\n"
        "Inspect the buyer's uploaded photo and return JSON ONLY:\n"
        f'{{"is_valid_hardware_photo": true|false, "reject_reason": "empty if valid, else concise {lang} reason asking to retake", '
        '"audit_note": "one concise objective Chinese line starting with AI初审： summarizing what hardware/part is visible and whether it matches the claim"}.\n'
        "Reject (is_valid_hardware_photo=false) ONLY if the photo is pitch black, blank, severely blurry, or clearly unrelated "
        "(e.g. selfie, pet, landscape, screenshot, blank wall with zero hardware/packaging)."
    )

    parsed = await _call_openai_compat_json(
        model=settings.dashscope_vision_model,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                ],
            }
        ],
        timeout=12.0,
    )
    if parsed is None:
        parsed = await _call_gemini_json(
            model=settings.gemini_vision_model,
            system_prompt="Return strict JSON for hardware spare-part photo audit.",
            parts=[
                {"text": prompt},
                {"inline_data": {"mime_type": "image/jpeg", "data": b64}},
            ],
            timeout=12.0,
        )
    if not isinstance(parsed, dict) or "is_valid_hardware_photo" not in parsed:
        return None

    if not _parse_strict_bool(parsed.get("is_valid_hardware_photo")):
        fallback_reject = (
            "AI 视觉预审未识别到有效机器/配件画面，请对准主机或配件细节重新拍摄后提交。"
            if lang == "zh"
            else "Kein gültiges Geräte-/Ersatzteilfoto erkannt. Bitte Teil klar fokussieren und erneut aufnehmen."
            if lang == "de"
            else "No valid unit or hardware part was detected. Please focus on the part and retake."
        )
        return {
            "approved": False,
            "reject_reason": str(parsed.get("reject_reason") or fallback_reject).strip(),
            "ai_audit_note": None,
            "source": "live_vlm",
        }

    note = str(parsed.get("audit_note") or "").strip()
    if note and not note.startswith("AI初审"):
        note = f"AI初审：{note}"
    return {
        "approved": True,
        "reject_reason": "",
        "ai_audit_note": _truncate(note or f"AI初审：画面可见设备/配件实拍，与申请配件【{part_name}】基本吻合", 110),
        "source": "live_vlm",
    }


async def audit_claim_photo(
    photo_url: str,
    *,
    model_code: str,
    product_name: str,
    part_name: str,
    fault_trace: str | None = None,
    lang: LangCode = "zh",
    allow_live_vlm: bool = True,
    allow_live_fn: Callable[[], bool] | None = None,
) -> dict[str, Any]:
    local_path = _resolve_local_image_path(photo_url)
    if local_path is None:
        return {
            "approved": True,
            "reject_reason": "",
            "ai_audit_note": f"AI初审：已登记现场图片地址，待核配件【{part_name}】，请客服打开原图核实",
            "source": "local_vision_fallback",
        }

    try:
        with Image.open(local_path) as img:
            pixel_check = _local_pixel_audit(img)
            if not pixel_check["ok"]:
                return {
                    "approved": False,
                    "reject_reason": _reject_message(pixel_check["reason"], lang),
                    "ai_audit_note": None,
                    "source": "local_vision_gate",
                }

            can_call_live = allow_live_vlm and (allow_live_fn() if allow_live_fn else True)
            if can_call_live:
                vlm_res = await _call_live_vision_audit(
                    img,
                    model_code=model_code,
                    product_name=product_name,
                    part_name=part_name,
                    fault_trace=fault_trace,
                    lang=lang,
                )
                if vlm_res is not None:
                    return vlm_res
    except Exception:
        return {
            "approved": False,
            "reject_reason": _reject_message("TOO_BLURRY", lang),
            "ai_audit_note": None,
            "source": "local_vision_gate",
        }

    sharp_enough = pixel_check["edge_mean"] >= 5.0 and 38.0 <= pixel_check["mean_luma"] <= 225.0
    note = (
        f"AI初审：画面清晰、光线正常，已附{model_code}实拍图待核【{part_name}】"
        if sharp_enough
        else f"AI初审：画面基本可辨（清晰度或光线略偏弱），待核【{part_name}】，建议客服放大复核"
    )
    return {
        "approved": True,
        "reject_reason": "",
        "ai_audit_note": note,
        "source": "local_vision_fallback",
    }


def _find_step_by_id(config: dict[str, Any], step_id: str, *, include_draft: bool = False) -> dict[str, Any] | None:
    target = step_id.strip()
    if not target:
        return None
    buckets = ("content", "draft_content") if include_draft else ("content",)
    for batch in config.get("batches", []):
        if not include_draft and not bool(batch.get("is_active", True)):
            continue
        for bucket_key in buckets:
            bucket = batch.get(bucket_key) or {}
            for st in bucket.get("steps", []):
                if str(st.get("step_id") or "").strip() == target:
                    return st
    return None


def _step_inspect_quality_msg(reason: str, lang: LangCode) -> str:
    messages: dict[str, dict[str, str]] = {
        "TOO_SMALL": {
            "zh": "图片分辨率过低，看不清接口细节，请靠近对准接口重拍。",
            "en": "Resolution is too low to inspect the connector. Move closer and retake.",
            "de": "Auflösung zu niedrig. Bitte näher herangehen und neu aufnehmen.",
        },
        "TOO_DARK": {
            "zh": "柜内光线过暗，无法看清接口卡扣是否插到底！请打开手机闪光灯或借手电筒补光后重拍。",
            "en": "Cabinet lighting is too dark to inspect the joint. Turn on your phone camera flash and retake.",
            "de": "Zu dunkel im Schrank. Bitte Blitzlicht einschalten und Anschluss erneut fotografieren.",
        },
        "OVEREXPOSED": {
            "zh": "画面过曝反光，看不清接头轮廓，请避开直射反光后重拍。",
            "en": "Photo is overexposed with glare. Adjust angle and retake.",
            "de": "Bild überbelichtet. Winkel leicht ändern und neu fotografieren.",
        },
        "TOO_BLURRY": {
            "zh": "照片模糊失焦，请拿稳手机对准接头卡扣细节重拍一张。",
            "en": "Photo is blurry. Hold steady, focus on the connector joint, and retake.",
            "de": "Foto unscharf. Bitte ruhig halten, auf den Anschluss fokussieren und neu aufnehmen.",
        },
    }
    bucket = messages.get(reason, messages["TOO_BLURRY"])
    return bucket.get(lang) or bucket["en"]


async def _call_live_step_inspect_vlm(
    img: Image.Image,
    *,
    model_code: str,
    step_title: str,
    check_prompt: str,
    difference_highlight: str,
    spares_catalog: list[dict[str, str]],
    lang: LangCode,
) -> dict[str, Any] | None:
    if not (settings.dashscope_api_key.strip() or settings.gemini_api_key.strip()):
        return None

    rgb = ImageOps.exif_transpose(img).convert("RGB")
    rgb.thumbnail((768, 768), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    rgb.save(buf, format="JPEG", quality=82)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    prompt = (
        "You are an after-sales hardware installation visual quality inspector.\n"
        f"Product model: {model_code} | Step: {step_title}\n"
        f"Inspection rule (check_prompt): {check_prompt or 'Verify the hardware connector/clip is seated completely without gaps.'}\n"
        f"Key observation anchor: {difference_highlight or 'No gap at joint; locking clip properly engaged.'}\n"
        f"Available spare SKUs: {json.dumps(spares_catalog, ensure_ascii=False)}\n"
        "Return STRICT JSON ONLY:\n"
        '{"verdict": "PASS|FAIL_RETRY|PART_DEFECT|UNCERTAIN", '
        '"confidence": 0.0_to_1.0, '
        '"key_part_visible": true_or_false, '
        '"reason": "1 concise sentence in target language explaining what is visible", '
        '"matched_spare_sku": "exact SKU from list or null"}\n'
        "Rules:\n"
        "- If the target connector/clip is blocked, cut off, out of focus, or uncertain, set key_part_visible=false or verdict='UNCERTAIN'. NEVER guess PASS.\n"
        "- Use PASS only when clearly seated and locked with high certainty.\n"
        "- Use FAIL_RETRY when installed crooked, half-inserted, or missing clip that user can re-seat.\n"
        "- Use PART_DEFECT only when the connector/clip/housing is physically cracked, broken, or missing and needs replacement.\n"
        f"Target language for reason: {lang}"
    )

    parsed = await _call_openai_compat_json(
        model=settings.dashscope_vision_model,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                ],
            }
        ],
        timeout=12.0,
    )
    if parsed is None:
        parsed = await _call_gemini_json(
            model=settings.gemini_vision_model,
            system_prompt="Return strict JSON for hardware step connector visual inspection.",
            parts=[
                {"text": prompt},
                {"inline_data": {"mime_type": "image/jpeg", "data": b64}},
            ],
            timeout=12.0,
        )
    if not isinstance(parsed, dict) or "verdict" not in parsed:
        return None
    return parsed


def _manual_evidence_fallback(
    *,
    lang: LangCode,
    difference_highlight: str | None,
    physical_verify_tip: str | None,
    pass_ref_img_url: str | None,
    fail_ref_img_url: str | None,
) -> H5StepInspectResponse:
    reason = (
        "已切换为微距标图人工对照模式：请点击对比下方「官方正确标准样」并完成 10 秒防漏确认。"
        if lang == "zh"
        else "Manueller Referenz-Abgleich aktiviert: Bitte Foto mit dem Referenzbild vergleichen und Dichtheit prüfen."
        if lang == "de"
        else "Switched to macro reference comparison: compare your photo with the official PASS sample and complete the check below."
    )
    return H5StepInspectResponse(
        verdict="MANUAL_EVIDENCE",
        confidence=0.0,
        key_part_visible=True,
        reason=reason,
        matched_spare_sku=None,
        source="manual_fallback",
        quality_flag="OK",
        difference_highlight=difference_highlight,
        physical_verify_tip=physical_verify_tip,
        pass_ref_img_url=pass_ref_img_url,
        fail_ref_img_url=fail_ref_img_url,
    )


async def inspect_step_photo(
    config: dict[str, Any],
    *,
    model_code: str,
    step_id: str,
    photo_url: str,
    lang: LangCode = "zh",
    allow_live_vlm: bool = True,
    allow_live_fn: Callable[[], bool] | None = None,
    include_draft: bool = False,
) -> H5StepInspectResponse:
    step = _find_step_by_id(config, step_id, include_draft=include_draft) or {}
    photo_check = step.get("photo_check") or {}
    step_title = _pick_i18n(step.get("title"), lang) or step_id
    diff_highlight = _pick_i18n(photo_check.get("difference_highlight"), lang) or None
    phys_tip = _pick_i18n(photo_check.get("physical_verify_tip"), lang) or None
    pass_ref = str(photo_check.get("pass_ref_img_url") or "").strip() or None
    fail_ref = str(photo_check.get("fail_ref_img_url") or "").strip() or None
    check_prompt = str(photo_check.get("check_prompt") or "").strip()

    try:
        min_conf = max(0.80, min(0.99, float(photo_check.get("min_confidence") or 0.80)))
    except (TypeError, ValueError):
        min_conf = 0.80

    local_path = _resolve_local_image_path(photo_url)
    if local_path is None:
        return _manual_evidence_fallback(
            lang=lang,
            difference_highlight=diff_highlight,
            physical_verify_tip=phys_tip,
            pass_ref_img_url=pass_ref,
            fail_ref_img_url=fail_ref,
        )

    spares_catalog = [
        {"sku": str(sp.get("sku") or ""), "name": _pick_i18n(sp.get("name_i18n"), lang) or str(sp.get("sku") or "")}
        for sp in (config.get("spares") or [])
        if isinstance(sp, dict) and sp.get("sku")
    ]
    valid_skus = {item["sku"] for item in spares_catalog}

    try:
        with Image.open(local_path) as img:
            pixel_check = _local_pixel_audit(img)
            q_flag: Any = "OK"
            if not pixel_check["ok"]:
                q_flag = pixel_check["reason"]
            elif float(pixel_check.get("mean_luma", 0.0)) < 32.0:
                q_flag = "TOO_DARK"

            if q_flag != "OK":
                return H5StepInspectResponse(
                    verdict="UNCERTAIN",
                    confidence=0.0,
                    key_part_visible=False,
                    reason=_step_inspect_quality_msg(str(q_flag), lang),
                    matched_spare_sku=None,
                    source="local_vision_gate",
                    quality_flag=q_flag,
                    difference_highlight=diff_highlight,
                    physical_verify_tip=phys_tip,
                    pass_ref_img_url=pass_ref,
                    fail_ref_img_url=fail_ref,
                )

            can_call_live = allow_live_vlm and (allow_live_fn() if allow_live_fn else True)
            if can_call_live:
                vlm_res = await _call_live_step_inspect_vlm(
                    img,
                    model_code=model_code,
                    step_title=step_title,
                    check_prompt=check_prompt,
                    difference_highlight=diff_highlight or "",
                    spares_catalog=spares_catalog,
                    lang=lang,
                )
                if isinstance(vlm_res, dict):
                    raw_verdict = str(vlm_res.get("verdict") or "UNCERTAIN").strip().upper()
                    try:
                        conf = round(max(0.0, min(1.0, float(vlm_res.get("confidence") or 0.0))), 2)
                    except (TypeError, ValueError):
                        conf = 0.0
                    key_visible = _parse_strict_bool(vlm_res.get("key_part_visible", False))
                    raw_sku = vlm_res.get("matched_spare_sku")
                    matched_sku = str(raw_sku).strip() if isinstance(raw_sku, str) and str(raw_sku).strip() in valid_skus else None
                    raw_reason = str(vlm_res.get("reason") or "").strip()

                    allowed_vlm: tuple[InspectVerdict, ...] = ("PASS", "FAIL_RETRY", "PART_DEFECT", "UNCERTAIN")
                    if raw_verdict not in allowed_vlm or not key_visible or conf < min_conf:
                        guard_reason = (
                            raw_reason
                            if raw_reason and raw_verdict == "UNCERTAIN"
                            else (
                                "未能清晰拍到关键接口或判断把握度不足（<80%），请靠近接口开灯重拍，或对照下方标准样图确认。"
                                if lang == "zh"
                                else "Anschluss nicht eindeutig erkennbar (<80% Sicherheit). Bitte näher und heller neu aufnehmen."
                                if lang == "de"
                                else "Key connector is not clearly visible or confidence is below 80%. Please retake closer with lighting or compare below."
                            )
                        )
                        return H5StepInspectResponse(
                            verdict="UNCERTAIN",
                            confidence=conf,
                            key_part_visible=key_visible,
                            reason=_truncate(guard_reason, 120),
                            matched_spare_sku=matched_sku,
                            source="live_vlm",
                            quality_flag="OK",
                            difference_highlight=diff_highlight,
                            physical_verify_tip=phys_tip,
                            pass_ref_img_url=pass_ref,
                            fail_ref_img_url=fail_ref,
                        )

                    default_reasons = {
                        "PASS": (
                            "AI 核验接口已插到位并锁紧，请继续完成下方防漏确认。"
                            if lang == "zh"
                            else "Anschluss sitzt fest und korrekt. Bitte Dichtheitsprüfung unten abschließen."
                            if lang == "de"
                            else "Connector looks properly seated and locked. Complete the quick leak check below."
                        ),
                        "FAIL_RETRY": (
                            "接口似乎未完全插到底或卡扣未卡紧，请参考正确示例重新插紧后再拍。"
                            if lang == "zh"
                            else "Anschluss sitzt nicht vollständig oder Verriegelung locker. Bitte fest eindrücken und neu prüfen."
                            if lang == "de"
                            else "Connector appears loose or not fully seated. Re-seat firmly and retake."
                        ),
                        "PART_DEFECT": (
                            "检测到配件可能存在缺损或变形，建议直接点击下方申请免费补件。"
                            if lang == "zh"
                            else "Möglicher Defekt oder fehlendes Teil erkannt. Bitte unten kostenlosen Ersatz anfordern."
                            if lang == "de"
                            else "Possible part defect or missing clip detected. Request a free spare code below."
                        ),
                        "UNCERTAIN": (
                            "画面关键部位不够清晰，请靠近补光重拍或人工对照标准样图。"
                            if lang == "zh"
                            else "Anschlussdetail unklar. Bitte näher und heller aufnehmen oder manuell vergleichen."
                            if lang == "de"
                            else "Connector detail unclear. Retake with better lighting or compare manually."
                        ),
                    }
                    return H5StepInspectResponse(
                        verdict=raw_verdict,  # type: ignore[arg-type]
                        confidence=conf,
                        key_part_visible=True,
                        reason=_truncate(raw_reason or default_reasons[raw_verdict], 120),
                        matched_spare_sku=matched_sku,
                        source="live_vlm",
                        quality_flag="OK",
                        difference_highlight=diff_highlight,
                        physical_verify_tip=phys_tip,
                        pass_ref_img_url=pass_ref,
                        fail_ref_img_url=fail_ref,
                    )
    except Exception:
        return H5StepInspectResponse(
            verdict="UNCERTAIN",
            confidence=0.0,
            key_part_visible=False,
            reason=_step_inspect_quality_msg("TOO_BLURRY", lang),
            matched_spare_sku=None,
            source="local_vision_gate",
            quality_flag="TOO_BLURRY",
            difference_highlight=diff_highlight,
            physical_verify_tip=phys_tip,
            pass_ref_img_url=pass_ref,
            fail_ref_img_url=fail_ref,
        )

    return _manual_evidence_fallback(
        lang=lang,
        difference_highlight=diff_highlight,
        physical_verify_tip=phys_tip,
        pass_ref_img_url=pass_ref,
        fail_ref_img_url=fail_ref,
    )


# =============================================================================
# Engine 4A: Inline Content Simplifier & Overseas English Translator
# =============================================================================

_CHAT_PREAMBLE_RE = re.compile(
    r"^(?:好的[，,。！!\s]*|当然[，,。！!\s]*|以下是[^：\n]*[：:\s]*|这是[^：\n]*[：:\s]*|润色后的结果[：:\s]*)",
    re.I,
)


def _strip_chat_preamble(text: str) -> str:
    return _CHAT_PREAMBLE_RE.sub("", text.strip()).strip()


def _compact_action_title(raw: str, *, max_chars: int = 15) -> str:
    txt = _strip_chat_preamble(raw)
    txt = re.sub(r"^(第\s*\d+\s*步[：:\s]*|Step\s*\d+[：:\s]*)", "", txt, flags=re.I)
    txt = re.sub(r"^(请先|请务必|用户需|本步骤需要|需要您|建议您|关于)", "", txt)
    txt = re.sub(r"(的相关操作说明|的操作步骤|的规范指引|操作指南|说明)$", "", txt)
    txt = re.sub(r"[。！？!]+$", "", txt).strip()
    if len(txt) <= max_chars:
        return txt or "核对并锁紧接口"
    # Prefer cutting at natural delimiter before max_chars
    for sep in ("，", ",", "、", "：", ":", "并", "后"):
        idx = txt.find(sep)
        if 3 <= idx <= max_chars:
            return txt[:idx].strip()
    return txt[:max_chars].strip()


def _simplify_instruction_zh(raw: str) -> str:
    txt = _strip_chat_preamble(raw)
    txt = re.sub(r"(请务必注意|用户应当|消费者需|请严格按照以下规范执行|敬请知悉|特此说明)[，,：:\s]*", "", txt)
    txt = re.sub(r"在进行(.{2,10})操作之前", r"\1前", txt)
    txt = re.sub(r"需确保(.{2,16})处于(.{2,8})状态", r"确认\1已\2", txt)
    clauses = [
        c.strip(" ，,。")
        for c in re.split(r"[。；;\n]+|(?:，然后|，随后|，接着|，再)", txt)
        if c.strip(" ，,。")
    ]
    if not clauses:
        return txt.strip()
    if len(clauses) == 1:
        return clauses[0] + "。"
    return "\n".join(f"{i}. {c}" for i, c in enumerate(clauses[:4], start=1))


def _simplify_pitfall_zh(raw: str, *, context_text: str, template_type: Literal["water_v1", "mech_v1"]) -> str:
    txt = _strip_chat_preamble(raw)
    txt = re.sub(r"^[⚠️⚠❗!\s]+", "", txt).strip()
    txt = re.sub(r"^(温馨提示|注意事项|特别提醒|避坑提醒)[：:\s]*", "", txt).strip()
    if not txt:
        if re.search(r"(插|管|卡扣|接口|漏)", context_text):
            return "接口务必垂直插到底并扣紧卡扣，未到位易漏水。"
        if re.search(r"(复位|滤芯|红灯)", context_text):
            return "换芯后务必通电长按复位键3秒，否则红灯不会消除。"
        return (
            "拆装管路前务必先断电停机待冷却，严禁强行拉扯。"
            if template_type == "mech_v1"
            else "操作水路接口前请先断电并关紧冷水角阀，防止带压喷水。"
        )
    first_sent = re.split(r"[。；;\n]", txt)[0].strip()
    return _truncate(first_sent, 38)


def _apply_polish_field(val: Any, fn: Any) -> Any:
    if isinstance(val, dict):
        out = dict(val)
        src = str(out.get("zh") or out.get("en") or "").strip()
        if src:
            out["zh"] = fn(src)
        return out
    if isinstance(val, str):
        return fn(val)
    return val


def _apply_translate_field(val: Any, template_type: Literal["water_v1", "mech_v1"]) -> Any:
    if isinstance(val, dict):
        out = dict(val)
        src = str(out.get("zh") or out.get("en") or "").strip()
        if src:
            out["en"] = _translate_zh_to_en_rule(src)
        return out
    if isinstance(val, str):
        return _translate_zh_to_en_rule(val)
    return val


def _local_polish_content(
    *,
    mode: Literal["simplify", "translate_en"],
    target_type: Literal["step", "fault", "service_guarantees"],
    template_type: Literal["water_v1", "mech_v1"],
    payload: dict[str, Any],
) -> dict[str, Any]:
    out = copy.deepcopy(payload)
    if mode == "translate_en":
        if target_type == "step":
            for k in ("title", "instruction", "pitfall_tip"):
                if k in out:
                    out[k] = _apply_translate_field(out[k], template_type)
            if isinstance(out.get("quick_faqs"), list):
                for fq in out["quick_faqs"]:
                    if isinstance(fq, dict):
                        if "q" in fq:
                            fq["q"] = _apply_translate_field(fq["q"], template_type)
                        if "a" in fq:
                            fq["a"] = _apply_translate_field(fq["a"], template_type)
        elif target_type == "fault":
            for k in ("symptom_title", "symptom_desc", "led_status_desc"):
                if k in out:
                    out[k] = _apply_translate_field(out[k], template_type)
            if isinstance(out.get("prechecks"), list):
                out["prechecks"] = [
                    {**pq, "q": _apply_translate_field(pq["q"], template_type)}
                    if isinstance(pq, dict) and "q" in pq
                    else _apply_translate_field(pq, template_type)
                    for pq in out["prechecks"]
                ]
        else:
            list_key = next((k for k in ("service_commitments", "commitments", "items") if isinstance(out.get(k), list)), None)
            if list_key:
                for item in out[list_key]:
                    if isinstance(item, dict):
                        for k in ("title", "desc"):
                            if k in item:
                                item[k] = _apply_translate_field(item[k], template_type)
            else:
                for k, v in list(out.items()):
                    if isinstance(v, (str, dict)):
                        out[k] = _apply_translate_field(v, template_type)
        return out

    # simplify mode
    if target_type == "step":
        ctx_parts: list[str] = []
        for k in ("title", "instruction", "pitfall_tip"):
            v = out.get(k)
            ctx_parts.append(str(v.get("zh") or v.get("en") or "") if isinstance(v, dict) else str(v or ""))
        ctx_blob = " ".join(ctx_parts)
        if "title" in out:
            out["title"] = _apply_polish_field(out["title"], lambda s: _compact_action_title(s, max_chars=15))
        if "instruction" in out:
            out["instruction"] = _apply_polish_field(out["instruction"], _simplify_instruction_zh)
        if "pitfall_tip" in out:
            out["pitfall_tip"] = _apply_polish_field(
                out["pitfall_tip"],
                lambda s: _simplify_pitfall_zh(s, context_text=ctx_blob, template_type=template_type),
            )
        return out

    if target_type == "fault":
        if "symptom_title" in out:
            out["symptom_title"] = _apply_polish_field(
                out["symptom_title"],
                lambda s: _compact_action_title(s, max_chars=16),
            )
        if "symptom_desc" in out:
            out["symptom_desc"] = _apply_polish_field(
                out["symptom_desc"],
                lambda s: _truncate(_simplify_instruction_zh(s).replace("\n", " "), 52),
            )
        if isinstance(out.get("prechecks"), list):
            new_pre: list[Any] = []
            for pq in out["prechecks"]:
                if isinstance(pq, dict) and "q" in pq:
                    pq_copy = dict(pq)
                    pq_copy["q"] = _apply_polish_field(
                        pq_copy["q"],
                        lambda s: _truncate(re.sub(r"^[⚠️\s]+", "", _strip_chat_preamble(s)), 32),
                    )
                    new_pre.append(pq_copy)
                elif isinstance(pq, str):
                    new_pre.append(_truncate(_strip_chat_preamble(pq), 32))
                else:
                    new_pre.append(pq)
            out["prechecks"] = new_pre
        return out

    # service_guarantees
    list_key = next((k for k in ("service_commitments", "commitments", "items") if isinstance(out.get(k), list)), None)
    if list_key:
        for item in out[list_key]:
            if isinstance(item, dict):
                if "title" in item:
                    item["title"] = _apply_polish_field(item["title"], lambda s: _compact_action_title(s, max_chars=12))
                if "desc" in item:
                    item["desc"] = _apply_polish_field(item["desc"], lambda s: _truncate(_strip_chat_preamble(s), 44))
    else:
        for k, v in list(out.items()):
            if "title" in k.lower():
                out[k] = _apply_polish_field(v, lambda s: _compact_action_title(s, max_chars=12))
            elif isinstance(v, (str, dict)):
                out[k] = _apply_polish_field(v, lambda s: _truncate(_strip_chat_preamble(s), 44))
    return out


async def polish_merchant_content(
    *,
    mode: Literal["simplify", "translate_en"],
    target_type: Literal["step", "fault", "service_guarantees"],
    template_type: Literal["water_v1", "mech_v1"] = "water_v1",
    payload: dict[str, Any],
) -> AiPolishContentResponse:
    if settings.dashscope_api_key.strip() or settings.gemini_api_key.strip():
        if mode == "simplify":
            goal = (
                "Rewrite engineering/verbose hardware text into ultra-clear plain buyer Chinese.\n"
                "Rules:\n"
                "1. Return ONLY a valid JSON object keeping the EXACT same keys and nesting shape as input payload.\n"
                "2. NO chat preamble, NO markdown, NO commentary.\n"
                "3. For target_type='step': title MUST be <= 15 Chinese characters as a direct action verb+object; "
                "instruction MUST be concise numbered short sentences (1. ... 2. ...); pitfall_tip MUST be 1 crisp warning sentence.\n"
                "4. For target_type='fault': simplify symptom_title (<=16 chars), symptom_desc, and prechecks.\n"
                "5. For target_type='service_guarantees': tighten commitment titles (<=12 chars) and descriptions."
            )
        else:
            goal = (
                "Translate the Chinese hardware after-sales content into concise, idiomatic US/EU Amazon-compliant English.\n"
                "Rules:\n"
                "1. Return ONLY a valid JSON object keeping the EXACT same keys and nesting shape as input payload.\n"
                "2. If a field is {zh, en}, keep 'zh' unchanged and put the English translation in 'en'. If a field is a string, replace it with the English translation.\n"
                "3. NO chat preamble or commentary."
            )
        system_prompt = f"{goal}\ntarget_type={target_type} | template_type={template_type}"
        user_msg = json.dumps(payload, ensure_ascii=False)
        parsed = await _call_openai_compat_json(
            model=settings.dashscope_text_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_msg},
            ],
            timeout=12.0,
        )
        if parsed is None:
            parsed = await _call_gemini_json(
                model=settings.gemini_text_model,
                system_prompt=system_prompt,
                parts=[{"text": user_msg}],
                timeout=12.0,
            )
        if isinstance(parsed, dict) and set(payload.keys()).issubset(set(parsed.keys())):
            # Clean any accidental chat preamble or overlong step title
            cleaned = {k: parsed[k] for k in payload.keys()}
            if mode == "simplify" and target_type == "step" and "title" in cleaned:
                cleaned["title"] = _apply_polish_field(cleaned["title"], lambda s: _compact_action_title(s, max_chars=15))
            return AiPolishContentResponse(
                source="live_llm",
                mode=mode,
                target_type=target_type,
                result=cleaned,
            )

    return AiPolishContentResponse(
        source="rule_fallback",
        mode=mode,
        target_type=target_type,
        result=_local_polish_content(
            mode=mode,
            target_type=target_type,
            template_type=template_type,
            payload=payload,
        ),
    )


# =============================================================================
# Engine 4B: Fault Troubleshooting Card Auto-Completion (Zero-Hallucination)
# =============================================================================

_FAULT_ARCHETYPES: list[dict[str, Any]] = [
    {
        "pattern": re.compile(r"(不出水|没水|流量小|嗡嗡|气堵|排空|空气|no\s*water|air\s*lock|buzz)", re.I),
        "code": "AIR-01",
        "led": "red_solid",
        "led_desc": "红灯常亮（缺水或管路气堵保护）",
        "title_zh": "通水后不出水 / 机器嗡嗡响",
        "title_en": "No Water Flow / Pump Buzzing",
        "desc_zh": "多为进水角阀未全开或新机管路内留有空气导致空转，90% 排空冲洗即可恢复。",
        "desc_en": "Usually caused by a closed inlet valve or trapped air in a new unit. Flush 2-3 min to clear.",
        "prechecks": [
            ("是否已确认冷水角阀与三通球阀完全拧开？", "Are the cold angle valve and 3-way feed valve fully open?"),
            ("是否已打开水龙头连续冲洗 3 分钟排尽内部空气？", "Have you flushed the faucet for 3 minutes to purge trapped air?"),
            ("进水管是否折弯压扁或堵头未拆？", "Check that the inlet tube is not kinked and shipping plugs are removed."),
        ],
    },
    {
        "pattern": re.compile(r"(漏水|渗水|滴水|渗油|漏油|卡扣|卡箍|胶圈|密封|leak|drip|seep)", re.I),
        "code": "LEAK-01",
        "led": "red_fast_blink_3",
        "led_desc": "红灯快闪 3 下（接口渗漏或压接未到位）",
        "title_zh": "快接接口渗水 / 滴水",
        "title_en": "Connector Seepage or Dripping",
        "desc_zh": "多因水管/油管未垂直插到底或防漏卡扣、卡箍未锁紧引起，重插锁死即可解决。",
        "desc_en": "Usually caused by an under-seated tube or missing locking clip/clamp. Reseat and lock firmly.",
        "prechecks": [
            ("管口是否已垂直用力插到底（约18mm）无斜插？", "Is the tube pushed straight in fully (~18mm) without tilting?"),
            ("防漏卡扣或不锈钢卡箍是否已扣紧到位？", "Is the locking clip or hose clamp securely snapped/tightened?"),
            ("接头内密封胶圈是否完好无缺失或压扁？", "Are internal seal O-rings intact and properly seated?"),
        ],
    },
    {
        "pattern": re.compile(r"(滤芯|换芯|复位|清零|消灯|灭灯|保养灯|filter|reset)", re.I),
        "code": "RST-01",
        "led": "red_green_alt",
        "led_desc": "红绿交替闪烁（滤芯/保养计时到期提示）",
        "title_zh": "换芯后红灯未消 / 寿命到期闪烁",
        "title_en": "Filter Alert Light Still Blinking After Swap",
        "desc_zh": "更换新滤芯或清洗滤网后需手动长按复位键清零计时器，并非机器故障。",
        "desc_en": "Reset the filter life timer manually after replacement — this is a reminder, not a defect.",
        "prechecks": [
            ("新滤芯外层塑封膜是否已拆除并旋转锁紧到位？", "Was the plastic wrap removed and the new filter locked in place?"),
            ("是否已在通电状态下长按【复位】键 3 秒听到提示音？", "Did you hold the RESET button for 3 seconds while powered on?"),
        ],
    },
    {
        "pattern": re.compile(r"(点不着|不点火|冒白烟|熄火|排油|供油|柴暖|e08|ignite|smoke|fuel)", re.I),
        "code": "E08",
        "led": "red_fast_blink_3",
        "led_desc": "红灯快闪 3 下（供油不足或首次排油未完成）",
        "title_zh": "点火失败 / 排气管冒白烟",
        "title_en": "Ignition Failure / White Exhaust Smoke",
        "desc_zh": "新机初次安装油管内有空气或油泵角度偏斜导致供油不畅，先手动排油即可。",
        "desc_en": "Trapped air in a new fuel line or wrong pump angle causes ignition failure. Prime fuel line first.",
        "prechecks": [
            ("是否已按说明书连续排油，确认油管内无明显气泡？", "Have you primed the fuel line until no air bubbles remain?"),
            ("油泵安装倾角是否符合要求（15°–35°）且卡箍紧固？", "Is the fuel pump mounted at 15°-35° with tight hose clamps?"),
            ("进气口与排气管是否通畅无遮挡？", "Are air intake and exhaust pipes completely unobstructed?"),
        ],
    },
    {
        "pattern": re.compile(r"(过热|高温|风扇不停|e04|散热|断电|overheat|fan|cooldown)", re.I),
        "code": "E04",
        "led": "red_solid",
        "led_desc": "红灯常亮（机身过热保护或异常断电保护）",
        "title_zh": "过热报警 / 停机后风扇持续运转",
        "title_en": "Overheat Protection / Fan Keeps Running",
        "desc_zh": "关机后风扇延转散热 2–3 分钟属正常保护，切勿直接拔电源。",
        "desc_en": "Post-shutdown fan cooldown for 2-3 minutes is normal. Never cut power directly while hot.",
        "prechecks": [
            ("出风口与进气口周围 15cm 内是否有杂物遮挡？", "Are intake and outlet vents clear within 15cm?"),
            ("上次关机是否等待风扇停转后再断开电源？", "Did you wait for the cooldown fan to stop before cutting power?"),
        ],
    },
]


def _extract_step_id(st: dict[str, Any]) -> str:
    return str(st.get("step_id") or st.get("id") or "").strip()


def _extract_step_blob(st: dict[str, Any]) -> str:
    return " ".join(
        [
            _extract_step_id(st),
            _pick_i18n(st.get("title"), "zh"),
            _pick_i18n(st.get("title"), "en"),
            _pick_i18n(st.get("instruction"), "zh"),
            _pick_i18n(st.get("pitfall_tip"), "zh"),
        ]
    )


def _extract_part_blob(sp: dict[str, Any]) -> str:
    return " ".join(
        [
            str(sp.get("sku") or ""),
            _pick_i18n(sp.get("name_i18n") or sp.get("name"), "zh"),
            _pick_i18n(sp.get("name_i18n") or sp.get("name"), "en"),
            _pick_i18n(sp.get("spec_desc"), "zh"),
        ]
    )


def _ground_step_and_part(
    *,
    symptom: str,
    existing_steps: list[dict[str, Any]],
    existing_parts: list[dict[str, Any]],
    candidate_step_id: str | None = None,
    candidate_part_sku: str | None = None,
) -> tuple[str | None, str | None]:
    valid_steps = { _extract_step_id(s): s for s in existing_steps if _extract_step_id(s) }
    valid_parts = { str(p.get("sku") or "").strip(): p for p in existing_parts if str(p.get("sku") or "").strip() }

    q_raw = _extract_raw_tokens(symptom)
    q_exp = _extract_tokens(symptom)

    # Step grounding
    matched_step: str | None = None
    if candidate_step_id and candidate_step_id in valid_steps:
        matched_step = candidate_step_id
    elif valid_steps:
        best_score = 0.0
        for sid, st in valid_steps.items():
            score = _score_text_match(q_raw, q_exp, _extract_step_blob(st))
            if score > best_score:
                best_score = score
                matched_step = sid
        if best_score < 1.5:
            matched_step = None

    # Part grounding
    matched_part: str | None = None
    if candidate_part_sku and candidate_part_sku in valid_parts:
        matched_part = candidate_part_sku
    elif valid_parts:
        best_score = 0.0
        for sku, sp in valid_parts.items():
            score = _score_text_match(q_raw, q_exp, _extract_part_blob(sp))
            if score > best_score:
                best_score = score
                matched_part = sku
        if best_score < 1.5:
            matched_part = None

    return matched_step, matched_part


def _local_generate_fault_card(
    *,
    symptom: str,
    template_type: Literal["water_v1", "mech_v1"],
    existing_steps: list[dict[str, Any]],
    existing_parts: list[dict[str, Any]],
) -> AiGenerateFaultResponse:
    clean_sym = symptom.strip()
    explicit_codes = ERROR_CODE_RE.findall(clean_sym.upper())

    if re.search(r"(快闪|闪\s*3|闪烁|blink)", clean_sym, re.I):
        led_type: Literal["red_solid", "red_fast_blink_3", "red_green_alt"] = "red_fast_blink_3"
        led_desc = "红灯快闪 3 下（保护性自检或接口异常）"
    elif re.search(r"(交替|红绿)", clean_sym):
        led_type = "red_green_alt"
        led_desc = "红绿交替闪烁（保养提醒或模式切换）"
    elif re.search(r"(常亮|红灯|solid)", clean_sym, re.I):
        led_type = "red_solid"
        led_desc = "红灯常亮（触发运行阻断保护）"
    else:
        led_type = "red_solid"
        led_desc = ""

    arch = next((a for a in _FAULT_ARCHETYPES if a["pattern"].search(clean_sym)), None)
    if arch:
        err_code = explicit_codes[0] if explicit_codes else arch["code"]
        if not led_desc:
            led_type = arch["led"]
            led_desc = arch["led_desc"]
        title_zh = _truncate(clean_sym, 28) if len(clean_sym) >= 4 else arch["title_zh"]
        title_en = _translate_zh_to_en_rule(clean_sym) if len(clean_sym) >= 4 else arch["title_en"]
        desc_zh = arch["desc_zh"]
        desc_en = arch["desc_en"]
        prechecks = [
            {"q": {"zh": q_zh, "en": q_en}, "expected_answer": "yes"}
            for q_zh, q_en in arch["prechecks"]
        ]
    else:
        err_code = explicit_codes[0] if explicit_codes else ("MECH-01" if template_type == "mech_v1" else "FLT-01")
        if not led_desc:
            led_desc = "红灯常亮（触发运行保护或状态异常）"
        title_zh = _truncate(clean_sym, 28)
        title_en = _translate_zh_to_en_rule(clean_sym)
        desc_zh = (
            "多为供电接线、油路/气路未排空或卡箍松动所致，按下方顺序自检可快速排查。"
            if template_type == "mech_v1"
            else "多为进水阀门未全开、快接未插到底或未复位所致，按下方顺序自检可快速恢复。"
        )
        desc_en = "Often caused by power/valve state, trapped air, or loose fittings. Check items below first."
        prechecks = [
            {
                "q": {
                    "zh": "是否已确认电源正常接通且总开关/阀门已开启？",
                    "en": "Are power supply and main inlet valves turned ON?",
                },
                "expected_answer": "yes",
            },
            {
                "q": {
                    "zh": "是否已检查各管路接口插紧无折弯、无渗漏？",
                    "en": "Are all tube/hose joints seated tightly without kinks or leaks?",
                },
                "expected_answer": "yes",
            },
            {
                "q": {
                    "zh": "断电静置 30 秒后重启，故障提示是否仍存在？",
                    "en": "Does the alert persist after powering off for 30s and restarting?",
                },
                "expected_answer": "yes",
            },
        ]

    matched_step, matched_part = _ground_step_and_part(
        symptom=clean_sym,
        existing_steps=existing_steps,
        existing_parts=existing_parts,
    )
    fault_id = f"fault_{re.sub(r'[^a-z0-9]', '_', err_code.lower()).strip('_')}_{uuid.uuid4().hex[:6]}"
    return AiGenerateFaultResponse(
        source="rule_fallback",
        fault_id=fault_id,
        error_code=err_code,
        led_anim_type=led_type,
        led_status_desc=led_desc,
        symptom_title={"zh": title_zh, "en": title_en},
        symptom_desc={"zh": desc_zh, "en": desc_en},
        prechecks=prechecks,
        matched_step_id=matched_step,
        matched_part_sku=matched_part,
        fix_steps_ref=[matched_step] if matched_step else [],
        fallback_spare_sku=matched_part,
    )


async def generate_fault_card(
    *,
    symptom: str,
    template_type: Literal["water_v1", "mech_v1"] = "water_v1",
    existing_steps: list[dict[str, Any]] | None = None,
    existing_parts: list[dict[str, Any]] | None = None,
) -> AiGenerateFaultResponse:
    steps_list = list(existing_steps or [])
    parts_list = list(existing_parts or [])

    if settings.dashscope_api_key.strip() or settings.gemini_api_key.strip():
        compact_steps = [
            {"id": _extract_step_id(s), "title": _pick_i18n(s.get("title"), "zh") or _pick_i18n(s.get("title"), "en")}
            for s in steps_list
            if _extract_step_id(s)
        ]
        compact_parts = [
            {"sku": str(p.get("sku") or "").strip(), "name": _pick_i18n(p.get("name_i18n") or p.get("name"), "zh")}
            for p in parts_list
            if str(p.get("sku") or "").strip()
        ]
        system_prompt = (
            "You are a hardware after-sales troubleshooting architect. Given a colloquial symptom, generate ONE structured fault card.\n"
            "STRICT ANTI-HALLUCINATION RULES:\n"
            "1. Output JSON ONLY with keys: error_code, led_anim_type ('red_solid'|'red_fast_blink_3'|'red_green_alt'), "
            "led_status_desc, symptom_title ({zh,en}), symptom_desc ({zh,en}), prechecks ([{q:{zh,en}, expected_answer:'yes'}]), "
            "matched_step_id (MUST be an exact id from existing_steps or null), matched_part_sku (MUST be an exact sku from existing_parts or null).\n"
            "2. NEVER invent a step_id or sku that is not in existing_steps / existing_parts. Return null if none fits.\n"
            f"template_type={template_type}\n"
            f"existing_steps={json.dumps(compact_steps, ensure_ascii=False)}\n"
            f"existing_parts={json.dumps(compact_parts, ensure_ascii=False)}"
        )
        parsed = await _call_openai_compat_json(
            model=settings.dashscope_text_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": symptom},
            ],
            timeout=12.0,
        )
        if parsed is None:
            parsed = await _call_gemini_json(
                model=settings.gemini_text_model,
                system_prompt=system_prompt,
                parts=[{"text": symptom}],
                timeout=12.0,
            )
        if isinstance(parsed, dict) and parsed.get("error_code") and isinstance(parsed.get("symptom_title"), dict):
            raw_led = parsed.get("led_anim_type")
            led_val: Any = raw_led if raw_led in ("red_solid", "red_fast_blink_3", "red_green_alt") else "red_solid"
            raw_step = str(parsed.get("matched_step_id") or "").strip() or None
            raw_sku = str(parsed.get("matched_part_sku") or "").strip() or None
            grounded_step, grounded_sku = _ground_step_and_part(
                symptom=symptom,
                existing_steps=steps_list,
                existing_parts=parts_list,
                candidate_step_id=raw_step,
                candidate_part_sku=raw_sku,
            )
            # If LLM supplied a non-null ID/SKU that did NOT exist in lists, _ground_step_and_part may fall back or return None;
            # strictly enforce that hallucinated IDs never pass through.
            valid_step_ids = {_extract_step_id(s) for s in steps_list if _extract_step_id(s)}
            valid_part_skus = {str(p.get("sku") or "").strip() for p in parts_list if str(p.get("sku") or "").strip()}
            if raw_step is not None and raw_step not in valid_step_ids:
                grounded_step = None
            if raw_sku is not None and raw_sku not in valid_part_skus:
                grounded_sku = None

            err_code = str(parsed.get("error_code") or "FLT-01").strip()[:16]
            prechecks_raw = parsed.get("prechecks") if isinstance(parsed.get("prechecks"), list) else []
            prechecks_clean: list[dict[str, Any]] = []
            for pq in prechecks_raw[:3]:
                if isinstance(pq, dict) and isinstance(pq.get("q"), dict):
                    q_zh = str(pq["q"].get("zh") or "").strip()
                    q_en = str(pq["q"].get("en") or _translate_zh_to_en_rule(q_zh)).strip()
                    if q_zh:
                        prechecks_clean.append({"q": {"zh": q_zh, "en": q_en}, "expected_answer": "yes"})
            if prechecks_clean:
                fault_id = f"fault_{re.sub(r'[^a-z0-9]', '_', err_code.lower()).strip('_')}_{uuid.uuid4().hex[:6]}"
                return AiGenerateFaultResponse(
                    source="live_llm",
                    fault_id=fault_id,
                    error_code=err_code,
                    led_anim_type=led_val,
                    led_status_desc=str(parsed.get("led_status_desc") or "红灯异常状态"),
                    symptom_title={
                        "zh": str(parsed["symptom_title"].get("zh") or symptom),
                        "en": str(parsed["symptom_title"].get("en") or _translate_zh_to_en_rule(symptom)),
                    },
                    symptom_desc={
                        "zh": str((parsed.get("symptom_desc") or {}).get("zh") or "请按以下步骤自检"),
                        "en": str((parsed.get("symptom_desc") or {}).get("en") or "Follow self-checks below"),
                    },
                    prechecks=prechecks_clean,
                    matched_step_id=grounded_step,
                    matched_part_sku=grounded_sku,
                    fix_steps_ref=[grounded_step] if grounded_step else [],
                    fallback_spare_sku=grounded_sku,
                )

    return _local_generate_fault_card(
        symptom=symptom,
        template_type=template_type,
        existing_steps=steps_list,
        existing_parts=parts_list,
    )


# =============================================================================
# Engine 4C: Industry Wearable & Anti-Return Spare Parts Recommender
# =============================================================================

_WATER_PART_CATALOG: list[dict[str, Any]] = [
    {
        "stems": ["卡扣", "c型", "锁扣", "clip"],
        "name": "3分蓝色C型防漏卡扣(6个装)",
        "name_en": "Blue 3/8 C-Lock Clips (6-Pack)",
        "sku": "SP-CLIP-06",
        "cost": 4.5,
        "cycle_note": "每次拆装快接口建议核对卡扣弹性，开箱少件可免费直补",
        "cycle_en": "Inspect clip tension when reconnecting; free replacement if missing",
        "allow_free_claim": True,
        "reason": "快递与安装极易遗失或漏装导致接口渗水退货，低成本建议免费直补",
        "image_url": "/cdn/part_clip.webp",
    },
    {
        "stems": ["密封圈", "胶圈", "o型圈", "垫圈", "seal", "oring"],
        "name": "食品级快接硅胶密封圈(4个装)",
        "name_en": "Food-Grade Quick-Fit O-Ring Seals (4-Pack)",
        "sku": "SP-SEAL-04",
        "cost": 3.5,
        "cycle_note": "建议每 12 个月换芯时同步检查接头密封圈老化压痕",
        "cycle_en": "Inspect seal wear annually during filter changes",
        "allow_free_claim": True,
        "reason": "单价极低但一旦压偏会引发微渗漏投诉，拍照直补可立拦整机退货",
        "image_url": "/cdn/part_clip.webp",
    },
    {
        "stems": ["三通", "球阀", "进水阀", "角阀", "valve"],
        "name": "铜质进水三通球阀(含垫片)",
        "name_en": "Brass 3-Way Feed Shutoff Valve",
        "sku": "SP-VALVE-03",
        "cost": 16.0,
        "cycle_note": "安装拧紧请配合生料带，若阀芯滑丝或运输压裂可申请补发",
        "cycle_en": "Install with PTFE tape; eligible for free replacement if cracked",
        "allow_free_claim": True,
        "reason": "快递重压易损且买家安装拧过头易滑丝，直补配件成本远低于退货运费",
        "image_url": "/cdn/part_valve.webp",
    },
    {
        "stems": ["pe管", "水管", "进水管", "软管", "tube"],
        "name": "3分食品级PE进出水管(3米装)",
        "name_en": "3/8 Food-Grade PE Water Tube (3m)",
        "sku": "SP-TUBE-3M",
        "cost": 9.0,
        "cycle_note": "建议每 2 年或管壁折白发硬时裁剪/整段更换，插入深度 18mm",
        "cycle_en": "Replace every 2 years or if kinked; insert 18mm",
        "allow_free_claim": True,
        "reason": "买家裁剪失误或橱柜折弯压扁导致不出水时，免费寄新管可直接平息差评",
        "image_url": "/cdn/part_tube.webp",
    },
    {
        "stems": ["滤网", "前置网", "过滤网", "strainer"],
        "name": "进水口可拆洗不锈钢滤网",
        "name_en": "Stainless Inlet Strainer Mesh",
        "sku": "SP-MESH-01",
        "cost": 6.0,
        "cycle_note": "建议每 3 个月拆下冲洗泥沙水垢，破损变形可免费补发",
        "cycle_en": "Rinse every 3 months; free replacement if mesh deforms",
        "allow_free_claim": True,
        "reason": "泥沙堵塞常被误判为机器坏了不出水，配可补发滤网能大幅降低假故障退货",
        "image_url": "/cdn/part_clamp.webp",
    },
    {
        "stems": ["ppc", "前置滤芯", "复合滤芯", "滤芯"],
        "name": "原装 PPC 复合前置滤芯",
        "name_en": "OEM PPC Composite Pre-Filter",
        "sku": "SP-RO-FILTER1",
        "cost": 79.0,
        "cycle_note": "建议每 6–12 个月更换一次，换芯后通电长按复位键 3 秒",
        "cycle_en": "Replace every 6-12 months; hold RESET 3s after swap",
        "allow_free_claim": False,
        "reason": "高客单周期性耗材，不建议免费补件，适合在服务页引导周期复购增收",
        "image_url": "/cdn/ro_ops_filter.webp",
    },
    {
        "stems": ["ro膜", "反渗透", "主膜", "membrane"],
        "name": "原装 RO 反渗透主膜滤芯",
        "name_en": "OEM RO Membrane Cartridge",
        "sku": "SP-RO-MEMBRANE",
        "cost": 189.0,
        "cycle_note": "建议每 24–36 个月更换一次，水质TDS偏高时建议提前更换",
        "cycle_en": "Replace every 24-36 months depending on water TDS",
        "allow_free_claim": False,
        "reason": "高价值核心耗材，关闭免费补件开关并在保养期引导原厂复购",
        "image_url": "/cdn/ro_ops_filter.webp",
    },
]

_MECH_PART_CATALOG: list[dict[str, Any]] = [
    {
        "stems": ["卡箍", "喉箍", "紧固环", "clamp"],
        "name": "耐高温不锈钢紧固卡箍(4只装)",
        "name_en": "High-Temp Stainless Hose Clamps (4-Pack)",
        "sku": "SP-CLAMP-04",
        "cost": 6.5,
        "cycle_note": "油路与排气管接头处使用，运输遗失或拧滑丝可免费补寄",
        "cycle_en": "For fuel and exhaust joints; free replacement if stripped or missing",
        "allow_free_claim": True,
        "reason": "安装极易漏装或拧滑丝引发渗油/冒烟投诉，小件直补可免除高昂整机运费",
        "image_url": "/cdn/part_clamp.webp",
    },
    {
        "stems": ["油管", "供油管", "输油管", "fuel line", "hose"],
        "name": "耐-40℃防裂供油软管(2米装)",
        "name_en": "Cold-Resistant Fuel Supply Line (2m)",
        "sku": "SP-FUEL-LINE",
        "cost": 12.0,
        "cycle_note": "耐极寒防脆裂材质，建议每 2 年检查管壁无折痕老化",
        "cycle_en": "Cold-resistant tubing; inspect every 2 years for kinks or wear",
        "allow_free_claim": True,
        "reason": "冬季脆裂或买家剪短导致供油进空气报错 E08，免费补管即可就地修复",
        "image_url": "/cdn/part_tube.webp",
    },
    {
        "stems": ["垫片", "密封垫", "耐高温垫", "gasket", "seal"],
        "name": "燃烧室/排气管耐高温密封垫片",
        "name_en": "High-Temp Exhaust & Burner Gasket",
        "sku": "SP-GASKET-HT",
        "cost": 5.0,
        "cycle_note": "拆装排气管或保养积碳时建议同步更换新垫片防止漏气",
        "cycle_en": "Replace whenever re-seating the exhaust pipe to prevent leaks",
        "allow_free_claim": True,
        "reason": "极低成本密封易损件，漏装或破损直接引起白烟/异味退货，强烈建议免费直补",
        "image_url": "/cdn/part_clip.webp",
    },
    {
        "stems": ["滤油", "油滤", "滤网", "进气滤", "filter"],
        "name": "可拆洗进油/进气过滤杯",
        "name_en": "Inline Fuel & Air Strainer Cup",
        "sku": "SP-STRAINER-01",
        "cost": 11.0,
        "cycle_note": "建议每季度清理杂质或更换滤芯，快递压裂可拍照免费补发",
        "cycle_en": "Clean quarterly; free replacement if housing cracks in transit",
        "allow_free_claim": True,
        "reason": "塑料外壳运输易碎且杂质堵塞导致 E08 熄火，免费补寄可立省返修运费",
        "image_url": "/cdn/part_valve.webp",
    },
    {
        "stems": ["排气管", "消音", "exhaust"],
        "name": "不锈钢波纹排气管及消音器卡件",
        "name_en": "Stainless Exhaust Pipe & Bracket Kit",
        "sku": "SP-EXH-KIT",
        "cost": 22.0,
        "cycle_note": "排气管须引出车外远离可燃物，运输压瘪可申请补发",
        "cycle_en": "Route outdoors away from combustibles; replace if crushed",
        "allow_free_claim": True,
        "reason": "外露金属件运输中易压变形，单独补发比整机退回经济 10 倍以上",
        "image_url": "/cdn/part_clamp.webp",
    },
    {
        "stems": ["点火塞", "火花塞", "glow plug"],
        "name": "原厂陶瓷预热点火塞总成",
        "name_en": "OEM Ceramic Glow Plug Assembly",
        "sku": "SP-GLOW-PLUG",
        "cost": 68.0,
        "cycle_note": "建议每 2 个采暖季检查积碳并按需更换原厂点火塞",
        "cycle_en": "Inspect carbon buildup every 2 seasons and replace as needed",
        "allow_free_claim": False,
        "reason": "高价核心消耗部件，建议作为付费原厂耗材在服务页引导复购",
        "image_url": "/cdn/part_host.webp",
    },
    {
        "stems": ["油泵", "计量泵", "fuel pump"],
        "name": "低噪精密脉冲计量油泵",
        "name_en": "Low-Noise Metering Fuel Pump",
        "sku": "SP-PUMP-M1",
        "cost": 95.0,
        "cycle_note": "核心供油总成，请按 15°–35° 倾角安装，避免干烧空转",
        "cycle_en": "Core metering pump; mount at 15°-35° tilt and prime before start",
        "allow_free_claim": False,
        "reason": "高价值核心组件，关闭免费直补开关，需客服核实故障后再处理",
        "image_url": "/cdn/part_host.webp",
    },
]

_COFFEE_EXTRA_CATALOG: list[dict[str, Any]] = [
    {
        "stems": ["冲煮头", "分水网", "硅胶圈", "gasket", "brew"],
        "name": "冲煮头耐高温硅胶密封圈(2个装)",
        "name_en": "Brew Group Silicone Gasket (2-Pack)",
        "sku": "SP-BREW-SEAL",
        "cost": 8.0,
        "cycle_note": "建议每 6–12 个月更换以防萃取手柄边缘漏水",
        "cycle_en": "Replace every 6-12 months to stop portafilter side leaks",
        "allow_free_claim": True,
        "reason": "老化后手柄边缘漏水是咖啡机退货头号原因，小件直补极高性价比",
        "image_url": "/cdn/part_clip.webp",
    },
    {
        "stems": ["粉碗", "滤网", "basket"],
        "name": "双杯加压不锈钢滤碗",
        "name_en": "Double-Shot Pressurized Filter Basket",
        "sku": "SP-BASKET-2C",
        "cost": 15.0,
        "cycle_note": "每次萃取后冲洗背孔防堵塞，缺件或变形可免费补发",
        "cycle_en": "Rinse pinholes after brewing; free replacement if missing",
        "allow_free_claim": True,
        "reason": "开箱易漏发的小附件，拍照秒补可避免买家整机退货",
        "image_url": "/cdn/part_clamp.webp",
    },
]


def _normalize_part_str(s: str) -> str:
    txt = s.lower().strip()
    txt = re.sub(r"\([^)]*\)|（[^）]*）|×\s*\d+|\*\s*\d+", "", txt)
    txt = re.sub(r"(3分|2分|4分|6分|原厂|官方|专用|蓝色|白色|黑色|不锈钢|食品级|防漏|耐高温)", "", txt)
    return re.sub(r"[\s\-_/·.]+", "", txt)


def _is_duplicate_part(
    cand_name: str,
    cand_stems: list[str],
    existing_part_names: list[str],
) -> bool:
    norm_cand = _normalize_part_str(cand_name)
    for ex in existing_part_names:
        if not ex or not ex.strip():
            continue
        ex_low = ex.lower().strip()
        norm_ex = _normalize_part_str(ex)
        if norm_cand and norm_ex and (norm_cand in norm_ex or norm_ex in norm_cand):
            return True
        for stem in cand_stems:
            if stem.lower() in ex_low:
                return True
    return False


def _local_recommend_parts(
    *,
    model_name: str,
    template_type: Literal["water_v1", "mech_v1"],
    existing_part_names: list[str],
) -> AiRecommendPartsResponse:
    if template_type == "mech_v1":
        pool = list(_MECH_PART_CATALOG)
    else:
        pool = list(_WATER_PART_CATALOG)
        if re.search(r"(咖啡|coffee|espresso)", model_name, re.I):
            pool = _COFFEE_EXTRA_CATALOG + pool

    selected: list[RecommendedSparePart] = []
    for entry in pool:
        if _is_duplicate_part(entry["name"], entry["stems"], existing_part_names):
            continue
        selected.append(
            RecommendedSparePart(
                name=entry["name"],
                name_i18n={"zh": entry["name"], "en": entry["name_en"]},
                suggested_sku=entry["sku"],
                estimated_cost=float(entry["cost"]),
                cycle_note=entry["cycle_note"],
                spec_desc={"zh": entry["cycle_note"], "en": entry["cycle_en"]},
                allow_free_claim=bool(entry["allow_free_claim"]),
                reason=entry["reason"],
                image_url=entry["image_url"],
            )
        )
        if len(selected) >= 4:
            break

    return AiRecommendPartsResponse(source="rule_fallback", items=selected)


async def recommend_wearable_parts(
    *,
    model_name: str,
    template_type: Literal["water_v1", "mech_v1"] = "water_v1",
    existing_part_names: list[str] | None = None,
) -> AiRecommendPartsResponse:
    existing = [str(x).strip() for x in (existing_part_names or []) if str(x).strip()]

    if settings.dashscope_api_key.strip() or settings.gemini_api_key.strip():
        system_prompt = (
            "You are a hardware after-sales spare-parts strategist.\n"
            "Recommend 3-4 wearable small parts or consumables NOT already in existing_part_names.\n"
            "Rules:\n"
            "1. Output JSON ONLY: {\"items\": [{\"name\": str, \"name_en\": str, \"suggested_sku\": str, "
            "\"estimated_cost\": float (CNY), \"cycle_note\": str, \"cycle_en\": str, "
            "\"allow_free_claim\": bool, \"reason\": str (1 concise Chinese sentence)}]}\n"
            "2. Set allow_free_claim=true for low-cost anti-return small parts (clips, O-rings, washers, clamps, valves, tubes), "
            "and allow_free_claim=false for high-value consumables/core parts (membranes, main filters, glow plugs, pumps).\n"
            "3. STRICTLY exclude anything overlapping with existing_part_names.\n"
            f"model_name={model_name} | template_type={template_type} | existing_part_names={json.dumps(existing, ensure_ascii=False)}"
        )
        parsed = await _call_openai_compat_json(
            model=settings.dashscope_text_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Recommend parts for {model_name}"},
            ],
            timeout=12.0,
        )
        if parsed is None:
            parsed = await _call_gemini_json(
                model=settings.gemini_text_model,
                system_prompt=system_prompt,
                parts=[{"text": f"Recommend parts for {model_name}"}],
                timeout=12.0,
            )
        if isinstance(parsed, dict) and isinstance(parsed.get("items"), list):
            clean_items: list[RecommendedSparePart] = []
            default_img = "/cdn/part_clip.webp" if template_type == "water_v1" else "/cdn/part_clamp.webp"
            for item in parsed["items"]:
                if not isinstance(item, dict) or not item.get("name"):
                    continue
                name_zh = str(item["name"]).strip()
                stems = [w for w in re.findall(r"[\u4e00-\u9fff]{2,4}|[a-zA-Z]{3,}", name_zh)]
                if _is_duplicate_part(name_zh, stems, existing):
                    continue
                cycle_zh = str(item.get("cycle_note") or "按周期检查并及时更换").strip()
                cycle_en = str(item.get("cycle_en") or _translate_zh_to_en_rule(cycle_zh)).strip()
                name_en = str(item.get("name_en") or _translate_zh_to_en_rule(name_zh)).strip()
                clean_items.append(
                    RecommendedSparePart(
                        name=name_zh,
                        name_i18n={"zh": name_zh, "en": name_en},
                        suggested_sku=str(item.get("suggested_sku") or f"SP-AI-{len(clean_items) + 1:02d}").upper()[:24],
                        estimated_cost=max(1.0, float(item.get("estimated_cost") or 8.0)),
                        cycle_note=cycle_zh,
                        spec_desc={"zh": cycle_zh, "en": cycle_en},
                        allow_free_claim=bool(item.get("allow_free_claim", True)),
                        reason=str(item.get("reason") or "高频易损配件，建议配置以降低整机退货率").strip(),
                        image_url=default_img,
                    )
                )
                if len(clean_items) >= 4:
                    break
            if clean_items:
                return AiRecommendPartsResponse(source="live_llm", items=clean_items)

    return _local_recommend_parts(
        model_name=model_name,
        template_type=template_type,
        existing_part_names=existing,
    )

