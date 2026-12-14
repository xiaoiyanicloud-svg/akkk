from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
import io
import json
from typing import Any
import uuid

import httpx
from fastapi import HTTPException
from PIL import Image, ImageOps
import pillow_heif
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import UPLOAD_DIR, settings
from app.core.soft_limiter import soft_limiter
from app.models.db_models import InspectLog, ProductGuide
from app.schemas.guide import InspectVerdict, LangCode, StepInspectResponse

pillow_heif.register_heif_opener()

MAX_UPLOAD_BYTES = 4 * 1024 * 1024


def _validate_image_magic_bytes(raw: bytes) -> None:
    if len(raw) == 0 or len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="Image missing or exceeds 4MB limit")
    is_jpeg = raw[:3] == b"\xff\xd8\xff"
    is_png = raw[:8] == b"\x89PNG\r\n\x1a\n"
    is_webp = raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"
    is_heic = len(raw) >= 12 and raw[4:8] == b"ftyp" and raw[8:12] in (
        b"heic", b"heix", b"hevc", b"hevx", b"mif1", b"msf1"
    )
    if not (is_jpeg or is_png or is_webp or is_heic):
        raise HTTPException(status_code=400, detail="Unsupported image format (JPEG/PNG/WebP/HEIC only)")


def _normalize_and_save_image(raw: bytes, log_id: str) -> tuple[str, bytes]:
    try:
        img = Image.open(io.BytesIO(raw))
        img = ImageOps.exif_transpose(img).convert("RGB")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to decode image: {exc}") from exc

    if max(img.width, img.height) > 1280:
        img.thumbnail((1280, 1280), Image.Resampling.LANCZOS)

    out_buf = io.BytesIO()
    img.save(out_buf, format="JPEG", quality=85)
    jpeg_bytes = out_buf.getvalue()

    filename = f"{log_id}.jpg"
    (UPLOAD_DIR / filename).write_bytes(jpeg_bytes)
    return filename, jpeg_bytes


async def _call_live_vision_llm(jpeg_bytes: bytes, check_prompt: str, lang: LangCode) -> dict[str, Any] | None:
    b64 = base64.b64encode(jpeg_bytes).decode("ascii")
    instruction = (
        f"Evaluate this hardware inspection photo strictly according to: {check_prompt}. "
        f"Respond ONLY with JSON keys: verdict (PASS|FAIL_RETRY|PART_DEFECT|UNCERTAIN), "
        f"confidence (0.0-1.0), key_part_visible (bool), reason (in {lang}), fix_action (in {lang}), "
        f"matched_spare_sku (string or null). If occluded or blurry set key_part_visible=false and confidence<0.6."
    )
    if settings.dashscope_api_key.strip():
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                r = await client.post(
                    f"{settings.dashscope_base_url.rstrip('/')}/chat/completions",
                    headers={"Authorization": f"Bearer {settings.dashscope_api_key.strip()}"},
                    json={
                        "model": settings.dashscope_vision_model,
                        "messages": [
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": instruction},
                                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                                ],
                            }
                        ],
                        "response_format": {"type": "json_object"},
                    },
                )
                if r.status_code == 200:
                    return json.loads(r.json()["choices"][0]["message"]["content"])
        except Exception:
            return None

    if settings.gemini_api_key.strip():
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{settings.gemini_vision_model}:generateContent?key={settings.gemini_api_key.strip()}"
                )
                r = await client.post(
                    url,
                    json={
                        "contents": [
                            {
                                "parts": [
                                    {"text": instruction},
                                    {"inline_data": {"mime_type": "image/jpeg", "data": b64}},
                                ]
                            }
                        ],
                        "generationConfig": {"response_mime_type": "application/json"},
                    },
                )
                if r.status_code == 200:
                    return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
        except Exception:
            return None
    return None


def _offline_demo_verdict(
    simulate: str | None,
    step_cfg: dict[str, Any] | None,
    lang: LangCode,
) -> dict[str, Any]:
    if not simulate:
        if lang == "zh":
            return {
                "verdict": "MANUAL_EVIDENCE",
                "confidence": 1.0,
                "key_part_visible": True,
                "reason": "现场实拍照片已清晰留存（当前视觉大模型离线或超时，为防误判不虚构合格结论）。",
                "fix_action": "请直接点击下方生成 4 位核销口令，由品牌售后人工优先核对处理。",
                "matched_spare_sku": None,
                "degraded": True,
            }
        if lang == "de":
            return {
                "verdict": "MANUAL_EVIDENCE",
                "confidence": 1.0,
                "key_part_visible": True,
                "reason": "Ihr Foto wurde gespeichert. Da die KI-Prüfung gerade pausiert, prüfen unsere Techniker Ihr Bild direkt.",
                "fix_action": "Bitte erstellen Sie unten Ihren 4-stelligen Service-Code für die schnelle Prüfung.",
                "matched_spare_sku": None,
                "degraded": True,
            }
        return {
            "verdict": "MANUAL_EVIDENCE",
            "confidence": 1.0,
            "key_part_visible": True,
            "reason": "Photo saved safely. Live AI check is currently offline—switching to priority human review without guessing.",
            "fix_action": "Tap below to generate your 4-char Support Code for fast Seller Support confirmation.",
            "matched_spare_sku": None,
            "degraded": True,
        }

    mode = simulate.lower()
    spare_sku = None
    if step_cfg and step_cfg.get("photo_check"):
        prompt = step_cfg["photo_check"].get("check_prompt", "")
        for token in ("SP-CLIP-06", "SP-CLAMP-02", "SP-NOZZLE-01", "SP-VALVE-03", "SP-PUMP-01", "SP-GLOW-01"):
            if token in prompt:
                spare_sku = token
                break

    if mode == "fail_retry":
        return {
            "verdict": "FAIL_RETRY",
            "confidence": 0.91,
            "key_part_visible": True,
            "reason": (
                "检测到管口尚未完全推过倒刺或缺少防漏锁扣，直接通水/通油可能渗漏。"
                if lang == "zh"
                else "Spalt am Anschluss erkannt oder Sicherungsclip fehlt."
                if lang == "de"
                else "Gap visible between tube end and connector shoulder; seal incomplete."
            ),
            "fix_action": (
                "请先对照上方错误对比图将管子推到底部并卡紧锁扣后，再重拍一张。"
                if lang == "zh"
                else "Schlauch vollständig einschieben, Clip einrasten und erneut fotografieren."
                if lang == "de"
                else "Push tube fully past barb and lock clip, then retake photo."
            ),
            "matched_spare_sku": None,
        }
    if mode == "part_defect":
        return {
            "verdict": "PART_DEFECT",
            "confidence": 0.89,
            "key_part_visible": True,
            "reason": (
                "AI 初筛疑似卡扣或接头物理损坏/缺失，建议申请免费补发小配件。"
                if lang == "zh"
                else "Vermutlich defektes oder fehlendes Kleinteil erkannt. Berechtigt für Ersatzversand."
                if lang == "de"
                else "Suspected broken/missing connector clip detected. Eligible for fast spare dispatch."
            ),
            "fix_action": (
                "无需整机退货，点击下方【生成补发凭证】直发新配件即可解决。"
                if lang == "zh"
                else "Kein Komplett-Rückversand nötig — unten 4-stelligen Service-Code abrufen."
                if lang == "de"
                else "Do not return whole machine — tap below to generate a replacement part voucher."
            ),
            "matched_spare_sku": spare_sku or "SP-CLIP-06",
        }
    if mode == "uncertain":
        return {
            "verdict": "UNCERTAIN",
            "confidence": 0.52,
            "key_part_visible": False,
            "reason": (
                "关键接头区域反光或被手指轻微遮挡（置信度低于 0.80），为防误判请调整角度重拍。"
                if lang == "zh"
                else "Anschluss verdeckt oder unscharf (<0.80). Bitte näher & mit Blitz fotografieren."
                if lang == "de"
                else "Key connector occluded or low confidence (<0.80). Please retake closer shot."
            ),
            "fix_action": (
                "请开启闪光灯正对接口微距重拍，或直接点击下方提交客服人工复核。"
                if lang == "zh"
                else "Mit Blitz näher fotografieren oder direkt an den Support senden."
                if lang == "de"
                else "Retake with flash closer to the joint, or submit directly for manual check."
            ),
            "matched_spare_sku": None,
        }
    return {
        "verdict": "PASS",
        "confidence": 0.94,
        "key_part_visible": True,
        "reason": (
            "接口外观与标准正确图一致，管路推入到位且锁扣已固定。"
            if lang == "zh"
            else "Anschluss entspricht exakt der Referenz — Clip sicher eingerastet."
            if lang == "de"
            else "Connection matches reference PASS state with collar fully seated."
        ),
        "fix_action": (
            "请完成下方的物理安全确认后继续下一步。"
            if lang == "zh"
            else "Bitte unten kurze Sicherheitsprüfung bestätigen und fortfahren."
            if lang == "de"
            else "Complete the physical check note below and proceed."
        ),
        "matched_spare_sku": None,
    }


async def inspect_step_photo(
    db: AsyncSession,
    *,
    session_claims: dict[str, Any],
    step_id: str,
    raw_bytes: bytes,
    lang: LangCode,
    spare_sku_hint: str | None = None,
    simulate: str | None = None,
    client_ip: str = "127.0.0.1",
) -> StepInspectResponse:
    _validate_image_magic_bytes(raw_bytes)
    log_id = f"insp_{uuid.uuid4().hex[:16]}"
    saved_name, jpeg_bytes = _normalize_and_save_image(raw_bytes, log_id)
    proof_url = f"/uploads/{saved_name}"

    tid = session_claims["tid"]
    gid = session_claims["gid"]
    sid = session_claims["sid"]
    did_hash = session_claims["did"]
    purge_dt = datetime.now(timezone.utc) + timedelta(hours=72)

    if step_id == "__UNBOXING__":
        reason = (
            "开箱少件现场照片已留存（0-Token 直传通道），请生成凭证发原店铺客服直发补件。"
            if lang == "zh"
            else "Unboxing missing-part photo saved. Generate your voucher to receive missing part."
        )
        db.add(
            InspectLog(
                id=log_id,
                tenant_id=tid,
                guide_id=gid,
                session_id=sid,
                device_fp_hash=did_hash,
                step_id=step_id,
                raw_image_key=saved_name,
                verdict="MANUAL_EVIDENCE",
                confidence=1.0,
                ai_reason=reason,
                matched_spare_sku=spare_sku_hint,
                cost_fen=0,
                purge_after=purge_dt,
            )
        )
        await db.commit()
        return StepInspectResponse(
            inspect_log_id=log_id,
            verdict="MANUAL_EVIDENCE",
            confidence=1.0,
            key_part_visible=True,
            reason=reason,
            fix_action="点击生成补发凭证" if lang == "zh" else "Generate Replacement Voucher",
            matched_spare_sku=spare_sku_hint,
            proof_image_url=proof_url,
            degraded=False,
            remaining_inspects=settings.max_session_inspects,
        )

    allowed, remaining = await soft_limiter.check_inspect_eligibility(
        db, sid=sid, did_hash=did_hash, tenant_id=tid, ip=client_ip
    )
    if not allowed:
        msg = (
            "照片已收妥！当前通道已智能转为【客服人工优先核验】模式，请直接生成凭证发店铺客服即可。"
            if lang == "zh"
            else "Photo saved! Switched smoothly to priority manual review — generate your voucher below."
        )
        db.add(
            InspectLog(
                id=log_id,
                tenant_id=tid,
                guide_id=gid,
                session_id=sid,
                device_fp_hash=did_hash,
                step_id=step_id,
                raw_image_key=saved_name,
                verdict="MANUAL_EVIDENCE",
                confidence=1.0,
                ai_reason=msg,
                matched_spare_sku=spare_sku_hint,
                cost_fen=0,
                purge_after=purge_dt,
            )
        )
        await db.commit()
        return StepInspectResponse(
            inspect_log_id=log_id,
            verdict="MANUAL_EVIDENCE",
            confidence=1.0,
            key_part_visible=True,
            reason=msg,
            fix_action="直接生成凭证转客服复核" if lang == "zh" else "Generate Voucher for Support",
            matched_spare_sku=spare_sku_hint,
            proof_image_url=proof_url,
            degraded=True,
            remaining_inspects=0,
        )

    g_res = await db.execute(select(ProductGuide).where(ProductGuide.id == gid))
    guide = g_res.scalar_one()
    step_cfg = next((s for s in guide.content_json.get("steps", []) if s["step_id"] == step_id), None)
    check_prompt = ((step_cfg or {}).get("photo_check") or {}).get("check_prompt", "")

    parsed = None
    live_key_present = bool(settings.dashscope_api_key.strip() or settings.gemini_api_key.strip())
    if check_prompt and not simulate and live_key_present:
        parsed = await _call_live_vision_llm(jpeg_bytes, check_prompt, lang)

    is_degraded = False
    if not parsed:
        parsed = _offline_demo_verdict(simulate, step_cfg, lang)
        is_degraded = bool(parsed.get("degraded", False))

    verdict: InspectVerdict = parsed.get("verdict", "UNCERTAIN")
    confidence = float(parsed.get("confidence", 0.0))
    visible = bool(parsed.get("key_part_visible", True))
    if (not visible or confidence < settings.min_vision_confidence) and verdict != "MANUAL_EVIDENCE":
        verdict = "UNCERTAIN"

    matched_sku = parsed.get("matched_spare_sku") or spare_sku_hint
    reason_text = parsed.get("reason", "")

    db.add(
        InspectLog(
            id=log_id,
            tenant_id=tid,
            guide_id=gid,
            session_id=sid,
            device_fp_hash=did_hash,
            step_id=step_id,
            raw_image_key=saved_name,
            verdict=verdict,
            confidence=confidence,
            ai_reason=reason_text,
            matched_spare_sku=matched_sku,
            cost_fen=0 if is_degraded else 2,
            purge_after=purge_dt,
        )
    )
    await db.commit()
    return StepInspectResponse(
        inspect_log_id=log_id,
        verdict=verdict,
        confidence=round(confidence, 2),
        key_part_visible=visible,
        reason=reason_text,
        fix_action=parsed.get("fix_action", ""),
        matched_spare_sku=matched_sku,
        proof_image_url=proof_url,
        degraded=is_degraded,
        remaining_inspects=remaining,
    )
