from __future__ import annotations

import json
import re
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.soft_limiter import soft_limiter
from app.models.db_models import Product, ProductGuide
from app.schemas.guide import LangCode, StepAskResponse

HAZARD_PATTERNS = re.compile(
    r"(拆锂电|拆电池|剥开电池|电池开盖|短接220|火烧|打火机烤|明火加热|剪断电源线|改装燃气|冒烟起火|电火花"
    r"|disassemble\s+battery|open\s+lithium|bypass\s+fuse|short\s+circuit|open\s+flame|use\s+lighter|cut\s+mains|burning\s+smell"
    r"|Akku\s+öffnen|Kurzschluss|offene\s+Flamme|Feuerzeug|Kabel\s+durchschneiden)",
    re.I,
)


def _offline_grounded_answer(
    content: dict[str, Any],
    step_id: str,
    question: str,
    lang: LangCode,
) -> str:
    step = next((s for s in content.get("steps", []) if s["step_id"] == step_id), None)
    q_lower = question.lower()
    if step:
        for faq in step.get("quick_faqs", []):
            fq = faq["q"].get(lang) or faq["q"].get("en") or ""
            fa = faq["a"].get(lang) or faq["a"].get("en") or ""
            if any(tok in q_lower for tok in re.findall(r"[\w\u4e00-\u9fff]{2,}", fq.lower())):
                return fa

        pitfall = (step.get("pitfall_tip") or {}).get(lang) or ""
        instr = step.get("instruction", {}).get(lang) or step.get("instruction", {}).get("en") or ""
        for fc in content.get("fault_cards", []):
            if fc["error_code"].lower() in q_lower or fc["fault_id"] == step.get("linked_fault_id"):
                sym = fc["symptom_title"].get(lang) or fc["symptom_title"].get("en") or ""
                if lang == "zh":
                    return f"针对当前步骤：{instr} {pitfall} 若触发【{sym}】，请按故障排查卡核查或拍照核验接口。"
                return f"For this step: {instr} {pitfall} If experiencing [{sym}], run the fault precheck or take a verification photo."

        if lang == "zh":
            return f"请严格按本步操作：{instr} {pitfall} 若配件异常，可直接点击【拍照核验】申请补发或联系官方售后。"
        if lang == "de":
            return f"Bitte folgen Sie diesem Schritt: {instr} {pitfall}"
        return f"Please follow this step carefully: {instr} {pitfall} You can use Photo Check below if a part looks damaged."

    if lang == "zh":
        return "请对照上方步骤图核实连接状态；若缺件或报错，请使用拍照核验功能。"
    return "Please inspect the step diagram above and use Photo Check if a part is missing or damaged."


async def _call_live_text_llm(content: dict[str, Any], step_id: str, question: str, lang: LangCode) -> str | None:
    system_prompt = (
        "You are an official hardware support assistant for this specific product guide. "
        "ONLY answer using facts in the provided JSON guide. NEVER invent electrical/disassembly instructions. "
        f"Respond concisely in language '{lang}' (<= 120 words).\n"
        f"Current step_id: {step_id}\n"
        f"Product Guide JSON: {json.dumps(content, ensure_ascii=False)}"
    )

    if settings.dashscope_api_key.strip():
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                r = await client.post(
                    f"{settings.dashscope_base_url.rstrip('/')}/chat/completions",
                    headers={"Authorization": f"Bearer {settings.dashscope_api_key.strip()}"},
                    json={
                        "model": settings.dashscope_text_model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": question},
                        ],
                        "temperature": 0.2,
                    },
                )
                if r.status_code == 200:
                    return r.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            return None

    if settings.gemini_api_key.strip():
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{settings.gemini_text_model}:generateContent?key={settings.gemini_api_key.strip()}"
                )
                r = await client.post(
                    url,
                    json={
                        "system_instruction": {"parts": [{"text": system_prompt}]},
                        "contents": [{"parts": [{"text": question}]}],
                    },
                )
                if r.status_code == 200:
                    return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception:
            return None
    return None


async def answer_step_question(
    db: AsyncSession,
    *,
    session_claims: dict[str, Any],
    step_id: str,
    question: str,
    lang: LangCode,
    client_ip: str = "127.0.0.1",
) -> StepAskResponse:
    tid = session_claims["tid"]
    pid = session_claims["pid"]
    gid = session_claims["gid"]
    sid = session_claims["sid"]

    p_res = await db.execute(select(Product).where(Product.id == pid))
    product = p_res.scalar_one()
    emergency = product.emergency_contact or {}

    if HAZARD_PATTERNS.search(question):
        abort_msg = (
            "检测到高危拆修/明火/强电操作词，系统已强制中止操作引导！请立即断电停机并联系厂家官方技术支持。"
            if lang == "zh"
            else "Sicherheitsstopp: Bitte Gerät sofort stromlos machen und offiziellen Kundendienst kontaktieren."
            if lang == "de"
            else "Safety hazard detected! Stop immediately, disconnect power, and contact official support."
        )
        return StepAskResponse(
            status="HAZARD_ABORT",
            answer=abort_msg,
            source="rule_hazard",
            emergency_contact=emergency,
            remaining_asks=settings.max_session_asks,
        )

    allowed, remaining = await soft_limiter.check_and_consume_ask(
        db,
        sid=sid,
        tenant_id=tid,
        ip=client_ip,
    )
    if not allowed:
        fallback_msg = (
            "当前对话频次已达本轮上限，您可以直接浏览上方预设解答或拍照留证联系客服人工优先处理。"
            if lang == "zh"
            else "Limit für KI-Fragen erreicht. Nutzen Sie die Schnellantworten oben oder senden Sie ein Foto an den Support."
            if lang == "de"
            else "Session AI ask limit reached. Please use the quick FAQs above or submit a photo for priority human support."
        )
        return StepAskResponse(
            status="MANUAL_FALLBACK",
            answer=fallback_msg,
            source="soft_fallback",
            emergency_contact=emergency,
            remaining_asks=0,
        )

    g_res = await db.execute(select(ProductGuide).where(ProductGuide.id == gid))
    guide = g_res.scalar_one()
    content = guide.content_json

    live_ans = await _call_live_text_llm(content, step_id, question, lang)
    if live_ans:
        return StepAskResponse(
            status="ANSWERED",
            answer=live_ans,
            source="live_llm",
            remaining_asks=remaining,
        )

    return StepAskResponse(
        status="ANSWERED",
        answer=_offline_grounded_answer(content, step_id, question, lang),
        source="offline_grounded",
        remaining_asks=remaining,
    )
