from __future__ import annotations

import copy
from datetime import datetime, timezone
import hashlib
import hmac
import io
import re
from typing import Any
from urllib.parse import quote
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Header, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import JSONResponse, RedirectResponse
from PIL import Image, ImageOps
import pillow_heif
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.notify_webhook import send_webhook_notification
from app.core.config import UPLOAD_DIR, settings
from app.core.database import get_db
from app.core.security import generate_short_code, sign_claim_hmac
from app.core.soft_limiter import get_client_ip, soft_limiter
from app.models.db_models import ClaimTicket, Merchant, ProductModel, Publication, TelemetryEvent
from app.schemas.api_schemas import (
    H5AiAssistRequest,
    H5AiAssistResponse,
    H5ClaimCreateRequest,
    H5ClaimResponse,
    H5EventRequest,
    H5StepInspectRequest,
    H5StepInspectResponse,
    H5VerifyActionRequest,
    LangCode,
)
from app.services.ai_assist_svc import (
    _resolve_local_image_path,
    answer_with_model_config,
    audit_claim_photo,
    inspect_step_photo,
    is_hazard,
)
from app.services.claim_eligibility_svc import evaluate_claim_eligibility
from app.services.ling_svc import answer_public, attach_support_proofs
from app.services.ling_llm_svc import answer_public_with_llm, get_ai_runtime_status
from app.services.merchant_svc import (
    effective_model_compliance,
    get_model_unit_return_loss,
    is_bot_user_agent,
    resolve_spare_part_cost,
)
from app.services.official_state_svc import (
    VALID_CHANNELS,
    evaluate_snapshot_live_validity,
    raise_for_unavailable_state,
    resolve_official_product_state,
    resolve_trusted_channel_and_slice,
)
from app.services.release_svc import read_authorized_media_bytes, read_public_published_bundle
from app.services.source_inbox_svc import resolve_entry_to_model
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

    # E1: Resolve via permanent T06 product_entries registry first (retired entries return 410).
    via_entry = await resolve_entry_to_model(db, needle)
    if via_entry is not None:
        _entry, model, merchant = via_entry
        return model, merchant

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


def _is_batch_published(batch: dict[str, Any]) -> bool:
    return batch.get("is_active") is True and bool(str(batch.get("content_confirmed_at") or "").strip())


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

    if preview and isinstance(out.get("draft_commercials"), dict):
        dc = out["draft_commercials"]
        for key in ("spares", "emergency_contact", "service_commitments", "safety_notice_preset", "safety_notice_custom"):
            if key in dc and dc[key] is not None:
                out[key] = copy.deepcopy(dc[key])
    out.pop("draft_commercials", None)
    if not preview:
        out.pop("unit_return_loss", None)
        out.pop("loss_confirmed_by", None)
        out.pop("content_confirmed_at", None)
        for part in out.get("spares") or []:
            if isinstance(part, dict):
                part.pop("part_cost", None)
                part.pop("spare_part_cost", None)

    raw_batches = out.get("batches", [])
    cleaned_batches: list[dict[str, Any]] = []
    for batch in raw_batches:
        if not preview and not _is_batch_published(batch):
            continue
        if preview:
            if isinstance(batch.get("draft_meta"), dict):
                dm = batch["draft_meta"]
                if dm.get("batch_code"):
                    batch["batch_code"] = dm["batch_code"]
                if dm.get("batch_label_i18n"):
                    batch["batch_label_i18n"] = dm["batch_label_i18n"]
                if "batch_thumb_url" in dm and dm["batch_thumb_url"] is not None:
                    batch["batch_thumb_url"] = dm["batch_thumb_url"]
            if batch.get("draft_content"):
                batch["content"] = batch["draft_content"]
        batch.pop("draft_content", None)
        batch.pop("draft_meta", None)
        batch.pop("draft_version_no", None)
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

    has_eligible_free_spare = any(
        isinstance(sp, dict) and sp.get("allow_free_claim") is True
        for sp in (out.get("spares") or [])
    )

    if compliance == "AMAZON_PURE_SUPPORT" or hide_links:
        for sp in out.get("spares", []):
            sp["reorder_url"] = None
        if isinstance(out.get("emergency_contact"), dict):
            out["emergency_contact"].pop("wechat", None)
            if compliance == "AMAZON_PURE_SUPPORT" and out["emergency_contact"].get("email"):
                out["emergency_contact"].pop("phone", None)

    if isinstance(out.get("emergency_contact"), dict):
        # Never fabricate a default free-replacement promise when policy or explicit notice is absent.
        if not show_no_return or not has_eligible_free_spare:
            out["emergency_contact"].pop("no_return_notice", None)
    return out


def _narrow_config_to_batch(
    config: dict[str, Any],
    *,
    batch_code: str | None = None,
    guide_id: str | None = None,
) -> tuple[dict[str, Any], bool]:
    """Return (scoped_config, is_ambiguous). Never aggregate steps/faults across multiple batches."""
    batches = list(config.get("batches") or [])
    if not batches:
        return config, False
    gid = (guide_id or "").strip()
    bcode = (batch_code or "").strip().lower()
    selected: dict[str, Any] | None = None
    if gid:
        selected = next((b for b in batches if str(b.get("guide_id") or "") == gid), None)
    elif bcode:
        selected = next((b for b in batches if str(b.get("batch_code") or "").strip().lower() == bcode), None)
    elif len(batches) == 1:
        selected = batches[0]
    else:
        return {**config, "batches": []}, True

    if selected is None:
        return {**config, "batches": []}, True
    return {**config, "batches": [selected]}, False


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
        return_guide = (
            "Öffnen Sie Ihre Amazon-Bestellung und teilen Sie dem Verkäufer den Code mit."
            if is_amazon
            else "Senden Sie den Code im Chat Ihrer ursprünglichen Bestellung an den Verkäufer."
        )
        copy_text = f"Service-Code {ticket.code} · {model.code} · {ticket.part_name}. Bitte prüfen Sie die nächsten Schritte und die Kosten."
    elif lang == "en":
        return_guide = (
            "Open your Amazon order, select Contact Seller and send this code."
            if is_amazon
            else "Send this code to the seller in your original order chat."
        )
        copy_text = f"Support code {ticket.code} · {model.code} · {ticket.part_name}. Please confirm the next steps and any costs."
    else:
        return_guide = (
            "请从亚马逊原订单联系卖家，发送口令核实处理进度和费用。"
            if is_amazon
            else "请回到原购买渠道的订单会话，向店铺发送口令核实处理进度和费用。"
        )
        copy_text = f"售后口令 {ticket.code} · {model.code} · {ticket.part_name}。请帮我核实处理方式和费用。"

    fb = ticket.financial_basis if isinstance(ticket.financial_basis, dict) else {}
    cost_promise = str(fb.get("cost_promise") or "unknown")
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
        outcome_at=_ensure_utc_iso(ticket.outcome_at),
        publication_id=ticket.publication_id,
        policy_ref=ticket.policy_ref,
        cost_promise=cost_promise,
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
    ai_runtime = get_ai_runtime_status()
    return {
        "status": "ok",
        "database": "sqlite+aiosqlite" if "sqlite" in settings.database_url else "postgresql",
        "live_ai_configured": ai_runtime["configured"],
        "ai_runtime": ai_runtime,
    }


def _v1_scene_to_allowed_events(scene: str) -> set[str]:
    sc = (scene or "").strip().lower()
    if sc in ("install", "unboxing_install", "setup", "installation"):
        return {"SCAN", "INSTALL_DONE", "REORDER_CLICK"}
    if sc in ("fault", "fault_diagnosis", "troubleshooting", "repair"):
        return {"SCAN", "FAULT_SOLVED", "REORDER_CLICK"}
    return {"SCAN", "REORDER_CLICK"}


@router.get("/g/{model_id}")
async def short_entry_redirect(
    model_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    cleaned_id = model_id.strip()
    if not _SHORT_ENTRY_ID_RE.fullmatch(cleaned_id):
        raise HTTPException(status_code=404, detail="Model short code not found")
    state = await resolve_official_product_state(db, model_id_or_code=cleaned_id)
    if state.status == "entry_retired":
        raise HTTPException(status_code=410, detail="该二维码入口已停用")
    dest_id = state.model.id if state.model is not None else cleaned_id
    target = f"{settings.public_base_url.rstrip('/')}/s/{quote(dest_id, safe='')}"
    if state.status == "v1_published":
        target = f"{target}/tasks"
    qp = dict(request.query_params)
    qp.pop("entry", None)
    qp.pop("sample_receipt", None)
    if qp.get("batch") and state.status == "v1_published" and state.entry:
        from app.services.sample_scan import records, receipt
        recent = await records(db, state, qp["batch"])
        code = receipt(recent[0]) if recent else ""
        if code:
            qp["sample_receipt"] = code
    if (
        state.entry is not None
        and state.entry.token_key
        and (state.status == "v1_published" or state.entry.token_key != dest_id.lower())
    ):
        qp["entry"] = state.entry.token_key
    if qp:
        from urllib.parse import urlencode
        target = f"{target}?{urlencode(qp)}"
    return RedirectResponse(url=target, status_code=302, headers={"Cache-Control": "no-store"})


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
        state = await resolve_official_product_state(db, model_id_or_code=model.id)
        if state.status == "v1_published" and state.snapshot is not None:
            validity = await evaluate_snapshot_live_validity(
                db, merchant=merchant, pm=model, snap=state.snapshot, require_all_members_valid=False
            )
            if validity.whole_product_blocked:
                continue
            cfg = model.config_json or {}
            comp = _effective_compliance(cfg, merchant)
            items.append(
                {
                    "id": model.id,
                    "merchant_id": merchant.id,
                    "merchant_name": merchant.name,
                    "code": model.code,
                    "read_mode": "v1",
                    "release_no": int(state.publication.release_no) if (state.publication and state.publication.release_no is not None) else None,
                    "name_i18n": cfg.get("product_name") or {"zh": model.code, "en": model.code},
                    "brand_name_i18n": cfg.get("brand_name") or {"zh": merchant.name, "en": merchant.name},
                    "currency": cfg.get("currency") or merchant.currency,
                    "cross_border_mode": comp == "AMAZON_PURE_SUPPORT",
                    "compliance_profile": comp,
                }
            )
        elif state.status == "legacy_published":
            cfg = _sanitize_cross_border_config(model.config_json or {}, merchant, preview=False)
            if not cfg.get("batches"):
                continue
            items.append(
                {
                    "id": model.id,
                    "merchant_id": merchant.id,
                    "merchant_name": merchant.name,
                    "code": model.code,
                    "read_mode": "legacy",
                    "name_i18n": cfg.get("product_name") or {"zh": model.code, "en": model.code},
                    "brand_name_i18n": cfg.get("brand_name") or {"zh": merchant.name, "en": merchant.name},
                    "currency": cfg.get("currency") or merchant.currency,
                    "cross_border_mode": merchant.cross_border_mode,
                    "compliance_profile": _effective_compliance(cfg, merchant),
                }
            )
    return {"items": items}


@router.get("/api/h5/models/{model_id}")
async def get_h5_model(
    model_id: str,
    response: Response,
    lang: LangCode | None = Query(default=None),
    entry: str | None = Query(default=None),
    variant: str | None = Query(default=None),
    preview: int = Query(default=0),
    accept_language: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _ = preview  # Public endpoint strictly ignores anonymous preview flags.
    state = await resolve_official_product_state(db, model_id_or_code=model_id, entry_code=entry)
    raise_for_unavailable_state(state)
    assert state.model is not None and state.merchant is not None
    model, merchant = state.model, state.merchant

    if state.status == "v1_published":
        response.headers["Cache-Control"] = "no-store"
        eff_entry = entry or (state.entry.token_key if state.entry is not None else None)
        pub_view = await read_public_published_bundle(
            db,
            token_or_id=model.id,
            entry_code=eff_entry,
            requested_lang=lang,
            requested_variant=variant,
        )
        locked_ch = pub_view["locked_channel"]
        is_amazon = locked_ch == "AMAZON_PURE_SUPPORT"
        supported_langs = pub_view.get("supported_langs") or ["zh", "en"]
        effective_lang = _resolve_lang(
            cross_border_mode=is_amazon,
            requested_lang=lang or pub_view.get("lang"),
            accept_language=accept_language,
            supported_langs=supported_langs,
        )
        raw_cfg = model.config_json or {}
        # Return strictly safe V1 envelope — NEVER expose legacy config_json batches/steps/faults!
        return {
            "id": model.id,
            "merchant_id": merchant.id,
            "merchant_name": merchant.name,
            "code": model.code,
            "currency": raw_cfg.get("currency") or merchant.currency,
            "cross_border_mode": is_amazon,
            "effective_lang": effective_lang,
            "ai_live_enabled": bool(settings.dashscope_api_key.strip() or settings.gemini_api_key.strip()),
            "read_mode": "v1",
            "has_published_snapshot": True,
            "event_id": pub_view["event_id"],
            "release_no": pub_view["release_no"],
            "locked_channel": locked_ch,
            "support_contact": pub_view.get("support_contact") or state.support_contact,
            "config": {
                "short_code": model.id,
                "product_name": raw_cfg.get("product_name") or {"zh": model.code, "en": model.code},
                "brand_name": raw_cfg.get("brand_name") or {"zh": merchant.name, "en": merchant.name},
                "channel_compliance_profile": locked_ch,
                "compliance_options": {
                    "hide_external_links": is_amazon,
                    "force_multilang": is_amazon,
                    "show_no_return_notice": False,
                },
                "batches": [],
                "spares": [],
                "emergency_contact": pub_view.get("support_contact") or {},
                "service_commitments": [],
            },
        }

    # Legacy published product (never switched to V1)
    config = _sanitize_cross_border_config(model.config_json or {}, merchant, preview=False)
    is_amazon = config.get("channel_compliance_profile") == "AMAZON_PURE_SUPPORT"
    batches = config.get("batches", [])
    if not batches:
        raise HTTPException(
            status_code=403,
            detail="该机型说明书尚未完成厂家官方发布授权，公开扫码暂不可访问",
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
        "read_mode": "legacy",
        "has_published_snapshot": False,
        "config": config,
    }


@router.get("/api/h5/models/{model_id}/published")
async def get_h5_model_published_snapshot(
    model_id: str,
    response: Response,
    target: str | None = Query(default=None),
    entry: str | None = Query(default=None),
    lang: str | None = Query(default=None),
    variant: str | None = Query(default=None),
    pack: str | None = Query(default=None),
    spec: str | None = Query(default=None),
    audience_key: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Unified V1 public readback with channel locking, 5D scope narrowing, field whitelist & live validity check."""
    response.headers["Cache-Control"] = "no-store"
    view = await read_public_published_bundle(
        db,
        token_or_id=model_id,
        target=target,
        entry_code=entry,
        requested_lang=lang,
        requested_variant=variant,
        requested_pack=pack,
        requested_spec=spec,
        requested_audience_key=audience_key,
    )
    attach_support_proofs(view, entry=entry, lang=lang, variant=variant, pack=pack, spec=spec)
    return view


@router.post("/api/h5/models/{model_id}/verify-action")
async def verify_h5_action(
    model_id: str,
    req: H5VerifyActionRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Lightweight server-side live validity check BEFORE every controlled consumer action (P0-R1)."""
    response.headers["Cache-Control"] = "no-store"
    eff_entry = (req.entry_code or "").strip() or None
    state = await resolve_official_product_state(
        db,
        model_id_or_code=model_id,
        entry_code=eff_entry,
    )
    raise_for_unavailable_state(state)
    assert state.model is not None and state.merchant is not None

    if state.status == "legacy_published":
        return {
            "valid": True,
            "read_mode": "legacy",
            "product_id": state.model.id,
            "event_id": None,
            "support_contact": state.support_contact,
        }

    assert state.publication is not None and state.snapshot is not None
    cur_ev = state.publication.event_id
    if req.event_id and req.event_id.strip() != cur_ev:
        return {
            "valid": False,
            "reason_code": "version_changed",
            "message": "该产品指南已发布新版本，请重新核对当前操作步骤。",
            "current_event_id": cur_ev,
            "release_no": state.publication.release_no,
            "must_reload": True,
            "support_contact": state.support_contact,
        }

    pub_view = await read_public_published_bundle(
        db,
        token_or_id=state.model.id,
        entry_code=eff_entry or (state.entry.token_key if state.entry is not None else None),
        requested_lang=req.lang,
        requested_variant=req.variant,
        requested_pack=req.pack,
        requested_spec=req.spec,
        requested_audience_key=req.audience_key if req.action != "switch_scope" else None,
    )

    if pub_view["event_id"] != cur_ev:
        return {
            "valid": False,
            "reason_code": "version_changed",
            "message": "该产品指南已发布新版本，请重新核对当前操作步骤。",
            "current_event_id": pub_view["event_id"],
            "release_no": pub_view.get("release_no"),
            "must_reload": True,
            "support_contact": pub_view.get("support_contact") or state.support_contact,
        }

    if req.action in ("start_task", "advance_step", "resume_bookmark", "submit_result", "open_related_task"):
        items = pub_view.get("items") or {}
        if req.task_id and (req.task_id not in items or items[req.task_id].get("item_kind") != "task"):
            return {
                "valid": False,
                "reason_code": "task_invalid",
                "message": "当前任务核准已撤回或不再适用，已停止继续操作。",
                "current_event_id": cur_ev,
                "must_reload": True,
                "support_contact": pub_view.get("support_contact") or state.support_contact,
            }
        task = items.get(req.task_id or "") or {}
        guides = (pub_view.get("directory") or {}).get("targets") or []
        guide = next((g for g in guides if g["item_id"] == req.task_id), None)
        steps = [s["item_id"] for s in guide["steps"]] if guide else []
        has_guide_step = any((items.get(sid, {}).get("payload") or {}).get("guide_kind")
                             for sid in (req.step_id, req.next_step_id) if sid)
        if guide or has_guide_step or (task.get("payload") or {}).get("guide_kind"):
            if (not guide or req.event_id != cur_ev or guide["rev"] != task.get("rev")
                    or any(sid and sid not in steps for sid in (req.step_id, req.next_step_id))
                    or (req.action in ("advance_step", "resume_bookmark", "submit_result") and not req.step_id)
                    or (req.action == "submit_result" and req.step_id != steps[-1])
                    or (req.action == "advance_step" and req.next_step_id
                        and abs(steps.index(req.next_step_id) - steps.index(req.step_id)) != 1)
                    or (guide["kind"] == "professional" and req.action in ("advance_step", "submit_result"))):
                return {"valid": False, "reason_code": "guide_invalid", "current_event_id": cur_ev,
                        "message": "当前版本或步骤不适用，请重新核对指南。", "must_reload": True}
        mode = (task.get("payload") or {}).get("maintenance_mode")
        if req.action in ("advance_step", "resume_bookmark", "submit_result") and (
            mode == "professional" or mode == "self_service" and not req.compatible_confirmed
        ):
            return {"valid": False, "reason_code": "fit_not_confirmed", "message": "先核对耗材适配或联系官方服务"}
        for chk_step in (req.step_id, req.next_step_id):
            if chk_step and (chk_step not in items or items[chk_step].get("item_kind") != "step"):
                return {
                    "valid": False,
                    "reason_code": "step_invalid",
                    "message": "下一步操作内容核准已撤回或已失效，已阻止继续。",
                    "current_event_id": cur_ev,
                    "must_reload": True,
                    "support_contact": pub_view.get("support_contact") or state.support_contact,
                }
        if req.task_id and req.next_step_id:
            t_item = items.get(req.task_id) or {}
            t_step_ids = {
                str(r.get("target_id") or "")
                for r in (t_item.get("refs") or [])
                if isinstance(r, dict) and r.get("slot") == "steps"
            }
            if t_step_ids and req.next_step_id not in t_step_ids:
                return {
                    "valid": False,
                    "reason_code": "step_not_in_task",
                    "message": "目标步骤已不再属于当前任务，请重新加载。",
                    "current_event_id": cur_ev,
                    "must_reload": True,
                    "support_contact": pub_view.get("support_contact") or state.support_contact,
                }

    return {
        "valid": True,
        "read_mode": "v1",
        "product_id": state.model.id,
        "event_id": cur_ev,
        "release_no": pub_view.get("release_no"),
        "locked_channel": pub_view.get("locked_channel"),
        "audience_key": pub_view.get("audience_key"),
        "needs_scope_selection": bool(pub_view.get("needs_scope_selection")),
        "support_contact": pub_view.get("support_contact") or state.support_contact,
    }


@router.get("/api/h5/models/{model_id}/media/{item_id}")
async def get_h5_model_controlled_media(
    model_id: str,
    item_id: str,
    event: str | None = Query(default=None),
    entry: str | None = Query(default=None),
    lang: str | None = Query(default=None),
    variant: str | None = Query(default=None),
    pack: str | None = Query(default=None),
    spec: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Controlled media endpoint re-verifying T18/T14/T08/T07 AND final 5D channel/scope slice on every fetch."""
    mime, raw = await read_authorized_media_bytes(
        db,
        expected_event=event,
        model_id_or_code=model_id,
        item_id=item_id,
        entry_code=entry,
        lang=lang,
        variant=variant,
        pack=pack,
        spec=spec,
    )
    return Response(
        content=raw,
        media_type=mime,
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


@router.get("/api/h5/models/{model_id}/claim-eligibility")
async def get_h5_claim_eligibility(
    model_id: str,
    response: Response,
    lang: LangCode | None = Query(default=None),
    part_sku: str | None = Query(default=None),
    part_ref: str | None = Query(default=None),
    audience_key: str | None = Query(default=None),
    entry: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Read-only E6 claim eligibility check (no ticket created, no internal costs leaked)."""
    response.headers["Cache-Control"] = "no-store"
    state = await resolve_official_product_state(db, model_id_or_code=model_id, entry_code=entry)
    if state.status in ("not_found", "entry_retired"):
        raise HTTPException(status_code=state.http_status, detail=state.detail)
    assert state.model is not None and state.merchant is not None
    if state.status in ("v1_suspended", "v1_corrupted"):
        return {
            "eligible": False,
            "reason_code": "product_suspended" if state.status == "v1_suspended" else "product_unavailable",
            "message": state.detail,
            "cost_promise": "unknown",
            "channel": state.support_contact.get("channel") or "STANDARD_DIRECT",
            "publication_id": None,
            "audience_key": audience_key,
            "part_ref": part_ref,
            "bundle_ref": None,
            "policy_ref": None,
            "claim_mode": "manual_only",
        }
    published_cfg = _sanitize_cross_border_config(state.model.config_json or {}, state.merchant, preview=False)
    return await evaluate_claim_eligibility(
        db,
        model=state.model,
        merchant=state.merchant,
        published_cfg=published_cfg,
        part_sku=part_sku,
        part_ref=part_ref,
        audience_key=audience_key, entry=state.entry, lang=lang,
        raise_on_ineligible=False,
    )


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
    eff_entry = (req.entry_code or "").strip() or None
    state = await resolve_official_product_state(
        db, model_id_or_code=req.model_id, entry_code=eff_entry
    )
    raise_for_unavailable_state(state)
    assert state.model is not None and state.merchant is not None
    model = state.model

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
    pub_id = (req.publication_id or "").strip() or None
    aud_key = (req.audience_key or "").strip() or None
    task_ref = (req.task_ref or "").strip() or None

    if state.status == "v1_published":
        # Strictly require CURRENT active publication_id — old/superseded events are REJECTED (409)!
        if not pub_id or pub_id != model.state_event_id:
            raise HTTPException(
                status_code=409,
                detail="事件关联的发布版本已过期、暂停或无效，拒绝计入正式结果",
            )
        pub_view = await read_public_published_bundle(
            db,
            token_or_id=model.id,
            entry_code=eff_entry or (state.entry.token_key if state.entry is not None else None),
            requested_lang=req.lang,
            requested_variant=req.variant,
            requested_pack=req.pack,
            requested_spec=req.spec,
            requested_audience_key=aud_key,
        )
        if pub_view["event_id"] != pub_id:
            raise HTTPException(status_code=409, detail="正式版本已切换，请重新核验结果")
        aud_key = pub_view.get("audience_key") or aud_key
        if task_ref:
            task_item = (pub_view.get("items") or {}).get(task_ref)
            if task_item is None or task_item.get("item_kind") != "task":
                raise HTTPException(status_code=409, detail="目标任务在当前有效版本中不存在或已撤回")
            payload = task_item.get("payload") or {}
            if payload.get("guide_kind") and req.event_type in ("INSTALL_DONE", "FAULT_SOLVED"):
                target = next((t for t in (pub_view.get("directory") or {}).get("targets", [])
                               if t["item_id"] == task_ref), None)
                if (not target or not target.get("recordable") or not payload.get("recordable")
                        or target["category"] == "manual"):
                    raise HTTPException(422, "该指南仅供阅读或核实，不能计入操作完成")
            mode = payload.get("maintenance_mode")
            if req.event_type in ("INSTALL_DONE", "FAULT_SOLVED") and (
                mode == "professional" or mode == "self_service" and req.result_basis != "user_confirmed_compatible"
            ):
                raise HTTPException(status_code=422, detail="该结果缺少耗材适配确认或仅允许人工处理")
            scene = str((task_item.get("payload") or {}).get("scene") or "")
            allowed_events = _v1_scene_to_allowed_events(scene)
            if req.event_type not in allowed_events:
                raise HTTPException(
                    status_code=422,
                    detail=f"事件类型 {req.event_type} 与任务实际场景 ({scene or 'unknown'}) 不匹配",
                )
        elif req.event_type in ("INSTALL_DONE", "FAULT_SOLVED"):
            raise HTTPException(status_code=422, detail="V1 成功事件必须携带有效的 task_ref")
    elif pub_id is not None:
        # Legacy model should never accept fabricated V1 publication_id
        raise HTTPException(status_code=409, detail="旧版机型不接受无效的 publication_id")

    client_ev_id = (req.client_event_id or "").strip() or None
    # 回滚会使 ORM 对象过期。提前绑定租户和产品，避免冲突重试触发隐式异步查询。
    receipt_query = None
    if client_ev_id is not None:
        receipt_query = select(TelemetryEvent).where(
            TelemetryEvent.merchant_id == model.merchant_id,
            TelemetryEvent.model_id == model.id,
            TelemetryEvent.client_event_id == client_ev_id,
        )
        dup = await db.scalar(receipt_query)
        if dup is not None:
            return _event_receipt(dup, deduplicated=True)

    ev = TelemetryEvent(
        merchant_id=model.merchant_id,
        model_id=model.id,
        event_type=req.event_type,
        fault_id=req.fault_id.strip() if req.fault_id else None,
        device_fp_hash=device_fp,
        publication_id=pub_id,
        audience_key=aud_key,
        task_ref=(req.task_ref or "").strip() or None,
        result_basis=("verified_common_scope" if pub_id and task_ref and not aud_key else (req.result_basis or "").strip() or None),
        client_event_id=client_ev_id,
    )
    db.add(ev)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        if receipt_query is not None:
            dup = await db.scalar(receipt_query)
            if dup is not None:
                return _event_receipt(dup, deduplicated=True)
        raise
    await db.refresh(ev)
    return _event_receipt(ev, deduplicated=False)


def _event_receipt(ev: TelemetryEvent, *, deduplicated: bool) -> dict[str, Any]:
    return {
        "id": ev.id,
        "deduplicated": deduplicated,
        "merchant_id": ev.merchant_id,
        "model_id": ev.model_id,
        "event_type": ev.event_type,
        "fault_id": ev.fault_id,
        "publication_id": ev.publication_id,
        "audience_key": ev.audience_key,
        "task_ref": ev.task_ref,
        "result_basis": ev.result_basis,
        "client_event_id": ev.client_event_id,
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
    response: Response,
    background_tasks: BackgroundTasks,
    lang: LangCode | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> H5ClaimResponse:
    response.headers["Cache-Control"] = "no-store"
    if not soft_limiter.allow_claim(get_client_ip(request)):
        raise HTTPException(status_code=429, detail="提交过于频繁，请稍后再试")
    photo_url = (req.photo_url or "").strip()
    if not photo_url or not photo_url.startswith(ALLOWED_IMAGE_PREFIXES) or _resolve_local_image_path(photo_url) is None:
        raise HTTPException(status_code=400, detail="photo_url 不能为空，必须先上传本站有效的现场实拍照片")

    async def validate():
        state = await resolve_official_product_state(
            db, model_id_or_code=req.model_id, entry_code=(req.entry_code or "").strip() or None
        )
        raise_for_unavailable_state(state)
        assert state.model is not None and state.merchant is not None
        model, merchant = state.model, state.merchant
        eligible = await evaluate_claim_eligibility(
            db, model=model, merchant=merchant, entry=state.entry, lang=lang,
            published_cfg=_sanitize_cross_border_config(model.config_json or {}, merchant, preview=False),
            part_sku=req.part_sku, part_ref=req.part_ref, audience_key=req.audience_key,
            raise_on_ineligible=True,
        )
        if not req.consent:
            raise HTTPException(422, "请先同意将本次照片与说明交给购买店铺处理")
        if eligible.get("publication_id") != req.publication_id or (req.publication_id and (
                not req.entry_code or req.audience_key != eligible.get("audience_key"))):
            raise HTTPException(409, "补件适用范围或发布版本已变，请从原入口重新核对")
        return model, merchant, eligible

    model, merchant, elig = await validate()
    origin = (model.id, merchant.id)
    application_key = hashlib.sha256((req.request_key or photo_url).encode()).hexdigest()
    part_name = (req.part_name or "").strip() or "现场实拍待核配件"
    fault_trace = req.fault_trace.strip() if req.fault_trace else None
    cfg = model.config_json or {}
    is_amazon = effective_model_compliance(cfg, merchant) == "AMAZON_PURE_SUPPORT"
    effective_lang: LangCode = lang or ("en" if is_amazon else "zh")
    prod_name_map = cfg.get("product_name") or {}
    prod_name = str(prod_name_map.get(effective_lang) or prod_name_map.get("zh") or model.code)

    client_ip = get_client_ip(request)
    model_code = model.code
    # 审图期间不占用数据库事务，写入前重新锁定本款和读取最新政策。
    await db.rollback()
    audit = await audit_claim_photo(
        photo_url,
        model_code=model_code,
        product_name=prod_name,
        part_name=part_name,
        fault_trace=fault_trace,
        lang=effective_lang,
        allow_live_fn=lambda: soft_limiter.allow_ai_live(client_ip),
    )
    if not audit["approved"]:
        raise HTTPException(status_code=400, detail=audit["reject_reason"])

    device_fp = _extract_device_fp(request, req.device_fp_hash)
    ticket: ClaimTicket | None = None
    for _attempt in range(10):
        await db.execute(update(ProductModel).where(
            ProductModel.id == origin[0], ProductModel.merchant_id == origin[1],
        ).values(code=ProductModel.code).execution_options(synchronize_session=False))
        db.expire_all()
        model, merchant, current = await validate()
        if (model.id, merchant.id) != origin or current != elig:
            raise HTTPException(409, "审图期间补件资格已变，请重新核对")
        duplicate = await db.scalar(select(ClaimTicket.id).where(
            ClaimTicket.merchant_id == merchant.id, ClaimTicket.model_id == model.id,
            (ClaimTicket.financial_basis["application_key"].as_string() == application_key)
            | (ClaimTicket.photo_url == photo_url),
        ).limit(1))
        if duplicate:
            raise HTTPException(409, "这次申请已有记录，请查看原回执或联系购买店铺，不要重复提交")
        spare_cost = resolve_spare_part_cost(model.config_json or {}, part_name, req.part_sku)
        loss_avoided = get_model_unit_return_loss(model, merchant)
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
            publication_id=elig.get("publication_id"),
            audience_key=elig.get("audience_key"),
            part_ref=elig.get("part_ref"),
            bundle_ref=elig.get("bundle_ref"),
            policy_ref=elig.get("policy_ref"),
            handoff_summary=(req.handoff_summary or "").strip() or None,
            consent_at=datetime.now(timezone.utc),
            financial_basis={
                "application_key": application_key,
                "currency": merchant.currency,
                "unit_return_loss_snapshot": loss_avoided,
                "spare_part_cost_snapshot": spare_cost,
                "cost_promise": elig.get("cost_promise") or "unknown",
                "claim_mode": elig.get("claim_mode") or "policy_claim",
                "policy_ref": elig.get("policy_ref"),
            },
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
            title="买家提交补件申请，请核实处理方式和费用",
            model_code=model.code,
            voucher_no=ticket.code,
            part_or_reason=ticket.part_name,
            verify_url=f"{settings.admin_base_url.rstrip('/')}/?code={ticket.code}",
            extra_note=" | ".join(extra_parts),
        )

    return _build_claim_response(ticket, model, merchant, lang=effective_lang)


@router.get("/api/h5/claims/{code}", response_model=H5ClaimResponse | dict[str, str])
async def get_h5_claim(
    code: str,
    response: Response,
    lang: LangCode | None = Query(default=None),
    receipt: str | None = Header(default=None, alias="X-AK-Claim"),
    db: AsyncSession = Depends(get_db),
) -> H5ClaimResponse | dict[str, str]:
    response.headers["Cache-Control"] = "no-store"
    normalized = code.strip().upper()
    ticket = await db.scalar(select(ClaimTicket).where(ClaimTicket.code == normalized)) if normalized else None
    if not ticket:
        raise HTTPException(status_code=404, detail="Claim code not found", headers={"Cache-Control": "no-store"})

    # 四位口令只用于追踪进度。详情须持有申请回执中的随机工单 ID，不信任设备标识和旧库自编 ID。
    progress = {"code": ticket.code, "status": ticket.status}
    if not receipt or not hmac.compare_digest(receipt.encode(), ticket.id.encode()):
        return progress
    try:
        ticket_id = uuid.UUID(ticket.id)
    except ValueError:
        return progress
    if ticket_id.version != 4 or str(ticket_id) != ticket.id:
        return progress
    model = await db.get(ProductModel, ticket.model_id)
    merchant = await db.get(Merchant, ticket.merchant_id)
    if not model or not merchant or model.merchant_id != merchant.id:
        return progress
    is_amazon = effective_model_compliance(model.config_json or {}, merchant) == "AMAZON_PURE_SUPPORT"
    effective_lang: LangCode = lang or ("en" if is_amazon else "zh")
    return _build_claim_response(ticket, model, merchant, lang=effective_lang)


@router.post("/api/h5/ai-assist", response_model=H5AiAssistResponse)
async def h5_ai_assist(
    req: H5AiAssistRequest,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    accept_language: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> H5AiAssistResponse:
    response.headers["Cache-Control"] = "no-store"
    eff_entry_ai = (req.entry_code or "").strip() or None
    hazard = is_hazard(req.question)
    state = await resolve_official_product_state(
        db, model_id_or_code=req.model_id, entry_code=eff_entry_ai
    )
    if hazard and state.status not in ("v1_published", "legacy_published"):
        return answer_public({}, req)
    raise_for_unavailable_state(state)
    assert state.model is not None and state.merchant is not None
    model, merchant = state.model, state.merchant

    if state.status == "v1_published":
        # 口头提及的款式不能替代适用切片，确认后才按正式索引取完整标记。
        if not hazard and (not eff_entry_ai or not req.lang or not req.event_id):
            raise HTTPException(409, "缺少原入口、语言或正式版本，请从原指南重新核对")
        selected = req.facts.variant if req.confirmed and not hazard else None
        if selected and req.variant and selected != req.variant:
            raise HTTPException(409, "本次面板与原适用范围不同，请重新确认")
        if hazard:
            pub_view = {}
        else:
            pub_view = await read_public_published_bundle(
                db, token_or_id=model.id, target="lookup" if selected else None,
                entry_code=eff_entry_ai, requested_lang=req.lang,
                requested_variant=selected or req.variant, requested_pack=req.pack, requested_spec=req.spec,
            )
            if any(pub_view.get(k) not in (None, "default", value) and not value
                   for k, value in (("pack", req.pack), ("spec", req.spec))):
                raise HTTPException(409, "请先核对原包装和规格")
            if (req.task_ref or req.step_id) and pub_view.get("variant") not in ("default", req.variant):
                raise HTTPException(409, "请先核对原款式")
        if hazard:
            result = answer_public({}, req)
        else:
            client_ip = request.client.host if request.client else "unknown"
            result = await answer_public_with_llm(pub_view, req, client_key=f"{model.id}:{client_ip}")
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
                part_or_reason="买家咨询含潜在危险信号，请按原渠道核实",
                verify_url=f"{settings.public_base_url.rstrip('/')}/s/{model.id}/tasks",
                extra_note="已停止本次操作指导，请人工复核。",
            )
        return result

    config = _sanitize_cross_border_config(model.config_json or {}, merchant, preview=False)
    is_amazon = config.get("channel_compliance_profile") == "AMAZON_PURE_SUPPORT"
    batches = config.get("batches", [])
    if not batches:
        raise HTTPException(status_code=403, detail="该机型说明书尚未完成厂家官方发布授权，暂不可使用问答助手")
    scoped_config, is_ambiguous = _narrow_config_to_batch(
        config,
        batch_code=req.batch_code,
        guide_id=req.guide_id,
    )
    target_batches = scoped_config.get("batches", [])
    supported_langs = (
        (target_batches[0].get("content") or {}).get("supported_langs", ["zh", "en"])
        if target_batches
        else (batches[0].get("content") or {}).get("supported_langs", ["zh", "en"])
    )
    effective_lang = _resolve_lang(
        cross_border_mode=is_amazon,
        requested_lang=req.lang,
        accept_language=accept_language,
        supported_langs=supported_langs,
    )
    client_ip = get_client_ip(request)
    # 客服与买家的风险信号在机型澄清和模型开关之前处理。
    if is_hazard(req.question):
        result = await answer_with_model_config(
            config,
            question=req.question.strip(),
            step_id=req.step_id,
            lang=effective_lang,
            allow_live_llm=False,
        )
    elif req.mode == "manual" or req.event_id:
        if req.event_id:
            raise HTTPException(409, "当前入口与问答版本不同，请重新核对")
        return answer_public({}, req.model_copy(update={"task_ref": None, "confirmed": False}))
    elif is_ambiguous:
        clarify_msg = (
            "当前机型存在多个已发布硬件批次，请先选择您的机器对应批次/款式后再提问，或联系官方客服核实。"
            if effective_lang == "zh"
            else "Mehrere veröffentlichte Gerätevarianten vorhanden. Bitte wählen Sie zuerst Ihre Variante aus."
            if effective_lang == "de"
            else "Multiple published variants exist for this model. Please select your exact batch/variant first or contact support."
        )
        return H5AiAssistResponse(
            status="ANSWERED",
            answer=clarify_msg,
            source="rule_fallback",
            intent="unknown",
            matched_card=None,
            emergency_contact=config.get("emergency_contact") or None,
        )
    else:
        result = await answer_with_model_config(
            scoped_config,
            question=req.question.strip(),
            step_id=req.step_id,
            lang=effective_lang,
            allow_live_llm="mode" not in req.model_fields_set,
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
            part_or_reason="买家咨询含潜在危险信号，请按原渠道核实",
            verify_url=f"{settings.public_base_url.rstrip('/')}/s/{model.id}",
            extra_note="已停止本次操作指导，请人工复核。",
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

    state = await resolve_official_product_state(
        db, model_id_or_code=req.model_id, entry_code=(req.entry_code or "").strip() or None
    )
    raise_for_unavailable_state(state)
    assert state.model is not None and state.merchant is not None
    model, merchant = state.model, state.merchant

    if state.status == "v1_published":
        pub_view = await read_public_published_bundle(
            db,
            token_or_id=model.id,
            entry_code=(req.entry_code or "").strip() or (state.entry.token_key if state.entry is not None else None),
            requested_lang=req.lang,
            requested_variant=req.variant,
            requested_pack=req.pack,
            requested_spec=req.spec,
        )
        step_item = (pub_view.get("items") or {}).get(req.step_id)
        if step_item is None or step_item.get("item_kind") != "step":
            raise HTTPException(status_code=409, detail="目标操作步骤不存在或核准已撤回，暂不可核验")
        spl = step_item.get("payload") or {}
        return H5StepInspectResponse(
            verdict="MANUAL_EVIDENCE",
            confidence=0.0,
            key_part_visible=False,
            reason=str(spl.get("expected_result") or spl.get("instruction") or "已记录现场照片，请按官方步骤核对或联系客服"),
            source="manual_fallback",
            quality_flag="OK",
        )

    config = _sanitize_cross_border_config(model.config_json or {}, merchant, preview=False)
    is_amazon = config.get("channel_compliance_profile") == "AMAZON_PURE_SUPPORT"
    batches = config.get("batches", [])
    if not batches:
        raise HTTPException(status_code=403, detail="该机型说明书尚未完成厂家官方发布授权")
    scoped_config, is_ambiguous = _narrow_config_to_batch(
        config,
        batch_code=req.batch_code,
        guide_id=req.guide_id,
    )
    if is_ambiguous:
        raise HTTPException(status_code=400, detail="存在多个已发布批次，请先选择您的机器对应批次后再核验")
    target_batches = scoped_config.get("batches", [])
    supported_langs = (
        (target_batches[0].get("content") or {}).get("supported_langs", ["zh", "en"])
        if target_batches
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
        scoped_config,
        model_code=model.code,
        step_id=req.step_id,
        photo_url=photo_url,
        lang=effective_lang,
        allow_live_fn=lambda: soft_limiter.allow_ai_live(client_ip),
        include_draft=False,
    )
