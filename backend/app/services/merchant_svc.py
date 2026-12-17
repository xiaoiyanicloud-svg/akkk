from __future__ import annotations

from collections import Counter
import copy
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import Any
import uuid

from fastapi import HTTPException
from PIL import Image, ImageOps
import pillow_heif
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.notify_webhook import send_markdown_webhook, send_webhook_notification
from app.core.config import GENERATED_CDN_DIR, settings
from app.core.security import hash_password
from app.models.db_models import ClaimTicket, Merchant, MerchantUser, ProductModel, TelemetryEvent
from app.schemas.guide import (
    ChannelConfigUpdateRequest,
    GuideAuthorizeRequest,
    GuideCreateUpdateRequest,
    MerchantComplianceUpdateRequest,
    MerchantSettingsUpdateRequest,
    ProductCreateRequest,
    ProductUpdateRequest,
)
from app.services.sticker_svc import AMAZON_FORBIDDEN_WORDS

pillow_heif.register_heif_opener()

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_VIDEO_UPLOAD_BYTES = 15 * 1024 * 1024
ALLOWED_VIDEO_EXTS = {".mp4", ".mov", ".webm"}

BOT_UA_RE = re.compile(
    r"(googlebot|baiduspider|bingbot|bytespider|sogou\s*(?:web|inst|news|pic|video)?\s*spider|"
    r"360spider|yisouspider|petalbot|yandex|duckduckbot|scrapy|python-requests|curl/|wget/|"
    r"go-http-client|headlesschrome|phantomjs|ahrefs|semrush|"
    r"facebookexternalhit|lighthouse|slurp|spider|crawler)",
    re.I,
)

BUILTIN_FAULT_LABELS: dict[str, tuple[str, str]] = {
    "__UNBOXING__": ("开箱", "开箱点检缺件"),
    "__DIRECT_CLAIM__": ("补件", "直接申请补件"),
    "__INSTALL__": ("安装", "安装步骤异常"),
    "__DAILY_OPS__": ("保养", "日常操作/保养咨询"),
}


def as_utc(dt: datetime) -> datetime:
    """Normalize naive or tz-aware datetime to UTC aware datetime."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def range_start_utc(range_key: str, now: datetime | None = None) -> datetime | None:
    """Return inclusive UTC start boundary for range=7d|30d|month|all."""
    cur = as_utc(now) if now else datetime.now(timezone.utc)
    key = (range_key or "all").strip().lower()
    if key == "7d":
        return cur - timedelta(days=7)
    if key == "30d":
        return cur - timedelta(days=30)
    if key == "month":
        return cur.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return None


def is_bot_user_agent(user_agent: str | None) -> bool:
    if not user_agent or not user_agent.strip():
        return False
    return bool(BOT_UA_RE.search(user_agent))


def get_model_unit_return_loss(model: ProductModel | None, merchant: Merchant) -> float:
    """Resolve per-model return loss benchmark; fall back to merchant default only when unset/invalid."""
    if model and isinstance(model.config_json, dict):
        raw = model.config_json.get("unit_return_loss")
        if raw is not None:
            try:
                val = float(raw)
                if val > 0:
                    return round(val, 2)
            except (TypeError, ValueError):
                pass
    return round(float(merchant.unit_save_cost), 2)


def _norm_part_text(val: str) -> str:
    cleaned = re.sub(r"[（(][^）)]*[）)]", "", val.lower())
    cleaned = re.sub(r"[×x*]\s*\d+", "", cleaned)
    return re.sub(r"[\s\-_/·,，.。:：;；!！?？×*]+", "", cleaned)


def resolve_spare_part_cost(
    config_json: dict[str, Any] | None,
    part_name: str,
    part_sku: str | None = None,
) -> float:
    """Match spare SKU or localized part name against model spares and return part_cost (>=0)."""
    cfg = config_json or {}
    spares = [sp for sp in (cfg.get("spares") or []) if isinstance(sp, dict)]
    if not spares:
        return 0.0

    sku_by_key: dict[str, float] = {}
    for sp in spares:
        sku = str(sp.get("sku") or "").strip()
        if not sku:
            continue
        try:
            cost = round(max(float(sp.get("part_cost") or 0.0), 0.0), 2)
        except (TypeError, ValueError):
            cost = 0.0
        sku_by_key[sku.lower()] = cost

    # Pass 1: explicit part_sku or SKU mentioned in part_name
    req_sku = (part_sku or "").strip().lower()
    if req_sku and req_sku in sku_by_key:
        return sku_by_key[req_sku]

    raw_part = (part_name or "").strip()
    raw_part_lower = raw_part.lower()
    if raw_part_lower in sku_by_key:
        return sku_by_key[raw_part_lower]
    for sku_l, cost in sku_by_key.items():
        if sku_l and sku_l in raw_part_lower:
            return cost

    norm_needle = _norm_part_text(raw_part)
    if not norm_needle:
        return 0.0

    # Pass 2: exact or substring match on name_i18n (prefer longest match)
    best_cost: float | None = None
    best_score = 0.0
    for sp in spares:
        try:
            cost = round(max(float(sp.get("part_cost") or 0.0), 0.0), 2)
        except (TypeError, ValueError):
            cost = 0.0
        name_map = sp.get("name_i18n") or {}
        if isinstance(name_map, str):
            candidates = [name_map]
        elif isinstance(name_map, dict):
            candidates = [str(v) for v in name_map.values() if isinstance(v, str) and v.strip()]
        else:
            candidates = []

        for cand in candidates:
            norm_cand = _norm_part_text(cand)
            if not norm_cand:
                continue
            if norm_cand == norm_needle:
                return cost
            if norm_needle in norm_cand or norm_cand in norm_needle:
                score = 100.0 + min(len(norm_needle), len(norm_cand))
                if score > best_score:
                    best_score = score
                    best_cost = cost

    if best_cost is not None:
        return best_cost

    # Pass 3: token / character overlap fallback (e.g., "蓝色C型卡扣" vs "3分蓝色C型防漏卡扣(6个装)")
    needle_cjk = {ch for ch in norm_needle if "\u4e00" <= ch <= "\u9fff"}
    needle_words = {w for w in re.findall(r"[a-z0-9]{3,}", raw_part_lower)}
    for sp in spares:
        try:
            cost = round(max(float(sp.get("part_cost") or 0.0), 0.0), 2)
        except (TypeError, ValueError):
            cost = 0.0
        name_map = sp.get("name_i18n") or {}
        candidates = (
            [str(v) for v in name_map.values() if isinstance(v, str)]
            if isinstance(name_map, dict)
            else ([name_map] if isinstance(name_map, str) else [])
        )
        for cand in candidates:
            norm_cand = _norm_part_text(cand)
            cand_cjk = {ch for ch in norm_cand if "\u4e00" <= ch <= "\u9fff"}
            cand_words = {w for w in re.findall(r"[a-z0-9]{3,}", cand.lower())}
            cjk_hits = len(needle_cjk & cand_cjk)
            word_hits = len(needle_words & cand_words)
            if needle_cjk and cjk_hits >= 2:
                ratio = cjk_hits / len(needle_cjk)
                if ratio >= 0.6 and cjk_hits > best_score:
                    best_score = float(cjk_hits)
                    best_cost = cost
            elif needle_words and word_hits >= 1:
                ratio = word_hits / len(needle_words)
                if ratio >= 0.6 and word_hits > best_score:
                    best_score = float(word_hits)
                    best_cost = cost

    if best_cost is not None:
        return best_cost

    # Pass 4: unboxing_items spare_sku fallback
    for batch in cfg.get("batches") or []:
        content = (batch or {}).get("content") or {}
        for item in content.get("unboxing_items") or []:
            sku = str(item.get("spare_sku") or "").strip().lower()
            if not sku or sku not in sku_by_key:
                continue
            item_names = item.get("name") or {}
            if isinstance(item_names, dict):
                for v in item_names.values():
                    if not isinstance(v, str):
                        continue
                    norm_v = _norm_part_text(v)
                    if norm_v and norm_needle and (norm_needle in norm_v or norm_v in norm_needle):
                        return sku_by_key[sku]

    return 0.0


def resolve_fault_display(
    fault_id: str,
    fault_meta: dict[tuple[str, str], dict[str, str]] | dict[str, dict[str, str]],
    model_id: str | None = None,
) -> tuple[str, str]:
    """Return (error_code, display_label) with Chinese fallbacks for internal tokens."""
    if fault_id in BUILTIN_FAULT_LABELS:
        code, desc = BUILTIN_FAULT_LABELS[fault_id]
        return code, f"{code} · {desc}"

    meta: dict[str, str] | None = None
    if model_id is not None and (model_id, fault_id) in fault_meta:  # type: ignore[operator]
        meta = fault_meta[(model_id, fault_id)]  # type: ignore[index]
    elif fault_id in fault_meta:  # type: ignore[operator]
        meta = fault_meta[fault_id]  # type: ignore[index]

    if meta:
        err_code = meta.get("error_code", "")
        label = meta.get("label", fault_id)
        return err_code, f"{err_code} · {label}".strip(" ·")
    return "", fault_id


def default_deploy_config(merchant: Merchant) -> dict[str, Any]:
    raw = copy.deepcopy(merchant.deploy_config_json or {})
    triggers = dict(raw.get("webhook_triggers") or {})
    compliance_opts = dict(raw.get("compliance_options") or {})
    return {
        "webhook_platform": raw.get("webhook_platform") if raw.get("webhook_platform") in ("wecom", "feishu") else "wecom",
        "webhook_triggers": {
            "claim_created": bool(triggers.get("claim_created", True)),
            "high_risk_fault": bool(triggers.get("high_risk_fault", True)),
        },
        "compliance_options": {
            "hide_external_links": bool(compliance_opts.get("hide_external_links", merchant.cross_border_mode)),
            "force_multilang": bool(compliance_opts.get("force_multilang", merchant.cross_border_mode)),
            "show_no_return_notice": bool(compliance_opts.get("show_no_return_notice", True)),
        },
        "last_backup": raw.get("last_backup"),
        "last_weekly_report_week": raw.get("last_weekly_report_week"),
        "last_manual_weekly_report_at": raw.get("last_manual_weekly_report_at"),
        "milestone_notified_level": int(raw.get("milestone_notified_level") or 0),
    }


def effective_model_compliance(cfg: dict[str, Any], merchant: Merchant) -> str:
    explicit = cfg.get("channel_compliance_profile")
    if explicit in ("AMAZON_PURE_SUPPORT", "STANDARD_DIRECT"):
        return str(explicit)
    return "AMAZON_PURE_SUPPORT" if merchant.cross_border_mode else "STANDARD_DIRECT"


async def list_merchant_workspace(db: AsyncSession, *, merchant: Merchant) -> dict[str, Any]:
    pm_res = await db.execute(
        select(ProductModel)
        .where(ProductModel.merchant_id == merchant.id)
        .order_by(ProductModel.id.asc())
    )
    models = list(pm_res.scalars().all())

    ev_rows = (
        await db.execute(
            select(TelemetryEvent.model_id, TelemetryEvent.device_fp_hash)
            .where(
                TelemetryEvent.merchant_id == merchant.id,
                TelemetryEvent.event_type == "SCAN",
            )
        )
    ).all()
    scan_by_model: dict[str, int] = {}
    uv_sets_by_model: dict[str, set[str]] = {}
    uv_null_by_model: dict[str, int] = {}
    for mid, fp in ev_rows:
        key = str(mid)
        scan_by_model[key] = scan_by_model.get(key, 0) + 1
        fp_clean = (fp or "").strip()
        if fp_clean:
            uv_sets_by_model.setdefault(key, set()).add(fp_clean)
        else:
            uv_null_by_model[key] = uv_null_by_model.get(key, 0) + 1

    products_out: list[dict[str, Any]] = []
    for pm in models:
        cfg = pm.config_json or {}
        short_code = str(cfg.get("short_code") or pm.id)
        compliance = effective_model_compliance(cfg, merchant)
        scan_cnt = scan_by_model.get(pm.id, 0)
        uv_cnt = len(uv_sets_by_model.get(pm.id, set())) + uv_null_by_model.get(pm.id, 0)

        guides_out: list[dict[str, Any]] = []
        for b in cfg.get("batches", []):
            confirmed_at = b.get("content_confirmed_at") if "content_confirmed_at" in b else cfg.get("content_confirmed_at")
            has_draft = bool(b.get("has_unpublished_draft") or ("draft_content" in b and b.get("draft_content")))
            guides_out.append(
                {
                    "id": b.get("guide_id") or f"guide_{pm.id}_{b.get('batch_code', 'std')}",
                    "batch_code": b.get("batch_code") or "STD",
                    "version_no": int(b.get("version_no", 1)),
                    "batch_label_i18n": b.get("batch_label_i18n") or {"zh": b.get("batch_code", "默认批次")},
                    "batch_thumb_url": b.get("batch_thumb_url"),
                    "is_active": bool(b.get("is_active", True)),
                    "content_confirmed_by": b.get("content_confirmed_by"),
                    "content_confirmed_at": confirmed_at,
                    "has_unpublished_draft": has_draft,
                    "content": b.get("draft_content") or b.get("content") or {},
                }
            )

        products_out.append(
            {
                "id": pm.id,
                "model_code": pm.code,
                "name_i18n": cfg.get("product_name") or {"zh": pm.code, "en": pm.code},
                "brand_name_i18n": cfg.get("brand_name") or {"zh": merchant.name, "en": merchant.name},
                "template_type": cfg.get("template_type", "water_v1"),
                "currency": cfg.get("currency") or merchant.currency,
                "unit_return_loss": float(cfg.get("unit_return_loss", merchant.unit_save_cost)),
                "loss_confirmed_by": cfg.get("loss_confirmed_by"),
                "spares": cfg.get("spares") or [],
                "emergency_contact": cfg.get("emergency_contact") or {},
                "service_commitments": cfg.get("service_commitments") or [],
                "safety_notice_preset": cfg.get("safety_notice_preset") or ("mech" if cfg.get("template_type") == "mech_v1" else "water"),
                "safety_notice_custom": cfg.get("safety_notice_custom") or {},
                "channels": [
                    {
                        "id": pm.id,
                        "short_code": short_code,
                        "channel_compliance_profile": compliance,
                        "sticker_mount_type": "SINGLE_FLAT_LABEL",
                        "printed_sticker_qty": 0,
                        "sticker_config_json": cfg.get("sticker_config") or {},
                        "unique_device_count": uv_cnt,
                        "real_scan_count": scan_cnt,
                        "entry_url": f"{settings.entry_short_base_url.rstrip('/')}/{short_code}",
                        "render_url": f"{settings.public_base_url.rstrip('/')}/s/{short_code}",
                    }
                ],
                "guides": guides_out,
            }
        )

    return {
        "tenant": {
            "id": merchant.id,
            "name": merchant.name,
            "region_profile": "global" if merchant.cross_border_mode else "cn",
            "plan_tier": "PRO",
            "notify_webhook_url": merchant.notify_webhook_url,
            "contact_wechat": merchant.contact_wechat,
            "cross_border_mode": bool(merchant.cross_border_mode),
            "deploy_config": default_deploy_config(merchant),
        },
        "products": products_out,
    }


async def create_product_and_channel(
    db: AsyncSession,
    *,
    merchant: Merchant,
    req: ProductCreateRequest,
) -> dict[str, Any]:
    short_code = re.sub(r"[^a-z0-9_-]", "", req.short_code.strip().lower())
    if not short_code:
        raise HTTPException(status_code=400, detail="短码只能包含小写字母、数字、下划线或短横线")

    model_code = req.model_code.strip()
    if not model_code:
        raise HTTPException(status_code=400, detail="机型编码不能为空")

    dup_id = (
        await db.execute(
            select(ProductModel.id).where(
                (ProductModel.id == short_code)
                | (func.lower(ProductModel.code) == short_code.lower())
            )
        )
    ).scalars().first()
    if dup_id:
        raise HTTPException(status_code=409, detail=f"短码 {short_code} 已被占用")

    dup_code = (
        await db.execute(
            select(ProductModel.id).where(
                (func.lower(ProductModel.code) == model_code.lower())
                | (ProductModel.id == model_code.lower())
            )
        )
    ).scalars().first()
    if dup_code:
        raise HTTPException(status_code=409, detail=f"机型编码 {model_code} 已存在")

    guide_id = f"guide_{short_code}_v1"
    batch_code = f"{model_code}-STD"
    is_mech = req.template_type == "mech_v1"
    default_poster = "/cdn/h1_s1_diagram.webp" if is_mech else "/cdn/ro_s1_diagram.webp"
    default_batch_thumb = "/cdn/h1_batch_std.webp" if is_mech else "/cdn/ro_batch_clip.webp"
    default_part_thumb = "/cdn/part_clamp.webp" if is_mech else "/cdn/part_clip.webp"
    default_part_sku = f"SP-{short_code.upper()}-PART"
    default_part_name = (
        {"zh": "标准紧固卡箍 / 易损件", "en": "Fastener Clamp / Seal"}
        if is_mech
        else {"zh": "快接防漏卡扣", "en": "Quick-Fit Locking Clip"}
    )
    default_step = {
        "step_id": "s1",
        "scene": "unboxing_install",
        "apply_specs": [],
        "title": (
            {"zh": "第1步：开箱点检与核心部件确认", "en": "Step 1: Unbox & Verify Core Hardware"}
            if is_mech
            else {"zh": "第1步：开箱点检与管线接口准备", "en": "Step 1: Unbox & Prepare Tubing Joints"}
        ),
        "instruction": {
            "zh": "请先对照配件清单核对主机与附件，确认无磕碰或缺少后再动手安装。",
            "en": "Check all included accessories before installation.",
        },
        "pitfall_tip": {"zh": "贴纸请保持清晰勿撕毁", "en": "Keep QR label intact"},
        "poster_url": default_poster,
        "hotspots": [],
        "quick_faqs": [],
    }
    default_content = {
        "schema_version": "1.2",
        "supported_langs": ["zh", "en"],
        "spec_options": [],
        "unboxing_items": [
            {
                "id": f"{short_code}_u1",
                "name": {"zh": f"{model_code} 主机 ×1", "en": f"{model_code} Main Unit ×1"},
                "thumb_url": "/cdn/part_host.webp",
                "spare_sku": None,
            },
            {
                "id": f"{short_code}_u2",
                "name": default_part_name,
                "thumb_url": default_part_thumb,
                "spare_sku": default_part_sku,
            },
        ],
        "steps": [default_step],
        "fault_cards": [],
    }

    config_json = {
        "short_code": short_code,
        "region_profile": "global" if merchant.cross_border_mode else "cn",
        "brand_name": req.brand_name_i18n or {"zh": merchant.name, "en": merchant.name},
        "product_id": short_code,
        "model_code": model_code,
        "product_name": req.name_i18n or {"zh": model_code, "en": model_code},
        "template_type": req.template_type,
        "currency": req.currency,
        "unit_return_loss": float(req.unit_return_loss),
        "loss_confirmed_by": req.loss_confirmed_by,
        "channel_compliance_profile": req.channel_compliance_profile,
        "sticker_config": {
            "size": "50x30",
            "anti_mix_tag": f"{model_code} 专用 · 勿贴混",
            "title": {
                "zh": "开箱必扫 · 1分钟装机/排障 · 少件直发",
                "en": "Scan: 1-Min Setup, Care & Parts Support",
            },
        },
        "emergency_contact": {
            "label": "官方售后技术专线",
            "phone": "",
            "email": "",
            "note": "检测到强电/主阀安全风险，请立即停止动手操作并联系厂家技术支持。",
        },
        "content_confirmed_at": None,
        "spares": [
            {
                "sku": default_part_sku,
                "name_i18n": default_part_name,
                "part_cost": 5.0,
                "reorder_url": None,
            }
        ],
        "batches": [
            {
                "guide_id": guide_id,
                "batch_code": batch_code,
                "version_no": 1,
                "batch_label_i18n": {"zh": "默认标准出厂批次", "en": "Standard Batch"},
                "batch_thumb_url": default_batch_thumb,
                "is_active": False,
                "content_confirmed_by": None,
                "content_confirmed_at": None,
                "has_unpublished_draft": True,
                "content": default_content,
                "draft_content": default_content,
            }
        ],
    }

    pm = ProductModel(
        id=short_code,
        merchant_id=merchant.id,
        code=model_code,
        config_json=config_json,
    )
    db.add(pm)
    await db.commit()
    return {
        "product_id": pm.id,
        "guide_id": guide_id,
        "short_code": short_code,
    }


async def update_product_commercials(
    db: AsyncSession,
    *,
    merchant: Merchant,
    product_id: str,
    req: ProductUpdateRequest,
) -> dict[str, Any]:
    res = await db.execute(
        select(ProductModel).where(ProductModel.id == product_id, ProductModel.merchant_id == merchant.id)
    )
    pm = res.scalar_one_or_none()
    if not pm:
        raise HTTPException(status_code=404, detail="Product not found")

    cfg = copy.deepcopy(pm.config_json or {})
    cfg["unit_return_loss"] = float(req.unit_return_loss)
    cfg["loss_confirmed_by"] = req.loss_confirmed_by.strip() if req.loss_confirmed_by else None
    cfg["spares"] = [sp.model_dump() for sp in req.spares]
    if req.emergency_contact is not None:
        cfg["emergency_contact"] = req.emergency_contact
    if req.service_commitments is not None:
        cfg["service_commitments"] = [c.model_dump() for c in req.service_commitments]
    if req.safety_notice_preset is not None:
        cfg["safety_notice_preset"] = req.safety_notice_preset
    if req.safety_notice_custom is not None:
        cfg["safety_notice_custom"] = req.safety_notice_custom

    pm.config_json = cfg
    await db.commit()
    return {
        "product_id": pm.id,
        "unit_return_loss": cfg["unit_return_loss"],
        "loss_confirmed_by": cfg["loss_confirmed_by"],
        "spares_count": len(cfg["spares"]),
    }


async def save_or_update_guide(
    db: AsyncSession,
    *,
    merchant: Merchant,
    req: GuideCreateUpdateRequest,
    guide_id: str | None = None,
) -> dict[str, Any]:
    res = await db.execute(
        select(ProductModel).where(ProductModel.id == req.product_id, ProductModel.merchant_id == merchant.id)
    )
    pm = res.scalar_one_or_none()
    if not pm:
        raise HTTPException(status_code=404, detail="Product not found")

    validated = req.content.model_dump()
    cfg = copy.deepcopy(pm.config_json or {})
    batches = list(cfg.get("batches", []))

    if guide_id:
        target = next((b for b in batches if b.get("guide_id") == guide_id), None)
        if not target:
            raise HTTPException(status_code=404, detail="Guide batch not found")
        next_ver = int(target.get("version_no", 1)) + 1
        target["version_no"] = next_ver
        target["batch_code"] = req.batch_code.strip()
        target["batch_label_i18n"] = req.batch_label_i18n
        if req.batch_thumb_url:
            target["batch_thumb_url"] = req.batch_thumb_url
        # Keep published `content` & `content_confirmed_at` intact for live buyers; stage edits in `draft_content` until authorized
        if "content" not in target:
            target["content"] = validated
        target["draft_content"] = validated
        target["has_unpublished_draft"] = True
        out_guide_id = guide_id
        out_ver = next_ver
    else:
        out_guide_id = f"guide_{uuid.uuid4().hex[:10]}"
        out_ver = 1
        batches.append(
            {
                "guide_id": out_guide_id,
                "batch_code": req.batch_code.strip(),
                "version_no": out_ver,
                "batch_label_i18n": req.batch_label_i18n,
                "batch_thumb_url": req.batch_thumb_url or "/cdn/ro_batch_clip.webp",
                "is_active": False,
                "content_confirmed_by": None,
                "content_confirmed_at": None,
                "has_unpublished_draft": True,
                "content": validated,
                "draft_content": validated,
            }
        )

    cfg["batches"] = batches
    pm.config_json = cfg
    await db.commit()
    return {
        "guide_id": out_guide_id,
        "version_no": out_ver,
        "requires_authorization": True,
    }


async def authorize_guide(
    db: AsyncSession,
    *,
    merchant: Merchant,
    guide_id: str,
    req: GuideAuthorizeRequest,
) -> dict[str, Any]:
    res = await db.execute(select(ProductModel).where(ProductModel.merchant_id == merchant.id))
    models = list(res.scalars().all())

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    confirmed_by = req.confirmed_by.strip()

    for pm in models:
        cfg = copy.deepcopy(pm.config_json or {})
        batches = list(cfg.get("batches", []))
        target = next((b for b in batches if b.get("guide_id") == guide_id), None)
        if not target:
            continue

        if "draft_content" in target and target["draft_content"]:
            target["content"] = target["draft_content"]
            target.pop("draft_content", None)
        target["has_unpublished_draft"] = False
        target["is_active"] = True
        target["content_confirmed_by"] = confirmed_by
        target["content_confirmed_at"] = now_iso
        cfg["batches"] = batches
        cfg["content_confirmed_at"] = now_iso
        pm.config_json = cfg
        await db.commit()
        return {
            "guide_id": guide_id,
            "content_confirmed_by": confirmed_by,
            "content_confirmed_at": now_iso,
        }

    raise HTTPException(status_code=404, detail="Guide not found")


async def update_channel_config(
    db: AsyncSession,
    *,
    merchant: Merchant,
    channel_id: str,
    req: ChannelConfigUpdateRequest,
) -> dict[str, Any]:
    res = await db.execute(
        select(ProductModel).where(
            ProductModel.merchant_id == merchant.id,
            (ProductModel.id == channel_id) | (ProductModel.code == channel_id),
        )
    )
    pm = res.scalar_one_or_none()
    if not pm:
        raise HTTPException(status_code=404, detail="Channel not found")

    if req.channel_compliance_profile == "AMAZON_PURE_SUPPORT":
        title_map = req.sticker_config_json.get("title", {})
        for v in title_map.values():
            if isinstance(v, str) and AMAZON_FORBIDDEN_WORDS.search(v):
                raise HTTPException(
                    status_code=400,
                    detail="AMAZON_PURE_SUPPORT 禁止在贴纸标题中使用好评/返现/礼品卡等诱导词汇",
                )

    cfg = copy.deepcopy(pm.config_json or {})
    cfg["channel_compliance_profile"] = req.channel_compliance_profile
    existing_sticker = dict(cfg.get("sticker_config") or {})
    if req.sticker_config_json:
        existing_sticker.update(req.sticker_config_json)
    cfg["sticker_config"] = existing_sticker

    pm.config_json = cfg
    await db.commit()
    return {
        "channel_id": pm.id,
        "channel_compliance_profile": req.channel_compliance_profile,
        "sticker_config_json": existing_sticker,
    }


def upload_merchant_media(*, merchant_id: str, raw_bytes: bytes) -> dict[str, str]:
    if not raw_bytes or len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="图片不能为空且大小需小于 10MB")
    try:
        img = Image.open(BytesIO(raw_bytes))
        img = ImageOps.exif_transpose(img).convert("RGB")
        if max(img.width, img.height) > 1280:
            img.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
        filename = f"{uuid.uuid4().hex[:14]}.webp"
        out_path: Path = GENERATED_CDN_DIR / "merchant" / merchant_id / filename
        out_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(out_path, format="WEBP", quality=85)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="不支持或损坏的图片文件") from exc

    return {"url": f"/cdn/merchant/{merchant_id}/{filename}"}


def _find_usable_ffmpeg() -> str | None:
    """Resolve an executable ffmpeg binary (verifies actual execution, not just symlink)."""
    bin_path = shutil.which("ffmpeg")
    if not bin_path:
        return None
    try:
        probe = subprocess.run(
            [bin_path, "-version"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3,
        )
        if probe.returncode == 0:
            return bin_path
    except (OSError, subprocess.SubprocessError):
        return None
    return None


def _pick_h264_encoder(ffmpeg_bin: str) -> str:
    """Prefer LGPL libopenh264, fallback to libx264 if available."""
    try:
        res = subprocess.run(
            [ffmpeg_bin, "-hide_banner", "-encoders"],
            capture_output=True,
            text=True,
            timeout=3,
        )
        out = f"{res.stdout}\n{res.stderr}"
        if "libopenh264" in out:
            return "libopenh264"
        if "libx264" in out:
            return "libx264"
    except (OSError, subprocess.SubprocessError):
        return ""
    return ""


def _resolve_video_ext(filename: str | None, content_type: str | None) -> str:
    ext = Path(filename or "").suffix.lower()
    if ext in ALLOWED_VIDEO_EXTS:
        return ext
    ct = (content_type or "").lower()
    if "quicktime" in ct:
        return ".mov"
    if "webm" in ct:
        return ".webm"
    if "mp4" in ct:
        return ".mp4"
    return ""


def _has_valid_video_header(ext: str, raw_bytes: bytes) -> bool:
    if len(raw_bytes) < 12:
        return False
    if ext in (".mp4", ".mov"):
        if raw_bytes[4:8] == b"ftyp":
            return True
        # QuickTime / classic container fallback: require valid big-endian 4-byte atom size + known container tag at offset 4..8
        box_size = int.from_bytes(raw_bytes[:4], "big")
        if 8 <= box_size <= len(raw_bytes) and raw_bytes[4:8] in (b"moov", b"mdat", b"wide", b"free", b"skip"):
            return True
        return False
    if ext == ".webm":
        return raw_bytes.startswith(b"\x1a\x45\xdf\xa3")
    return False


def upload_merchant_video(
    *,
    merchant_id: str,
    filename: str | None,
    content_type: str | None,
    raw_bytes: bytes,
) -> dict[str, Any]:
    if not raw_bytes or len(raw_bytes) > MAX_VIDEO_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="视频不能为空且体积不能超过 15MB")

    ext = _resolve_video_ext(filename, content_type)
    if ext not in ALLOWED_VIDEO_EXTS:
        raise HTTPException(status_code=400, detail="仅支持 MP4 / MOV / WebM 格式短片")

    if not _has_valid_video_header(ext, raw_bytes):
        raise HTTPException(status_code=400, detail="不支持或损坏的视频文件")

    out_dir = GENERATED_CDN_DIR / "merchant" / merchant_id
    out_dir.mkdir(parents=True, exist_ok=True)
    out_name = f"vid_{uuid.uuid4().hex[:12]}.mp4"
    out_path = out_dir / out_name

    ffmpeg_bin = _find_usable_ffmpeg()
    encoder = _pick_h264_encoder(ffmpeg_bin) if ffmpeg_bin else ""
    if ffmpeg_bin and encoder:
        try:
            with tempfile.TemporaryDirectory() as tmp_dir:
                tmp_in = Path(tmp_dir) / f"input{ext}"
                tmp_out = Path(tmp_dir) / "output.mp4"
                tmp_in.write_bytes(raw_bytes)
                cmd = [
                    ffmpeg_bin,
                    "-y",
                    "-i",
                    str(tmp_in),
                    "-t",
                    "15",
                    "-an",
                    "-vf",
                    "scale='trunc(min(720,iw)/2)*2':-2",
                    "-c:v",
                    encoder,
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    str(tmp_out),
                ]
                proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=25)
                if proc.returncode == 0 and tmp_out.exists() and tmp_out.stat().st_size > 0:
                    data = tmp_out.read_bytes()
                    out_path.write_bytes(data)
                    return {
                        "url": f"/cdn/merchant/{merchant_id}/{out_name}",
                        "size_bytes": len(data),
                        "transcoded": True,
                    }
        except (OSError, subprocess.SubprocessError) as exc:
            raise HTTPException(status_code=400, detail=f"视频转码失败或已损坏，请换一段标准短片重试: {exc}") from exc
        raise HTTPException(status_code=400, detail="视频无法解析或已损坏，请换一段 MP4/MOV 短片重试")

    if ext == ".mp4":
        out_path.write_bytes(raw_bytes)
        return {
            "url": f"/cdn/merchant/{merchant_id}/{out_name}",
            "size_bytes": len(raw_bytes),
            "transcoded": False,
            "note": "当前环境无可用 ffmpeg，已安全直存原 MP4",
        }

    raise HTTPException(
        status_code=400,
        detail="当前环境未安装可用 ffmpeg 转码器，请直接上传 MP4 (H.264) 短片",
    )


async def delete_product_safely(
    db: AsyncSession,
    *,
    merchant: Merchant,
    product_id: str,
) -> dict[str, Any]:
    res = await db.execute(
        select(ProductModel).where(ProductModel.id == product_id, ProductModel.merchant_id == merchant.id)
    )
    pm = res.scalar_one_or_none()
    if not pm:
        raise HTTPException(status_code=404, detail="Product not found")

    claim_cnt = int(
        (
            await db.execute(
                select(func.count(ClaimTicket.id)).where(
                    ClaimTicket.merchant_id == merchant.id,
                    ClaimTicket.model_id == pm.id,
                )
            )
        ).scalar_one()
        or 0
    )
    if claim_cnt > 0:
        raise HTTPException(
            status_code=409,
            detail=f"该机型已关联 {claim_cnt} 条买家补件工单（含待核销/已核销记录），为保障买家口令与财务对账禁止硬删",
        )

    await db.execute(
        delete(TelemetryEvent).where(TelemetryEvent.merchant_id == merchant.id, TelemetryEvent.model_id == pm.id)
    )
    await db.delete(pm)
    await db.commit()
    return {"deleted": True, "product_id": product_id}


async def delete_guide_batch(
    db: AsyncSession,
    *,
    merchant: Merchant,
    guide_id: str,
) -> dict[str, Any]:
    res = await db.execute(select(ProductModel).where(ProductModel.merchant_id == merchant.id))
    models = list(res.scalars().all())

    for pm in models:
        cfg = copy.deepcopy(pm.config_json or {})
        batches = list(cfg.get("batches", []))
        idx = next((i for i, b in enumerate(batches) if b.get("guide_id") == guide_id), -1)
        if idx < 0:
            continue
        if len(batches) <= 1:
            raise HTTPException(status_code=400, detail="每个机型至少须保留 1 个硬件批次，无法删除最后一个批次")
        target = batches[idx]
        if bool(target.get("is_active", True)) and bool(target.get("content_confirmed_at")):
            other_live = any(
                i != idx and bool(b.get("is_active", True)) and bool(b.get("content_confirmed_at"))
                for i, b in enumerate(batches)
            )
            if not other_live:
                raise HTTPException(status_code=400, detail="无法删除最后一个已上线发布的硬件批次，请先发布其他批次")
        batches.pop(idx)
        cfg["batches"] = batches
        pm.config_json = cfg
        await db.commit()
        return {
            "deleted": True,
            "guide_id": guide_id,
            "product_id": pm.id,
            "remaining_batches": len(batches),
        }

    raise HTTPException(status_code=404, detail="Guide batch not found")


async def toggle_guide_batch_status(
    db: AsyncSession,
    *,
    merchant: Merchant,
    guide_id: str,
    is_active: bool,
) -> dict[str, Any]:
    res = await db.execute(select(ProductModel).where(ProductModel.merchant_id == merchant.id))
    models = list(res.scalars().all())

    for pm in models:
        cfg = copy.deepcopy(pm.config_json or {})
        batches = list(cfg.get("batches", []))
        target = next((b for b in batches if b.get("guide_id") == guide_id), None)
        if not target:
            continue
        if is_active and not target.get("content_confirmed_at"):
            raise HTTPException(status_code=400, detail="该批次尚未官方授权发布，请先点击「发布上线」后再启用")
        if not is_active:
            other_active = any(b.get("guide_id") != guide_id and bool(b.get("is_active", True)) for b in batches)
            if not other_active:
                raise HTTPException(status_code=400, detail="每个机型至少须保留 1 个启用中的硬件批次")
            if bool(target.get("content_confirmed_at")):
                other_live = any(
                    b.get("guide_id") != guide_id
                    and bool(b.get("is_active", True))
                    and bool(b.get("content_confirmed_at"))
                    for b in batches
                )
                if not other_live:
                    raise HTTPException(status_code=400, detail="无法停用最后一个已上线发布的硬件批次")
        target["is_active"] = bool(is_active)
        cfg["batches"] = batches
        pm.config_json = cfg
        await db.commit()
        return {
            "guide_id": guide_id,
            "product_id": pm.id,
            "is_active": bool(is_active),
        }

    raise HTTPException(status_code=404, detail="Guide batch not found")


async def update_merchant_webhook_settings(
    db: AsyncSession,
    *,
    merchant: Merchant,
    req: MerchantSettingsUpdateRequest,
) -> dict[str, Any]:
    if "notify_webhook_url" in req.model_fields_set:
        cleaned = (req.notify_webhook_url or "").strip()
        if cleaned and not cleaned.startswith(("http://", "https://")):
            raise HTTPException(status_code=400, detail="Webhook URL 必须以 http:// 或 https:// 开头")
        if cleaned:
            lowered = cleaned.lower()
            if any(h in lowered for h in ("169.254.169.254", "100.100.100.200", "metadata.google.internal")):
                raise HTTPException(status_code=400, detail="禁止配置云元数据地址作为 Webhook")
        merchant.notify_webhook_url = cleaned or None
    if "contact_wechat" in req.model_fields_set:
        merchant.contact_wechat = (req.contact_wechat or "").strip() or None

    deploy_cfg = default_deploy_config(merchant)
    if req.webhook_platform is not None:
        deploy_cfg["webhook_platform"] = req.webhook_platform
    if req.webhook_triggers is not None:
        deploy_cfg["webhook_triggers"] = {
            "claim_created": bool(req.webhook_triggers.get("claim_created", True)),
            "high_risk_fault": bool(req.webhook_triggers.get("high_risk_fault", True)),
        }
    merchant.deploy_config_json = deploy_cfg

    await db.commit()
    await db.refresh(merchant)
    return {
        "notify_webhook_url": merchant.notify_webhook_url,
        "contact_wechat": merchant.contact_wechat,
        "deploy_config": default_deploy_config(merchant),
    }


async def test_merchant_webhook(*, merchant: Merchant) -> dict[str, Any]:
    if not merchant.notify_webhook_url:
        raise HTTPException(status_code=400, detail="请先填写并保存企微/飞书 Webhook 地址后再测试推送")
    deploy_cfg = default_deploy_config(merchant)
    result = await send_webhook_notification(
        merchant.notify_webhook_url,
        platform=deploy_cfg["webhook_platform"],
        title="AKKK 群机器人连通性测试",
        model_code="TEST-DEMO",
        voucher_no="T888",
        part_or_reason="连通性测试 · 3分蓝色C型卡扣",
        verify_url=f"{settings.admin_base_url.rstrip('/')}/?code=T888",
        extra_note="来自商家后台「群告警与合规」真实测试消息",
    )
    return {
        "ok": result["ok"],
        "delivered": result["ok"],
        "platform": result["platform"],
        "http_status": result["http_status"],
        "provider_code": result["provider_code"],
        "provider_message": result["provider_message"],
        "raw_response": result["raw_response"],
        "detail": result["provider_message"],
    }


async def update_merchant_compliance(
    db: AsyncSession,
    *,
    merchant: Merchant,
    req: MerchantComplianceUpdateRequest,
) -> dict[str, Any]:
    is_cross_border = req.mode == "AMAZON_PURE_SUPPORT"
    merchant.cross_border_mode = is_cross_border

    deploy_cfg = default_deploy_config(merchant)
    compliance_opts = {
        "hide_external_links": bool(req.hide_external_links or is_cross_border),
        "force_multilang": bool(req.force_multilang),
        "show_no_return_notice": bool(req.show_no_return_notice),
    }
    deploy_cfg["compliance_options"] = compliance_opts
    merchant.deploy_config_json = deploy_cfg

    pm_res = await db.execute(select(ProductModel).where(ProductModel.merchant_id == merchant.id))
    models = list(pm_res.scalars().all())
    for pm in models:
        cfg = copy.deepcopy(pm.config_json or {})
        cfg["channel_compliance_profile"] = req.mode
        cfg["compliance_options"] = compliance_opts
        pm.config_json = cfg

    await db.commit()
    await db.refresh(merchant)
    return {
        "mode": req.mode,
        "cross_border_mode": bool(merchant.cross_border_mode),
        "compliance_options": compliance_opts,
        "updated_models": len(models),
    }


async def get_backup_status(db: AsyncSession, *, merchant: Merchant) -> dict[str, Any]:
    pm_count = int(
        (
            await db.execute(
                select(func.count(ProductModel.id)).where(ProductModel.merchant_id == merchant.id)
            )
        ).scalar_one()
        or 0
    )
    deploy_cfg = default_deploy_config(merchant)
    return {
        "models_count": pm_count,
        "last_backup": deploy_cfg.get("last_backup"),
    }


USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_.-]{3,32}$")
BEIJING_TZ = timezone(timedelta(hours=8))


async def list_merchant_users(db: AsyncSession, *, merchant: Merchant) -> dict[str, Any]:
    users = list(
        (await db.execute(select(MerchantUser).where(MerchantUser.merchant_id == merchant.id)))
        .scalars()
        .all()
    )
    claim_rows = list(
        (
            await db.execute(
                select(ClaimTicket.verified_by).where(
                    ClaimTicket.merchant_id == merchant.id,
                    ClaimTicket.status == "VERIFIED",
                    ClaimTicket.outcome != "STILL_RETURNED",
                    ClaimTicket.verified_by.is_not(None),
                )
            )
        )
        .scalars()
        .all()
    )
    verified_counts = Counter(str(uname).strip() for uname in claim_rows if uname)

    users.sort(key=lambda u: (0 if u.role == "owner" else 1, u.username.lower()))
    return {
        "items": [
            {
                "id": u.id,
                "username": u.username,
                "role": u.role,
                "is_active": bool(getattr(u, "is_active", True)),
                "verified_count": int(verified_counts.get(u.username, 0)),
            }
            for u in users
        ]
    }


async def create_merchant_cs_user(
    db: AsyncSession,
    *,
    merchant: Merchant,
    username: str,
    password: str,
) -> dict[str, Any]:
    cleaned_user = (username or "").strip()
    if not USERNAME_PATTERN.fullmatch(cleaned_user):
        raise HTTPException(
            status_code=400,
            detail="客服账号须为 3–32 位字母、数字、下划线或点号",
        )
    if len((password or "").strip()) < 6:
        raise HTTPException(status_code=400, detail="登录密码长度不能少于 6 位")

    dup = (
        await db.execute(
            select(MerchantUser.id).where(func.lower(MerchantUser.username) == cleaned_user.lower())
        )
    ).scalar_one_or_none()
    if dup:
        raise HTTPException(status_code=409, detail=f"账号 '{cleaned_user}' 已被占用，请更换其他用户名")

    user = MerchantUser(
        merchant_id=merchant.id,
        username=cleaned_user,
        password_hash=hash_password(password),
        role="cs",
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "is_active": bool(user.is_active),
        "verified_count": 0,
    }


async def update_merchant_user(
    db: AsyncSession,
    *,
    merchant: Merchant,
    operator: MerchantUser,
    user_id: str,
    is_active: bool | None = None,
    new_password: str | None = None,
) -> dict[str, Any]:
    target = (
        await db.execute(
            select(MerchantUser).where(
                MerchantUser.id == user_id,
                MerchantUser.merchant_id == merchant.id,
            )
        )
    ).scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="未找到该团队账号")

    if is_active is False:
        if target.id == operator.id:
            raise HTTPException(status_code=400, detail="禁止停用当前登录的管理员账号")
        if target.role == "owner":
            raise HTTPException(status_code=400, detail="老板主账号不可停用")

    if new_password is not None:
        if len(new_password.strip()) < 6:
            raise HTTPException(status_code=400, detail="重置密码长度不能少于 6 位")
        target.password_hash = hash_password(new_password)

    if is_active is not None:
        target.is_active = bool(is_active)

    await db.commit()
    await db.refresh(target)

    verified_cnt = int(
        (
            await db.execute(
                select(func.count(ClaimTicket.id)).where(
                    ClaimTicket.merchant_id == merchant.id,
                    ClaimTicket.status == "VERIFIED",
                    ClaimTicket.outcome != "STILL_RETURNED",
                    ClaimTicket.verified_by == target.username,
                )
            )
        ).scalar_one()
        or 0
    )
    return {
        "id": target.id,
        "username": target.username,
        "role": target.role,
        "is_active": bool(getattr(target, "is_active", True)),
        "verified_count": verified_cnt,
    }


async def build_merchant_weekly_report(
    db: AsyncSession,
    *,
    merchant: Merchant,
    now: datetime | None = None,
) -> dict[str, Any]:
    cur_utc = as_utc(now) if now else datetime.now(timezone.utc)
    bj_now = cur_utc.astimezone(BEIJING_TZ)
    iso_year, iso_week, _ = bj_now.isocalendar()
    week_key = f"{iso_year}-W{iso_week:02d}"
    cutoff_7d = cur_utc - timedelta(days=7)

    model_rows = list(
        (await db.execute(select(ProductModel).where(ProductModel.merchant_id == merchant.id))).scalars().all()
    )
    models_map = {pm.id: pm for pm in model_rows}

    ev_rows = list(
        (await db.execute(select(TelemetryEvent).where(TelemetryEvent.merchant_id == merchant.id))).scalars().all()
    )
    claim_rows = list(
        (await db.execute(select(ClaimTicket).where(ClaimTicket.merchant_id == merchant.id))).scalars().all()
    )

    uv_fps: set[str] = set()
    uv_null_scans = 0
    fault_solved_7d = 0
    reorder_clicks_7d = 0

    for ev in ev_rows:
        if not ev.created_at or as_utc(ev.created_at) < cutoff_7d:
            continue
        et = (ev.event_type or "").upper()
        if et == "SCAN":
            fp = (ev.device_fp_hash or "").strip()
            if fp:
                uv_fps.add(fp)
            else:
                uv_null_scans += 1
        elif et == "FAULT_SOLVED":
            fault_solved_7d += 1
        elif et == "REORDER_CLICK":
            reorder_clicks_7d += 1

    uv_scans_7d = len(uv_fps) + uv_null_scans

    total_effective_interceptions = 0
    verified_count_7d = 0
    still_returned_7d = 0
    spare_cost_7d = 0.0
    hard_net_saved_7d = 0.0
    cs_counts_7d: Counter[str] = Counter()
    cs_net_7d: Counter[str] = Counter()

    for c in claim_rows:
        if c.status == "VERIFIED" and c.outcome != "STILL_RETURNED":
            total_effective_interceptions += 1
        if not c.created_at or as_utc(c.created_at) < cutoff_7d:
            continue
        pm = models_map.get(c.model_id)
        if c.status == "VERIFIED":
            cost = 0.0 if c.outcome == "SELF_FIXED_NO_PART" else max(float(c.spare_part_cost or 0.0), 0.0)
            spare_cost_7d += cost
            if c.outcome == "STILL_RETURNED":
                still_returned_7d += 1
            else:
                verified_count_7d += 1
                loss = float(c.return_loss_avoided or 0.0)
                if loss <= 0:
                    loss = get_model_unit_return_loss(pm, merchant)
                net_val = round(max(loss - cost, 0.0), 2)
                hard_net_saved_7d += net_val
                uname = c.verified_by or "未记录"
                cs_counts_7d[uname] += 1
                cs_net_7d[uname] += net_val

    hard_net_saved_7d = round(hard_net_saved_7d, 2)
    spare_cost_7d = round(spare_cost_7d, 2)
    sym = "$" if (merchant.currency or "").upper() == "USD" else "¥"

    if total_effective_interceptions >= 10:
        milestone_level = 10
    elif total_effective_interceptions >= 5:
        milestone_level = 5
    else:
        milestone_level = 0

    renewal_notice_included = milestone_level >= 5
    cs_leaderboard = [
        {
            "username": uname,
            "verified_count": cnt,
            "net_saved_amount": round(cs_net_7d[uname], 2),
        }
        for uname, cnt in cs_counts_7d.most_common(3)
    ]

    lines = [
        f"> **统计周期**：近 7 天（{week_key} · 0 水分财务对账口径）",
        f"> **本周硬省退货净额**：**{sym}{hard_net_saved_7d:.2f}**（有效拦截 {verified_count_7d} 单，扣除配件成本 {sym}{spare_cost_7d:.2f}）",
    ]
    if still_returned_7d > 0:
        lines.append(f"> **诚实扣回仍退货**：已自动扣除 {still_returned_7d} 单（计为 {sym}0.00）")
    lines.append(f"> **本周省人工自愈**：{fault_solved_7d} 人次 · **扫码独立设备**：{uv_scans_7d} 台")
    lines.append(f"> **原厂耗材复购点击**：{reorder_clicks_7d} 次")

    if cs_leaderboard:
        rank_text = " / ".join(
            f"{row['username']}({row['verified_count']}单·净省{sym}{row['net_saved_amount']:.0f})"
            for row in cs_leaderboard
        )
        lines.append(f"> **本周客服拦退货功臣榜**：{rank_text}")

    if renewal_notice_included:
        lines.append(
            f"> 🎯 **实省战绩达标（累计有效拦截 {total_effective_interceptions} 单）**："
            "已达第 5–10 单试跑验证里程碑，**联系续年费立赠 3,000 张大货卷筒贴**！"
        )

    title = f"【{merchant.name}】AKKK 老板省钱周报 ({week_key})"
    return {
        "week_key": week_key,
        "title": title,
        "markdown_body": "\n".join(lines),
        "hard_net_saved_7d": hard_net_saved_7d,
        "verified_count_7d": verified_count_7d,
        "spare_cost_7d": spare_cost_7d,
        "still_returned_7d": still_returned_7d,
        "fault_solved_7d": fault_solved_7d,
        "reorder_clicks_7d": reorder_clicks_7d,
        "uv_scans_7d": uv_scans_7d,
        "total_effective_interceptions": total_effective_interceptions,
        "milestone_level": milestone_level,
        "renewal_notice_included": renewal_notice_included,
        "cs_leaderboard": cs_leaderboard,
    }


async def push_merchant_weekly_report(
    db: AsyncSession,
    *,
    merchant: Merchant,
    force: bool = False,
    now: datetime | None = None,
) -> dict[str, Any]:
    report = await build_merchant_weekly_report(db, merchant=merchant, now=now)
    week_key = str(report["week_key"])

    if not merchant.notify_webhook_url or not merchant.notify_webhook_url.strip():
        if force:
            raise HTTPException(status_code=400, detail="请先在「贴纸部署 -> 群告警与合规」配置并保存企微/飞书 Webhook")
        return {
            "ok": False,
            "delivered": False,
            "skipped": True,
            "reason": "no_webhook",
            "week_key": week_key,
            "report": report,
        }

    deploy_cfg = default_deploy_config(merchant)
    if not force and deploy_cfg.get("last_weekly_report_week") == week_key:
        return {
            "ok": True,
            "delivered": False,
            "skipped": True,
            "reason": "already_sent_this_week",
            "week_key": week_key,
            "report": report,
        }

    result = await send_markdown_webhook(
        merchant.notify_webhook_url,
        platform=deploy_cfg["webhook_platform"],
        title=report["title"],
        markdown_body=report["markdown_body"],
        action_url=f"{settings.admin_base_url.rstrip('/')}/dashboard",
        action_label="打开省钱看板核对明细",
    )

    if result["ok"]:
        if force:
            deploy_cfg["last_manual_weekly_report_at"] = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        else:
            deploy_cfg["last_weekly_report_week"] = week_key
        prev_level = int(deploy_cfg.get("milestone_notified_level") or 0)
        cur_level = int(report["milestone_level"])
        if cur_level > prev_level:
            deploy_cfg["milestone_notified_level"] = cur_level
        merchant.deploy_config_json = deploy_cfg
        await db.commit()
        await db.refresh(merchant)

    return {
        "ok": result["ok"],
        "delivered": result["ok"],
        "skipped": False,
        "week_key": week_key,
        "platform": result["platform"],
        "http_status": result["http_status"],
        "provider_code": result["provider_code"],
        "provider_message": result["provider_message"],
        "raw_response": result["raw_response"],
        "report": report,
    }
