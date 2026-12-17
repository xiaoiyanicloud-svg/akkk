from __future__ import annotations

import copy
from datetime import datetime, timezone
import io
import re
from typing import Any
from urllib.parse import quote
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Header, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import JSONResponse, RedirectResponse
from PIL import Image, ImageOps
import pillow_heif
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.notify_webhook import send_webhook_notification
from app.core.config import UPLOAD_DIR, settings
from app.core.database import get_db
from app.core.security import generate_short_code, sign_claim_hmac
from app.core.soft_limiter import get_client_ip, soft_limiter
from app.models.db_models import ClaimTicket, Merchant, ProductModel, TelemetryEvent
from app.schemas.api_schemas import (
    H5AiAssistRequest,
    H5AiAssistResponse,
    H5ClaimCreateRequest,
    H5ClaimResponse,
    H5EventRequest,
    H5StepInspectRequest,
    H5StepInspectResponse,
    LangCode,
)
from app.services.ai_assist_svc import (
    _resolve_local_image_path,
    answer_with_model_config,
    audit_claim_photo,
    inspect_step_photo,
)
from app.services.merchant_svc import (
    effective_model_compliance,
    get_model_unit_return_loss,
    is_bot_user_agent,
    resolve_spare_part_cost,
)
from app.services.sticker_svc import render_model_sticker_svg

pillow_heif.register_heif_opener()

router = APIRouter()

ALLOWED_IMAGE_PREFIXES = ("/uploads/", "/cdn/")
_SHORT_ENTRY_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")


def _ensure_utc_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _extract_device_fp(request: Request, body_fp: str | None = None) -> str | None:
    header_fp = (request.headers.get("X-AK-DID") or "").strip()
    raw = header_fp or (body_fp or "").strip()
    cleaned = raw[:64]
    return cleaned or None


async def _find_model_and_merchant(db: AsyncSession, model_id: str) -> tuple[ProductModel, Merchant]:
    needle = model_id.strip()
    if not needle:
        raise HTTPException(status_code=404, detail="Model not found")

    all_models = list((await db.execute(select(ProductModel))).scalars().all())
    needle_l = needle.lower()
    model = next((pm for pm in all_models if pm.id == needle), None)
    if not model:
        model = next((pm for pm in all_models if pm.code.lower() == needle_l), None)
    if not model:
        model = next(
            (pm for pm in all_models if str((pm.config_json or {}).get("short_code") or "").strip().lower() == needle_l),
            None,
        )
    if not model:
        raise HTTPException(status_code=404, detail=f"Model '{model_id}' not found")

    m_res = await db.execute(select(Merchant).where(Merchant.id == model.merchant_id))
    merchant = m_res.scalar_one()
    return model, merchant


def _resolve_lang(
    *,
    cross_border_mode: bool,
    requested_lang: str | None,
    accept_language: str | None,
    supported_langs: list[str],
) -> LangCode:
    candidates: list[str] = []
    if requested_lang:
        candidates.append(requested_lang.strip().lower()[:2])
    elif accept_language:
        for part in accept_language.split(","):
            code = part.split(";")[0].strip().lower()[:2]
            if code:
                candidates.append(code)

    for cand in candidates:
        if cand in supported_langs and cand in ("zh", "en", "de"):
            return cand  # type: ignore[return-value]

    return "en" if cross_border_mode else "zh"


def _effective_compliance(config: dict[str, Any], merchant: Merchant) -> str:
    explicit = config.get("channel_compliance_profile")
    if explicit in ("AMAZON_PURE_SUPPORT", "STANDARD_DIRECT"):
        return str(explicit)
    return "AMAZON_PURE_SUPPORT" if merchant.cross_border_mode else "STANDARD_DIRECT"


def _sanitize_cross_border_config(
    config: dict[str, Any],
    merchant: Merchant,
    *,
    preview: bool = False,
) -> dict[str, Any]:
    out = copy.deepcopy(config)
    compliance = _effective_compliance(out, merchant)
    out["channel_compliance_profile"] = compliance

    deploy_cfg = merchant.deploy_config_json or {}
    comp_opts = out.get("compliance_options") or deploy_cfg.get("compliance_options") or {}
    hide_links = bool(comp_opts.get("hide_external_links", compliance == "AMAZON_PURE_SUPPORT"))
    force_multilang = bool(comp_opts.get("force_multilang", compliance == "AMAZON_PURE_SUPPORT"))
    show_no_return = bool(comp_opts.get("show_no_return_notice", True))
    out["compliance_options"] = {
        "hide_external_links": hide_links,
        "force_multilang": force_multilang,
        "show_no_return_notice": show_no_return,
    }

    raw_batches = out.get("batches", [])
    cleaned_batches: list[dict[str, Any]] = []
    for batch in raw_batches:
        batch_confirmed_at = (
            batch.get("content_confirmed_at")
            if "content_confirmed_at" in batch
            else out.get("content_confirmed_at")
        )
        if not preview and (not batch.get("is_active", True) or not batch_confirmed_at):
            continue
        if preview and batch.get("draft_content"):
            batch["content"] = batch["draft_content"]
        batch.pop("draft_content", None)
        content = batch.get("content") or {}
        if force_multilang:
            langs = list(content.get("supported_langs") or ["zh", "en"])
            for lc in ("zh", "en", "de"):
                if lc not in langs:
                    langs.append(lc)
            content["supported_langs"] = langs
            batch["content"] = content
        if compliance == "AMAZON_PURE_SUPPORT" or hide_links:
            for step in content.get("steps", []):
                step["consumable_reorder"] = None
        cleaned_batches.append(batch)
    out["batches"] = cleaned_batches

    if compliance == "AMAZON_PURE_SUPPORT" or hide_links:
        for sp in out.get("spares", []):
            sp["reorder_url"] = None
        if isinstance(out.get("emergency_contact"), dict):
            out["emergency_contact"].pop("wechat", None)
            if compliance == "AMAZON_PURE_SUPPORT" and out["emergency_contact"].get("email"):
                out["emergency_contact"].pop("phone", None)

    if isinstance(out.get("emergency_contact"), dict):
        if show_no_return:
            out["emergency_contact"].setdefault(
                "no_return_notice",
                "小件缺损支持凭核销码免费直补，无需整机拆机或寄回",
            )
        else:
            out["emergency_contact"].pop("no_return_notice", None)
    return out


def _build_claim_response(
    ticket: ClaimTicket,
    model: ProductModel,
    merchant: Merchant,
    lang: LangCode = "zh",
) -> H5ClaimResponse:
    cfg = model.config_json or {}
    product_name = cfg.get("product_name") or {"zh": model.code, "en": model.code}
    is_amazon = effective_model_compliance(cfg, merchant) == "AMAZON_PURE_SUPPORT"

    if lang == "de":
        return_guide = "Öffnen Sie Ihre Bestellungen (z.B. Amazon -> Verkäufer kontaktieren) und fügen Sie diesen Code ein."
        copy_text = (
            f"[Service-Code: {ticket.code}] Modell {model.code} | "
            f"Ersatzteil: {ticket.part_name} (Belegfoto gespeichert, kein Komplett-Rückversand nötig)."
        )
    elif lang == "en":
        return_guide = (
            "Open your Amazon Orders -> Contact Seller (or your original store order chat) and paste this code — no need to return the whole unit."
            if is_amazon
            else "Open your original order chat and paste this code to confirm fast replacement dispatch."
        )
        copy_text = (
            f"[Parts Support Code: {ticket.code}] Model {model.code} | "
            f"Requested Part: {ticket.part_name} (Photo saved, avoid whole-unit return)."
        )
    else:
        return_guide = (
            "请打开购买店铺订单页 →【联系卖家】粘贴发送上方口令，由品牌官方客服核实补寄。"
            if is_amazon
            else "打开您下单的购物 App（淘宝/京东/拼多多）→【我的订单】→【联系卖家】粘贴发送上方口令即可，不用退回整机。"
        )
        copy_text = (
            f"【售后补发核销口令: {ticket.code}】型号 {model.code}，"
            f"申请补发配件：{ticket.part_name}（已附现场照片，无需退整机）。"
        )

    return H5ClaimResponse(
        id=ticket.id,
        code=ticket.code,
        merchant_id=ticket.merchant_id,
        model_id=ticket.model_id,
        model_code=model.code,
        product_name=product_name,
        part_name=ticket.part_name,
        fault_trace=ticket.fault_trace,
        photo_url=ticket.photo_url,
        status=ticket.status,  # type: ignore[arg-type]
        outcome=ticket.outcome or "UNVERIFIED",  # type: ignore[arg-type]
        remark=ticket.remark,
        ai_audit_note=ticket.ai_audit_note,
        verified_by=ticket.verified_by,
        verified_at=_ensure_utc_iso(ticket.verified_at),
        created_at=_ensure_utc_iso(ticket.created_at) or "",
        return_channel_guide=return_guide,
        copy_payload_text=copy_text,
        hmac_sig=sign_claim_hmac(ticket.code, ticket.model_id, ticket.part_name),
    )


def _validate_image_bytes(raw: bytes) -> None:
    if not raw:
        raise HTTPException(status_code=400, detail="请先选择并上传现场实拍图片")
    if len(raw) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="图片大小不能超过 2MB")

    is_jpeg = raw[:3] == b"\xff\xd8\xff"
    is_png = raw[:8] == b"\x89PNG\r\n\x1a\n"
    is_webp = raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"
    is_heic = len(raw) >= 12 and raw[4:8] == b"ftyp" and raw[8:12] in (
        b"heic",
        b"heix",
        b"hevc",
        b"hevx",
        b"mif1",
        b"msf1",
    )
    if not (is_jpeg or is_png or is_webp or is_heic):
        raise HTTPException(status_code=400, detail="仅支持 JPEG / PNG / WebP / HEIC 图片格式")


@router.get("/healthz")
def healthz() -> dict[str, Any]:
    return {
        "status": "ok",
        "database": "sqlite+aiosqlite" if "sqlite" in settings.database_url else "postgresql",
        "live_ai_configured": bool(settings.dashscope_api_key.strip() or settings.gemini_api_key.strip()),
    }


@router.get("/g/{model_id}")
def short_entry_redirect(model_id: str, request: Request):
    cleaned_id = model_id.strip()
    if not _SHORT_ENTRY_ID_RE.fullmatch(cleaned_id):
        raise HTTPException(status_code=404, detail="Model short code not found")
    target = f"{settings.public_base_url.rstrip('/')}/s/{quote(cleaned_id, safe='')}"
    if request.url.query:
        target = f"{target}?{request.url.query}"
    return RedirectResponse(url=target, status_code=302)


@router.get("/api/h5/models")
async def list_h5_models(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    rows = (
        await db.execute(
            select(ProductModel, Merchant)
            .join(Merchant, ProductModel.merchant_id == Merchant.id)
            .order_by(ProductModel.id.asc())
        )
    ).all()
    items = []
    for model, merchant in rows:
        cfg = model.config_json or {}
        items.append(
            {
                "id": model.id,
                "merchant_id": merchant.id,
                "merchant_name": merchant.name,
                "code": model.code,
                "name_i18n": cfg.get("product_name") or {"zh": model.code, "en": model.code},
                "brand_name_i18n": cfg.get("brand_name") or {"zh": merchant.name, "en": merchant.name},
                "currency": cfg.get("currency") or merchant.currency,
                "unit_save_cost": get_model_unit_return_loss(model, merchant),
                "cross_border_mode": merchant.cross_border_mode,
                "compliance_profile": _effective_compliance(cfg, merchant),
            }
        )
    return {"items": items}


@router.get("/api/h5/models/{model_id}")
async def get_h5_model(
    model_id: str,
    lang: LangCode | None = Query(default=None),
    preview: int = Query(default=0),
    accept_language: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    model, merchant = await _find_model_and_merchant(db, model_id)
    config = _sanitize_cross_border_config(model.config_json or {}, merchant, preview=bool(preview == 1))
    is_amazon = config.get("channel_compliance_profile") == "AMAZON_PURE_SUPPORT"
    batches = config.get("batches", [])
    if preview != 1 and not batches:
        raise HTTPException(
            status_code=403,
            detail="该机型说明书尚未完成厂家官方发布授权，请商家登录后台核对并确认发布（内部预览请携带 ?preview=1）",
        )
    supported_langs = (
        (batches[0].get("content") or {}).get("supported_langs", ["zh", "en"])
        if batches
        else ["zh", "en"]
    )
    effective_lang = _resolve_lang(
        cross_border_mode=is_amazon,
        requested_lang=lang,
        accept_language=accept_language,
        supported_langs=supported_langs,
    )
    return {
        "id": model.id,
        "merchant_id": merchant.id,
        "merchant_name": merchant.name,
        "code": model.code,
        "currency": merchant.currency,
        "cross_border_mode": is_amazon,
        "effective_lang": effective_lang,
        "ai_live_enabled": bool(settings.dashscope_api_key.strip() or settings.gemini_api_key.strip()),
        "config": config,
    }


@router.get("/api/h5/models/{model_id}/sticker.svg")
async def get_h5_model_sticker_svg(
    model_id: str,
    size: str = Query(default="50x30", pattern="^(50x30|60x40)$"),
    lang: LangCode | None = Query(default=None),
    batch: str | None = Query(default=None),
    download: int = Query(default=0),
    db: AsyncSession = Depends(get_db),
) -> Response:
    model, merchant = await _find_model_and_merchant(db, model_id)
    svg_text = render_model_sticker_svg(
        model,
        merchant,
        batch_code=batch,
        size_preset=size,
        lang=lang,
    )
    headers = {
        "Cache-Control": "no-store",
        "Content-Security-Policy": "default-src 'none'; sandbox",
        "X-Content-Type-Options": "nosniff",
    }
    if download == 1:
        headers["Content-Disposition"] = f'attachment; filename="sticker-{model.id}-{size}.svg"'
    return Response(content=svg_text, media_type="image/svg+xml", headers=headers)


@router.post("/api/h5/events", status_code=201)
async def create_h5_event(
    req: H5EventRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    model, _merchant = await _find_model_and_merchant(db, req.model_id)
    if req.event_type == "SCAN" and is_bot_user_agent(request.headers.get("user-agent")):
        return {
            "id": None,
            "ignored": True,
            "reason": "bot_ua",
            "merchant_id": model.merchant_id,
            "model_id": model.id,
            "event_type": req.event_type,
            "fault_id": None,
            "created_at": _ensure_utc_iso(datetime.now(timezone.utc)),
        }

    device_fp = _extract_device_fp(request, req.device_fp_hash)
    ev = TelemetryEvent(
        merchant_id=model.merchant_id,
        model_id=model.id,
        event_type=req.event_type,
        fault_id=req.fault_id.strip() if req.fault_id else None,
        device_fp_hash=device_fp,
    )
    db.add(ev)
    await db.commit()
    await db.refresh(ev)
    return {
        "id": ev.id,
        "merchant_id": ev.merchant_id,
        "model_id": ev.model_id,
        "event_type": ev.event_type,
        "fault_id": ev.fault_id,
        "device_fp_hash": ev.device_fp_hash,
        "created_at": _ensure_utc_iso(ev.created_at),
    }


@router.post("/api/h5/upload")
async def upload_h5_photo(
    request: Request,
    file: UploadFile = File(...),
) -> dict[str, Any]:
    if not soft_limiter.allow_upload(get_client_ip(request)):
        raise HTTPException(status_code=429, detail="上传过于频繁，请稍后再试")
    allowed_mimes = {
        "image/jpeg",
        "image/jpg",
        "image/png",
        "image/webp",
        "image/heic",
        "image/heif",
        "application/octet-stream",
    }
    if file.content_type and file.content_type.lower() not in allowed_mimes:
        raise HTTPException(status_code=400, detail=f"不支持的文件类型: {file.content_type}")

    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(256 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > settings.max_upload_bytes:
            raise HTTPException(status_code=413, detail="图片大小不能超过 2MB")
        chunks.append(chunk)
    raw = b"".join(chunks)
    _validate_image_bytes(raw)

    try:
        img = Image.open(io.BytesIO(raw))
        img = ImageOps.exif_transpose(img).convert("RGB")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"图片文件损坏或格式不受支持: {exc}") from exc

    if max(img.width, img.height) > 1280:
        img.thumbnail((1280, 1280), Image.Resampling.LANCZOS)

    out_buf = io.BytesIO()
    img.save(out_buf, format="JPEG", quality=85)
    jpeg_bytes = out_buf.getvalue()
    if len(jpeg_bytes) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="压缩后图片仍超过 2MB 限制")

    filename = f"claim_{uuid.uuid4().hex[:16]}.jpg"
    (UPLOAD_DIR / filename).write_bytes(jpeg_bytes)
    url = f"/uploads/{filename}"
    return {
        "photo_url": url,
        "url": url,
        "size_bytes": len(jpeg_bytes),
    }


@router.post("/api/h5/claims", status_code=201, response_model=H5ClaimResponse)
async def create_h5_claim(
    req: H5ClaimCreateRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    lang: LangCode | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> H5ClaimResponse:
    if not soft_limiter.allow_claim(get_client_ip(request)):
        raise HTTPException(status_code=429, detail="提交过于频繁，请稍后再试")
    photo_url = (req.photo_url or "").strip()
    if not photo_url or not photo_url.startswith(ALLOWED_IMAGE_PREFIXES) or _resolve_local_image_path(photo_url) is None:
        raise HTTPException(status_code=400, detail="photo_url 不能为空，必须先上传本站有效的现场实拍照片")

    model, merchant = await _find_model_and_merchant(db, req.model_id)
    part_name = (req.part_name or "").strip() or "现场实拍待核配件"
    fault_trace = req.fault_trace.strip() if req.fault_trace else None
    cfg = model.config_json or {}
    is_amazon = effective_model_compliance(cfg, merchant) == "AMAZON_PURE_SUPPORT"
    effective_lang: LangCode = lang or ("en" if is_amazon else "zh")
    prod_name_map = cfg.get("product_name") or {}
    prod_name = str(prod_name_map.get(effective_lang) or prod_name_map.get("zh") or model.code)

    client_ip = get_client_ip(request)
    audit = await audit_claim_photo(
        photo_url,
        model_code=model.code,
        product_name=prod_name,
        part_name=part_name,
        fault_trace=fault_trace,
        lang=effective_lang,
        allow_live_fn=lambda: soft_limiter.allow_ai_live(client_ip),
    )
    if not audit["approved"]:
        raise HTTPException(status_code=400, detail=audit["reject_reason"])

    device_fp = _extract_device_fp(request, req.device_fp_hash)
    spare_cost = resolve_spare_part_cost(cfg, part_name, req.part_sku)
    loss_avoided = get_model_unit_return_loss(model, merchant)

    ticket: ClaimTicket | None = None
    for _attempt in range(10):
        candidate_code = generate_short_code()
        exists_row = (
            await db.execute(select(ClaimTicket.id).where(ClaimTicket.code == candidate_code))
        ).scalar_one_or_none()
        if exists_row:
            continue
        draft_ticket = ClaimTicket(
            id=str(uuid.uuid4()),
            merchant_id=model.merchant_id,
            model_id=model.id,
            code=candidate_code,
            part_name=part_name,
            fault_trace=fault_trace,
            photo_url=photo_url,
            status="PENDING",
            ai_audit_note=audit.get("ai_audit_note"),
            device_fp_hash=device_fp,
            spare_part_cost=spare_cost,
            return_loss_avoided=loss_avoided,
            outcome="UNVERIFIED",
        )
        db.add(draft_ticket)
        try:
            await db.commit()
            await db.refresh(draft_ticket)
            ticket = draft_ticket
            break
        except IntegrityError:
            await db.rollback()
            continue

    if ticket is None:
        raise HTTPException(status_code=503, detail="系统生成口令繁忙，请稍后重试")

    deploy_cfg = merchant.deploy_config_json or {}
    triggers = deploy_cfg.get("webhook_triggers") or {}
    if merchant.notify_webhook_url and triggers.get("claim_created", True):
        extra_parts = [p for p in [ticket.fault_trace, ticket.ai_audit_note] if p]
        background_tasks.add_task(
            send_webhook_notification,
            merchant.notify_webhook_url,
            platform=deploy_cfg.get("webhook_platform", "wecom"),
            title="买家提交免费补件核销单",
            model_code=model.code,
            voucher_no=ticket.code,
            part_or_reason=ticket.part_name,
            verify_url=f"{settings.admin_base_url.rstrip('/')}/?code={ticket.code}",
            extra_note=" | ".join(extra_parts),
        )

    return _build_claim_response(ticket, model, merchant, lang=effective_lang)


@router.get("/api/h5/claims/{code}", response_model=H5ClaimResponse)
async def get_h5_claim(
    code: str,
    lang: LangCode | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> H5ClaimResponse:
    normalized = code.strip().upper()
    if not normalized:
        raise HTTPException(status_code=404, detail="Claim code not found")

    res = await db.execute(select(ClaimTicket).where(ClaimTicket.code == normalized))
    ticket = res.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail=f"Claim '{normalized}' not found")

    model, merchant = await _find_model_and_merchant(db, ticket.model_id)
    is_amazon = effective_model_compliance(model.config_json or {}, merchant) == "AMAZON_PURE_SUPPORT"
    effective_lang: LangCode = lang or ("en" if is_amazon else "zh")
    return _build_claim_response(ticket, model, merchant, lang=effective_lang)


@router.post("/api/h5/ai-assist", response_model=H5AiAssistResponse)
async def h5_ai_assist(
    req: H5AiAssistRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    accept_language: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> H5AiAssistResponse:
    model, merchant = await _find_model_and_merchant(db, req.model_id)
    config = _sanitize_cross_border_config(model.config_json or {}, merchant)
    is_amazon = config.get("channel_compliance_profile") == "AMAZON_PURE_SUPPORT"
    batches = config.get("batches", [])
    supported_langs = (
        (batches[0].get("content") or {}).get("supported_langs", ["zh", "en"])
        if batches
        else ["zh", "en"]
    )
    effective_lang = _resolve_lang(
        cross_border_mode=is_amazon,
        requested_lang=req.lang,
        accept_language=accept_language,
        supported_langs=supported_langs,
    )
    client_ip = get_client_ip(request)
    result = await answer_with_model_config(
        config,
        question=req.question.strip(),
        step_id=req.step_id,
        lang=effective_lang,
        allow_live_fn=lambda: soft_limiter.allow_ai_live(client_ip),
    )
    deploy_cfg = merchant.deploy_config_json or {}
    triggers = deploy_cfg.get("webhook_triggers") or {}
    if result.status == "HAZARD_ABORT" and merchant.notify_webhook_url and triggers.get("high_risk_fault", True):
        background_tasks.add_task(
            send_webhook_notification,
            merchant.notify_webhook_url,
            platform=deploy_cfg.get("webhook_platform", "wecom"),
            title="高频高危操作安全熔断告警",
            model_code=model.code,
            voucher_no="HAZARD",
            part_or_reason=req.question.strip()[:100],
            verify_url=f"{settings.public_base_url.rstrip('/')}/s/{model.id}",
            extra_note="买家提问触发强电/拆机/高温高危关键词，已拦截并弹出官方专线",
        )
    return result


@router.post("/api/h5/step-inspect", response_model=H5StepInspectResponse)
async def h5_step_inspect(
    req: H5StepInspectRequest,
    request: Request,
    accept_language: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> H5StepInspectResponse:
    photo_url = (req.photo_url or "").strip()
    if not photo_url or not photo_url.startswith(ALLOWED_IMAGE_PREFIXES) or _resolve_local_image_path(photo_url) is None:
        raise HTTPException(status_code=400, detail="photo_url 不能为空，必须先上传本站有效的现场实拍照片")

    model, merchant = await _find_model_and_merchant(db, req.model_id)
    config = _sanitize_cross_border_config(model.config_json or {}, merchant, preview=False)
    is_amazon = config.get("channel_compliance_profile") == "AMAZON_PURE_SUPPORT"
    batches = config.get("batches", [])
    supported_langs = (
        (batches[0].get("content") or {}).get("supported_langs", ["zh", "en"])
        if batches
        else ["zh", "en"]
    )
    effective_lang = _resolve_lang(
        cross_border_mode=is_amazon,
        requested_lang=req.lang,
        accept_language=accept_language,
        supported_langs=supported_langs,
    )
    _extract_device_fp(request, req.device_fp_hash)
    client_ip = get_client_ip(request)
    return await inspect_step_photo(
        config,
        model_code=model.code,
        step_id=req.step_id,
        photo_url=photo_url,
        lang=effective_lang,
        allow_live_fn=lambda: soft_limiter.allow_ai_live(client_ip),
        include_draft=False,
    )
