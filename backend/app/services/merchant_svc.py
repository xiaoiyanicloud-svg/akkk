from __future__ import annotations

from collections import Counter
import asyncio
import copy
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import math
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
from app.models.db_models import ClaimTicket, Merchant, MerchantUser, ProductEntry, ProductModel, ProfileItem, Publication, ReleaseSnapshot, SourceBinding, TelemetryEvent
from app.services.source_inbox_svc import activate_reserved_entries, ensure_product_entries
from app.schemas.guide import (
    ChannelConfigUpdateRequest,
    GuideAuthorizeRequest,
    GuideCreateUpdateRequest,
    MerchantComplianceUpdateRequest,
    MerchantSettingsUpdateRequest,
    ProductCreateRequest,
    ProductUpdateRequest,
)
from app.services.guide_materials import batch_directory, cleanup_deleted_batch, has_valid_video_header
from app.services.sticker_svc import sticker_issue
from app.services.legacy_media import check_media
from app.services.sample_scan import lock_product
from app.services.legacy_draft import SHARED_FIELDS, review_digest, stage_commercials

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
        **({"channel_ceiling": "AMAZON_PURE_SUPPORT"} if raw.get("channel_ceiling") == "AMAZON_PURE_SUPPORT" else {}),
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


def _legacy_template_issue(cfg: dict) -> str:
    """旧模板仅对明确冲突给出阻断，不猜测未知品类，也不为新版指南分配模板。"""
    if cfg.get("template_type") != "water_v1":
        return ""
    names = cfg.get("product_name") or {}
    text = " ".join(str(v) for v in names.values()) if isinstance(names, dict) else str(names)
    if re.search(r"打印机|打印设备|打印笔|\b(?:3d[ -]?)?printer\b|\b(?:3d[ -]?)?drucker\b", text, re.I):
        return "水饮模板不适用于打印设备。已保留草稿和原件，请按实际机型整理独立指南，不能使用水饮操作和安全提示发布。"
    return ""


def _check_legacy_release(cfg: dict, content: dict) -> None:
    issue = _legacy_template_issue(cfg)
    if issue:
        raise HTTPException(422, issue)
    # 新建空批次只保留短码。联络资料、空行和配件价格均不等于买家能使用的指南。
    def langs(value):
        return {k for k, v in value.items() if k in {"zh", "en", "de"} and isinstance(v, str) and v.strip()} if isinstance(value, dict) else set()

    if any(langs(item.get("name")) for item in content.get("unboxing_items") or [] if isinstance(item, dict)):
        return
    if any(langs(step.get("title")) & langs(step.get("instruction"))
           for step in content.get("steps") or [] if isinstance(step, dict)):
        return
    if any(langs(card.get("symptom_title")) & langs(card.get("symptom_desc"))
           for card in content.get("fault_cards") or [] if isinstance(card, dict)):
        return
    raise HTTPException(422, "本批次没有可展示的指南。请先保存开箱物品、完整操作步骤或故障说明，空稿不能授权。")


# SQL 默认只剔除半角空格，须与历史 Python str.strip() 的空白集合一致。
_DEVICE_WHITESPACE = (
    "\t\n\v\f\r\x1c\x1d\x1e\x1f \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004"
    "\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"
)


async def _workspace_scans(db: AsyncSession, merchant_id: str) -> dict[str, tuple[int, int]]:
    """按机型聚合。具名设备去重，缺失或空白的设备号每条独计。"""
    trim = func.btrim if db.get_bind().dialect.name == "postgresql" else func.trim
    fp = func.nullif(trim(TelemetryEvent.device_fp_hash, _DEVICE_WHITESPACE), "")
    rows = await db.execute(
        select(
            TelemetryEvent.model_id,
            func.count(),
            func.count(func.distinct(fp)) + (func.count() - func.count(fp)),
        )
        .where(TelemetryEvent.merchant_id == merchant_id, TelemetryEvent.event_type == "SCAN")
        .group_by(TelemetryEvent.model_id)
    )
    return {mid: (total, unique) for mid, total, unique in rows}


async def list_merchant_workspace(db: AsyncSession, *, merchant: Merchant) -> dict[str, Any]:
    pm_res = await db.execute(
        select(ProductModel)
        .where(ProductModel.merchant_id == merchant.id)
        .order_by(ProductModel.id.asc())
    )
    models = list(pm_res.scalars().all())

    products_out: list[dict[str, Any]] = []
    from app.services.official_state_svc import resolve_workspace_states
    from app.services.support_contact import contact_info
    from app.services.guide_directory import release_enabled

    scans = await _workspace_scans(db, merchant.id) if models else {}
    states = await resolve_workspace_states(db, merchant=merchant, models=models)
    for pm in models:
        cfg = pm.config_json or {}
        short_code = str(cfg.get("short_code") or pm.id)
        compliance = effective_model_compliance(cfg, merchant)
        scan_cnt, uv_cnt = scans.get(pm.id, (0, 0))
        off_state = states[pm.id]

        guides_out: list[dict[str, Any]] = []
        has_any_published = False
        for b in cfg.get("batches", []):
            # Strict batch-level authorization: never fall back to top-level product content_confirmed_at
            confirmed_at = b.get("content_confirmed_at")
            if bool(confirmed_at) and b.get("is_active") is True:
                has_any_published = True
            draft_meta = b.get("draft_meta") if isinstance(b.get("draft_meta"), dict) else {}
            has_draft = bool(
                b.get("has_unpublished_draft")
                or ("draft_content" in b and b.get("draft_content"))
                or bool(draft_meta)
            )
            guides_out.append(
                {
                    "id": b.get("guide_id") or f"guide_{pm.id}_{b.get('batch_code', 'std')}",
                    "batch_code": draft_meta.get("batch_code") or b.get("batch_code") or "STD",
                    "published_batch_code": b.get("batch_code") or "STD",
                    "version_no": int(b.get("draft_version_no") or b.get("version_no", 1)),
                    "published_version_no": int(b.get("version_no", 1)),
                    "review_digest": review_digest(pm, merchant, cfg, b),
                    "batch_label_i18n": draft_meta.get("batch_label_i18n") or b.get("batch_label_i18n") or {"zh": b.get("batch_code", "默认批次")},
                    "batch_thumb_url": draft_meta["batch_thumb_url"] if "batch_thumb_url" in draft_meta else b.get("batch_thumb_url"),
                    "is_active": b.get("is_active") is True,
                    "content_confirmed_by": b.get("content_confirmed_by"),
                    "content_confirmed_at": confirmed_at,
                    "has_unpublished_draft": has_draft,
                    "content": b.get("draft_content") or b.get("content") or {},
                }
            )

        draft_comm = cfg.get("draft_commercials") if isinstance(cfg.get("draft_commercials"), dict) else {}
        products_out.append(
            {
                **contact_info(cfg, compliance),
                "id": pm.id,
                "model_code": pm.code,
                "read_mode": off_state.read_mode,
                "official_status": off_state.status,
                "release_no": off_state.release_no,
                "state_event_id": pm.state_event_id,
                "name_i18n": cfg.get("product_name") or {"zh": pm.code, "en": pm.code},
                "brand_name_i18n": cfg.get("brand_name") or {"zh": merchant.name, "en": merchant.name},
                "template_type": cfg.get("template_type", "water_v1"),
                "legacy_template_issue": _legacy_template_issue(cfg) if off_state.read_mode != "v1" else "",
                "currency": cfg.get("currency") or merchant.currency,
                "unit_return_loss": float(cfg.get("unit_return_loss", merchant.unit_save_cost)),
                "loss_confirmed_by": cfg.get("loss_confirmed_by"),
                "has_unpublished_commercial_draft": bool(draft_comm) if has_any_published else False,
                "spares": draft_comm.get("spares") if "spares" in draft_comm else (cfg.get("spares") or []),
                "emergency_contact": draft_comm.get("emergency_contact") if "emergency_contact" in draft_comm else (cfg.get("emergency_contact") or {}),
                "service_commitments": draft_comm.get("service_commitments") if "service_commitments" in draft_comm else (cfg.get("service_commitments") or []),
                "safety_notice_preset": draft_comm.get("safety_notice_preset") if "safety_notice_preset" in draft_comm else (cfg.get("safety_notice_preset") or "general"),
                "safety_notice_custom": draft_comm.get("safety_notice_custom") if "safety_notice_custom" in draft_comm else (cfg.get("safety_notice_custom") or {}),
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
        "guide_release_enabled": release_enabled(),
    }


def check_channel_ceiling(merchant: Merchant, channel: str) -> None:
    if (merchant.deploy_config_json or {}).get("channel_ceiling") == "AMAZON_PURE_SUPPORT" and channel != "AMAZON_PURE_SUPPORT":
        raise HTTPException(403, "本企业只获准站内支持，不能改为直销渠道")


async def create_product_and_channel(
    db: AsyncSession,
    *,
    merchant: Merchant,
    req: ProductCreateRequest,
    flush_only: bool = False,
) -> dict[str, Any]:
    check_channel_ceiling(merchant, req.channel_compliance_profile)
    short_code = re.sub(r"[^a-z0-9_-]", "", req.short_code.strip().lower())
    if not short_code:
        raise HTTPException(status_code=400, detail="短码只能包含小写字母、数字、下划线或短横线")

    model_code = req.model_code.strip()
    if not model_code:
        raise HTTPException(status_code=400, detail="机型编码不能为空")

    dup_id = await db.get(ProductModel, short_code)
    reserved_entry = (
        await db.execute(select(ProductEntry).where(ProductEntry.token_key == short_code))
    ).scalar_one_or_none()
    if dup_id or reserved_entry:
        raise HTTPException(status_code=409, detail="该短码已被永久入口占用，请换一个短码")

    dup_code = (
        await db.execute(select(ProductModel.id).where(
            ProductModel.merchant_id == merchant.id,
            func.lower(ProductModel.code) == model_code.lower(),
        ))
    ).scalar_one_or_none()
    if dup_code:
        raise HTTPException(status_code=409, detail=f"本企业已存在机型编码 {model_code}")

    # A recreated model must not inherit private uploads from a previously deleted batch.
    guide_id = f"guide_{uuid.uuid4().hex[:16]}"
    batch_code = f"{model_code}-STD"
    empty_content = {
        "schema_version": "1.2",
        "supported_langs": ["zh", "en"],
        "spec_options": [],
        "unboxing_items": [],
        "steps": [],
        "fault_cards": [],
    }

    config_json = {
        "short_code": short_code,
        "region_profile": "global" if merchant.cross_border_mode else "cn",
        "brand_name": req.brand_name_i18n or {"zh": merchant.name, "en": merchant.name},
        "product_id": short_code,
        "model_code": model_code,
        "entry_policy": "explicit_tokens",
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
                "zh": "扫码查看官方产品使用指南",
                "en": "Scan for Official Product Guide",
            },
        },
        "emergency_contact": {
            "label": "官方售后技术支持",
            "phone": "",
            "email": "",
            "note": "",
        },
        "content_confirmed_at": None,
        "spares": [],
        "service_commitments": [],
        "batches": [
            {
                "guide_id": guide_id,
                "batch_code": batch_code,
                "version_no": 1,
                "batch_label_i18n": {"zh": "默认标准出厂批次", "en": "Standard Batch"},
                "batch_thumb_url": None,
                "is_active": False,
                "content_confirmed_by": None,
                "content_confirmed_at": None,
                "has_unpublished_draft": True,
                "content": empty_content,
                "draft_content": empty_content,
            }
        ],
    }

    pm = ProductModel(
        id=short_code,
        merchant_id=merchant.id,
        code=model_code,
        config_json=config_json,
    )
    from sqlalchemy.exc import IntegrityError

    try:
        db.add(pm)
        await db.flush()
        await ensure_product_entries(
            db,
            merchant_id=merchant.id,
            product_id=pm.id,
            short_code=short_code,
            compliance=req.channel_compliance_profile,
            is_published=False,
        )
        if flush_only:
            await db.flush()
        else:
            await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="本企业机型编码或短码已被占用，请刷新后重试") from None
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
    await lock_product(db, product_id, merchant.id)
    res = await db.execute(
        select(ProductModel).where(ProductModel.id == product_id, ProductModel.merchant_id == merchant.id)
    )
    pm = res.scalar_one_or_none()
    if not pm:
        raise HTTPException(status_code=404, detail="Product not found")
    if getattr(pm, "read_mode", "legacy") == "v1" or pm.state_event_id:
        raise HTTPException(status_code=409, detail="该机型已切换至 V1.0 发布中心管理，禁止通过旧版指南接口修改或发布")

    cfg = copy.deepcopy(pm.config_json or {})
    has_published_batch = stage_commercials(cfg, req)
    pm.row_revision += 1

    pm.config_json = cfg
    await db.commit()
    return {
        "product_id": pm.id,
        "unit_return_loss": cfg["unit_return_loss"],
        "loss_confirmed_by": cfg["loss_confirmed_by"],
        "spares_count": len(req.spares),
        "staged_as_draft": has_published_batch,
    }


async def save_or_update_guide(
    db: AsyncSession,
    *,
    merchant: Merchant,
    req: GuideCreateUpdateRequest,
    guide_id: str | None = None,
) -> dict[str, Any]:
    await lock_product(db, req.product_id, merchant.id)
    res = await db.execute(
        select(ProductModel).where(ProductModel.id == req.product_id, ProductModel.merchant_id == merchant.id)
    )
    pm = res.scalar_one_or_none()
    if not pm:
        raise HTTPException(status_code=404, detail="Product not found")
    if getattr(pm, "read_mode", "legacy") == "v1" or pm.state_event_id:
        raise HTTPException(status_code=409, detail="该机型已切换至 V1.0 发布中心管理，禁止通过旧版指南接口修改或发布")

    validated = req.content.model_dump()
    cfg = copy.deepcopy(pm.config_json or {})
    batches = list(cfg.get("batches", []))
    code = req.batch_code.strip().casefold()
    if not code:
        raise HTTPException(422, "请填写批次代码")
    if any(b.get("guide_id") != guide_id and code in (
            str(b.get("batch_code") or "").strip().casefold(),
            str((b.get("draft_meta") or {}).get("batch_code") or "").strip().casefold()) for b in batches):
        raise HTTPException(409, "本款已有同名批次，请核对现有批次或改用其他代码")
    if not guide_id and (req.commercials is not None or req.expected_review):
        raise HTTPException(422, "请先建立批次，再合并保存本稿及服务信息")

    if guide_id:
        target = next((b for b in batches if b.get("guide_id") == guide_id), None)
        if not target:
            raise HTTPException(status_code=404, detail="Guide batch not found")
        if req.commercials is not None and not req.expected_review:
            raise HTTPException(422, "请重新读取本批次后保存服务信息")
        if req.expected_review and req.expected_review != review_digest(pm, merchant, cfg, target):
            raise HTTPException(409, "本批次或共用信息已有更新，本次没有保存。请保留输入并与最新稿核对")
        if req.commercials is not None:
            stage_commercials(cfg, req.commercials)
        is_published = bool(str(target.get("content_confirmed_at") or "").strip())
        if is_published:
            # Never mutate live published batch_code, label, thumbnail, version_no, or content before authorization.
            next_ver = int(target.get("draft_version_no") or target.get("version_no", 1)) + 1
            target["draft_version_no"] = next_ver
            draft_meta: dict[str, Any] = {
                "batch_code": req.batch_code.strip(),
                "batch_label_i18n": req.batch_label_i18n,
            }
            if req.batch_thumb_url is not None:
                draft_meta["batch_thumb_url"] = req.batch_thumb_url
            target["draft_meta"] = draft_meta
            target["draft_content"] = validated
            target["has_unpublished_draft"] = True
        else:
            next_ver = int(target.get("version_no", 1)) + 1
            target["version_no"] = next_ver
            target["batch_code"] = req.batch_code.strip()
            target["batch_label_i18n"] = req.batch_label_i18n
            if req.batch_thumb_url is not None:
                target["batch_thumb_url"] = req.batch_thumb_url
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
                "batch_thumb_url": req.batch_thumb_url or None,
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
    pm.row_revision += 1
    digest = review_digest(pm, merchant, cfg, next(b for b in batches if b["guide_id"] == out_guide_id))
    await db.commit()
    return {
        "guide_id": out_guide_id,
        "review_digest": digest,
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
    query = select(ProductModel).where(ProductModel.merchant_id == merchant.id)
    if req.product_id:
        await lock_product(db, req.product_id, merchant.id)
        query = query.where(ProductModel.id == req.product_id)
    res = await db.execute(query)
    models = list(res.scalars().all())

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    confirmed_by = req.confirmed_by.strip()

    for pm in models:
        cfg = copy.deepcopy(pm.config_json or {})
        batches = list(cfg.get("batches", []))
        target = next((b for b in batches if b.get("guide_id") == guide_id), None)
        if not target:
            continue
        if getattr(pm, "read_mode", "legacy") == "v1" or pm.state_event_id:
            raise HTTPException(status_code=409, detail="该机型已切换至 V1.0 发布中心管理，禁止通过旧版指南接口授权上线")

        if not confirmed_by:
            raise HTTPException(422, "请输入授权人姓名")
        _check_legacy_release(cfg, target.get("draft_content") or target.get("content") or {})
        if not req.agreed or not req.expected_review or not req.product_id:
            raise HTTPException(422, "请在最新版工作台重新核对当前稿并明确同意授权声明")
        if (target.get("is_active") and target.get("content_confirmed_at")
                and target.get("confirmed_review") == req.expected_review
                and target.get("content_confirmed_by") == confirmed_by
                and not target.get("has_unpublished_draft") and "draft_commercials" not in cfg):
            return {"guide_id": guide_id, "content_confirmed_by": confirmed_by,
                    "content_confirmed_at": target["content_confirmed_at"], "idempotent_replay": True}
        if req.expected_review != review_digest(pm, merchant, cfg, target):
            raise HTTPException(409, "核对后批次或共用信息已变化，本次未发布。请重新查看当前稿再授权")

        if isinstance(target.get("draft_meta"), dict):
            dm = target.pop("draft_meta")
            if dm.get("batch_code"):
                target["batch_code"] = dm["batch_code"]
            if dm.get("batch_label_i18n"):
                target["batch_label_i18n"] = dm["batch_label_i18n"]
            if "batch_thumb_url" in dm:
                target["batch_thumb_url"] = dm["batch_thumb_url"]
        if "draft_version_no" in target:
            target["version_no"] = max(int(target.get("version_no", 1)), int(target.pop("draft_version_no") or 1))
        if "draft_content" in target and target["draft_content"]:
            target["content"] = target["draft_content"]
            target.pop("draft_content", None)
        if isinstance(cfg.get("draft_commercials"), dict):
            dc = cfg.pop("draft_commercials")
            for key in SHARED_FIELDS:
                if key in dc and dc[key] is not None:
                    cfg[key] = dc[key]
        from app.services.legacy_public import checked_commitments, _effective_compliance
        cfg["service_commitments"] = checked_commitments(cfg, merchant, strict=True)
        check_media(cfg, [target], merchant.id, _effective_compliance(cfg, merchant) == "AMAZON_PURE_SUPPORT", strict=True)
        target["has_unpublished_draft"] = False
        target["is_active"] = True
        target["content_confirmed_by"] = confirmed_by
        target["content_confirmed_at"] = now_iso
        target["confirmed_review"] = req.expected_review
        pm.row_revision += 1
        cfg["batches"] = batches
        # Do NOT write product-level content_confirmed_at so other unconfirmed batches can never inherit authorization.
        pm.config_json = cfg
        await ensure_product_entries(
            db,
            merchant_id=merchant.id,
            product_id=pm.id,
            short_code=str(cfg.get("short_code") or pm.id),
            model_code=pm.code if cfg.get("entry_policy") != "explicit_tokens" else None,
            compliance=cfg.get("channel_compliance_profile"),
            is_published=True,
        )
        await activate_reserved_entries(db, merchant_id=merchant.id, product_id=pm.id, now=datetime.now(timezone.utc))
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
    pm = (
        await db.execute(select(ProductModel).where(
            ProductModel.merchant_id == merchant.id, ProductModel.id == channel_id,
        ))
    ).scalar_one_or_none()
    if pm is None:
        pm = (
            await db.execute(select(ProductModel).where(
                ProductModel.merchant_id == merchant.id,
                func.lower(ProductModel.code) == channel_id.lower(),
            ))
        ).scalar_one_or_none()
    if not pm:
        raise HTTPException(status_code=404, detail="Channel not found")

    check_channel_ceiling(merchant, req.channel_compliance_profile)
    await lock_product(db, pm.id, merchant.id)
    await db.refresh(pm)
    cfg = copy.deepcopy(pm.config_json or {})
    cfg["channel_compliance_profile"] = req.channel_compliance_profile
    existing_sticker = dict(cfg.get("sticker_config") or {})
    existing_sticker.update(req.sticker_config_json or {})
    titles = existing_sticker.get("title", {})
    if not isinstance(titles, dict):
        raise HTTPException(422, "请按语种填写贴纸引导短句")
    restricted = req.channel_compliance_profile == "AMAZON_PURE_SUPPORT" or merchant.cross_border_mode
    for text in [*titles.values(), existing_sticker.get("anti_mix_tag", "")]:
        issue = sticker_issue(text, restricted)
        if issue:
            raise HTTPException(400, issue)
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
        raise HTTPException(status_code=400, detail="图片不能为空且不得超过 10 MiB")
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

    if not has_valid_video_header(ext, raw_bytes):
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

    binding_cnt = int(
        (
            await db.execute(
                select(func.count(SourceBinding.id)).where(
                    SourceBinding.merchant_id == merchant.id,
                    SourceBinding.product_id == pm.id,
                )
            )
        ).scalar_one()
        or 0
    )
    if binding_cnt > 0:
        raise HTTPException(
            status_code=409,
            detail=f"该机型已关联 {binding_cnt} 条标准原件授权记录，为保留资料追溯链禁止硬删",
        )

    profile_item_cnt = int(
        (
            await db.execute(
                select(func.count(ProfileItem.item_id)).where(
                    ProfileItem.merchant_id == merchant.id,
                    ProfileItem.product_id == pm.id,
                )
            )
        ).scalar_one()
        or 0
    )
    if profile_item_cnt > 0:
        raise HTTPException(
            status_code=409,
            detail=f"该机型已存在 {profile_item_cnt} 项知识档案修订记录，为保留核准与追溯历史禁止硬删",
        )

    pub_or_snap_cnt = int(
        (
            await db.execute(
                select(func.count(ReleaseSnapshot.snapshot_id)).where(
                    ReleaseSnapshot.merchant_id == merchant.id,
                    ReleaseSnapshot.product_id == pm.id,
                )
            )
        ).scalar_one()
        or 0
    ) + int(
        (
            await db.execute(
                select(func.count(Publication.event_id)).where(
                    Publication.merchant_id == merchant.id,
                    Publication.product_id == pm.id,
                )
            )
        ).scalar_one()
        or 0
    )
    if pub_or_snap_cnt > 0:
        raise HTTPException(
            status_code=409,
            detail="该机型已存在候选快照或正式发布流水，为保障追溯审计禁止硬删",
        )

    ever_active = (
        await db.execute(select(ProductEntry.entry_id).where(
            ProductEntry.product_id == pm.id,
            ProductEntry.merchant_id == merchant.id,
            (ProductEntry.status != "reserved") | (ProductEntry.activated_at.is_not(None)),
        ).limit(1))
    ).scalar_one_or_none()
    if ever_active:
        raise HTTPException(status_code=409, detail="已启用过的永久入口不可释放，请改用暂停或停用入口")

    await db.execute(
        delete(TelemetryEvent).where(TelemetryEvent.merchant_id == merchant.id, TelemetryEvent.model_id == pm.id)
    )
    await db.execute(
        delete(ProductEntry).where(ProductEntry.merchant_id == merchant.id, ProductEntry.product_id == pm.id)
    )
    folders = [
        batch_directory(merchant.id, pm.id, b.get("guide_id") or f"guide_{pm.id}_{b.get('batch_code', 'std')}")
        for b in (pm.config_json or {}).get("batches", [])
    ]
    await db.delete(pm)
    await db.commit()
    for folder in folders:
        await asyncio.to_thread(cleanup_deleted_batch, folder)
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
        if getattr(pm, "read_mode", "legacy") == "v1" or pm.state_event_id:
            raise HTTPException(status_code=409, detail="该机型已切换至 V1.0 发布中心管理，禁止通过旧版接口删除批次")
        if len(batches) <= 1:
            raise HTTPException(status_code=400, detail="每个机型至少须保留 1 个硬件批次，无法删除最后一个批次")
        target = batches[idx]
        if (target.get("is_active") is True) and bool(target.get("content_confirmed_at")):
            other_live = any(
                i != idx and (b.get("is_active") is True) and bool(b.get("content_confirmed_at"))
                for i, b in enumerate(batches)
            )
            if not other_live:
                raise HTTPException(status_code=400, detail="无法删除最后一个已上线发布的硬件批次，请先发布其他批次")
        folder = batch_directory(merchant.id, pm.id, guide_id)
        batches.pop(idx)
        cfg["batches"] = batches
        pm.config_json = cfg
        await db.commit()
        await asyncio.to_thread(cleanup_deleted_batch, folder)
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
        if getattr(pm, "read_mode", "legacy") == "v1" or pm.state_event_id:
            raise HTTPException(status_code=409, detail="该机型已切换至 V1.0 发布中心管理，禁止通过旧版接口启停批次")
        if is_active and not target.get("content_confirmed_at"):
            raise HTTPException(status_code=400, detail="该批次尚未官方授权发布，请先点击「发布上线」后再启用")
        if is_active:
            _check_legacy_release(cfg, target.get("content") or {})
            from app.services.legacy_public import _effective_compliance
            check_media(cfg, [target], merchant.id, _effective_compliance(cfg, merchant) == "AMAZON_PURE_SUPPORT", strict=True)
        if not is_active:
            other_active = any(b.get("guide_id") != guide_id and (b.get("is_active") is True) for b in batches)
            if not other_active:
                raise HTTPException(status_code=400, detail="每个机型至少须保留 1 个启用中的硬件批次")
            if bool(target.get("content_confirmed_at")):
                other_live = any(
                    b.get("guide_id") != guide_id
                    and (b.get("is_active") is True)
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
    check_channel_ceiling(merchant, req.mode)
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


@dataclass(frozen=True)
class ClaimAccounting:
    final: bool = False
    needs_review: bool = False
    cost: float | None = None
    avoided: float | None = None

    @property
    def net(self) -> float | None:
        return round(self.avoided - self.cost, 2) if self.cost is not None and self.avoided is not None else None


def claim_accounting(ticket: ClaimTicket, merchant: Merchant) -> ClaimAccounting:
    """只读解释 T05。费用快照、今日设置和核销动作都不是实际发生的凭据。"""
    if ticket.status != "VERIFIED":
        return ClaimAccounting()
    if ticket.outcome == "UNVERIFIED":
        return ClaimAccounting(needs_review=not ticket.verified_at)
    if not ticket.outcome_at or not ticket.verified_at or ticket.outcome not in {
        "INTERCEPTED_RETURN", "SELF_FIXED_NO_PART", "STILL_RETURNED"
    }:
        return ClaimAccounting(needs_review=True)

    basis = ticket.financial_basis if isinstance(ticket.financial_basis, dict) else {}

    def has_ref(field: str) -> bool:
        return isinstance(basis.get(field), str) and bool(basis[field].strip())

    def amount(field: str) -> float | None:
        value = basis.get(field)
        if (
            basis.get("currency") != merchant.currency or not has_ref(field + "_ref")
            or type(value) not in (float, int) or not (0 <= value <= 1e15 and math.isfinite(value))
        ):
            return None
        return round(value, 2)

    cost = amount("actual_cost")
    avoided = 0.0
    if ticket.outcome == "INTERCEPTED_RETURN":
        if not all(has_ref(k) for k in ("return_intent_ref", "intervention_ref", "retention_ref")):
            return ClaimAccounting(needs_review=True)
        avoided = amount("avoided_loss")
    elif ticket.outcome == "SELF_FIXED_NO_PART" and "actual_cost" not in basis:
        cost = 0.0
    return ClaimAccounting(final=True, cost=cost, avoided=avoided)


def _in_period(dt: datetime | None, start: datetime | None, end: datetime | None) -> bool:
    if dt is None:
        return False
    utc = as_utc(dt)
    return (start is None or utc >= start) and (end is None or utc < end)


def claim_in_period(ticket: ClaimTicket, start: datetime | None, end: datetime | None) -> bool:
    if ticket.status == "VERIFIED":
        return (
            _in_period(ticket.verified_at, start, end) or _in_period(ticket.outcome_at, start, end)
            or (start is None and ticket.verified_at is None)
        )
    return _in_period(ticket.created_at, start, end)


def compute_honest_period_metrics(
    claims: list[ClaimTicket],
    models_map: dict[str, ProductModel],
    merchant: Merchant,
    *,
    start_dt: datetime | None = None,
    end_dt: datetime | None = None,
) -> dict[str, Any]:
    """核销按 verified_at，结果按 outcome_at。老账不猜发生日期或沿用当前费用。"""
    pending = verified = intercepted = self_fixed = returned = unconfirmed = legacy = 0
    gross = estimate = cost = 0.0
    cost_unknown = loss_unknown = False
    cs_counts: Counter[str] = Counter()
    cs_gross: Counter[str] = Counter()
    cs_net: Counter[str] = Counter()
    unknown_loss_users: set[str] = set()
    unknown_net_users: set[str] = set()
    seen: set[str] = set()
    for ticket in claims:
        if ticket.id in seen or ticket.merchant_id != merchant.id or not claim_in_period(ticket, start_dt, end_dt):
            continue
        seen.add(ticket.id)
        if ticket.status != "VERIFIED":
            pending += 1
            continue
        verified += int(_in_period(ticket.verified_at, start_dt, end_dt))
        row = claim_accounting(ticket, merchant)
        if not row.final:
            unconfirmed += 1
            legacy += int(row.needs_review)
            cost_unknown = True
            continue
        if not _in_period(ticket.outcome_at, start_dt, end_dt):
            continue
        cost_unknown |= row.cost is None
        loss_unknown |= row.avoided is None
        cost += row.cost or 0.0
        if ticket.outcome == "STILL_RETURNED":
            returned += 1
        elif ticket.outcome == "SELF_FIXED_NO_PART":
            self_fixed += 1
        elif ticket.outcome == "INTERCEPTED_RETURN":
            intercepted += 1
            gross += row.avoided or 0.0
            estimate += get_model_unit_return_loss(models_map.get(ticket.model_id), merchant)
            user = ticket.verified_by or "未记录"
            cs_counts[user] += 1
            if row.avoided is None:
                unknown_loss_users.add(user)
            if row.net is None:
                unknown_net_users.add(user)
            cs_gross[user] += row.avoided or 0.0
            cs_net[user] += row.net or 0.0

    has_result = bool(intercepted + returned + self_fixed)
    return {
        "pending_claims_count": pending,
        "verified_claims_count": verified,
        "unconfirmed_count": unconfirmed,
        "legacy_review_count": legacy,
        "intercepted_return_count": intercepted,
        "self_fixed_count": self_fixed,
        "still_returned_count": returned,
        "verified_claims_saved": None if loss_unknown else round(gross, 2),
        "live_verified_claims_est": round(estimate, 2),
        "total_spare_cost": None if cost_unknown or not has_result else round(cost, 2),
        "hard_net_saved": None if cost_unknown or loss_unknown or not has_result else round(gross - cost, 2),
        "cs_counts": cs_counts,
        "cs_gross": {u: None if u in unknown_loss_users else round(cs_gross[u], 2) for u in cs_counts},
        "cs_net": {u: None if u in unknown_net_users else round(cs_net[u], 2) for u in cs_counts},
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

    total_effective_interceptions = compute_honest_period_metrics(
        claim_rows, models_map, merchant, end_dt=cur_utc
    )["intercepted_return_count"]
    period = compute_honest_period_metrics(
        claim_rows, models_map, merchant, start_dt=cutoff_7d, end_dt=cur_utc
    )
    verified_count_7d = period["verified_claims_count"]
    intercepted_count_7d = period["intercepted_return_count"]
    self_fixed_count_7d = period["self_fixed_count"]
    still_returned_7d = period["still_returned_count"]
    spare_cost_7d = period["total_spare_cost"]
    hard_net_saved_7d = period["hard_net_saved"]
    cs_counts_7d = period["cs_counts"]
    cs_net_7d = period["cs_net"]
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
            "net_saved_amount": cs_net_7d[uname],
        }
        for uname, cnt in cs_counts_7d.most_common(3)
    ]

    def money(value: float | None) -> str:
        return f"{sym}{value:.2f}" if value is not None else "待核"

    lines = [
        f"> **近 7 天售后记录** · {week_key}",
        f"> 已核销 {verified_count_7d} 单 · 结果待核 {period['unconfirmed_count']} 单（含历史待复核 {period['legacy_review_count']} 单）",
        f"> 确认拦截退货 {intercepted_count_7d} 单 · 自行解决未补件 {self_fixed_count_7d} 单 · 仍退货 {still_returned_7d} 单",
        f"> **退货净额 {money(hard_net_saved_7d)}** · 已核实退损 {money(period['verified_claims_saved'])} · 配件成本 {money(spare_cost_7d)}",
        f"> 自报解决 {fault_solved_7d} 人次 · 扫码独立设备 {uv_scans_7d} 台 · 耗材复购点击 {reorder_clicks_7d} 次",
    ]
    if cs_leaderboard:
        rank_text = " / ".join(
            f"{row['username']}（{row['verified_count']} 单 · 净额 {money(row['net_saved_amount'])}）"
            for row in cs_leaderboard
        )
        lines.append(f"> 本周客服拦截退货 · {rank_text}")
    if renewal_notice_included:
        lines.append(f"> 累计有据拦截 {total_effective_interceptions} 单，请负责人复核试跑与续费条件。")

    title = f"【{merchant.name}】AKKK 老板省钱周报 ({week_key})"
    return {
        "week_key": week_key,
        "title": title,
        "markdown_body": "\n".join(lines),
        "hard_net_saved_7d": hard_net_saved_7d,
        "verified_count_7d": verified_count_7d,
        "intercepted_count_7d": intercepted_count_7d,
        "self_fixed_count_7d": self_fixed_count_7d,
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
