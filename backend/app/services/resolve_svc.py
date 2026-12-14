from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone
import re
import uuid
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    hash_device_id,
    issue_session_token,
    sign_device_id,
    verify_device_id,
)
from app.core.soft_limiter import soft_limiter
from app.models.db_models import Product, ProductGuide, QrChannel, TelemetryEvent, Tenant
from app.schemas.guide import ChannelComplianceProfile, LangCode, ResolveMode, ResolveProductResponse

BOT_UA_PATTERN = re.compile(
    r"MicroMessengerBrowserBot|WhatsApp|Slackbot|TelegramBot|facebookexternalhit|bot|spider|crawler",
    re.I,
)


def resolve_effective_lang(
    region_profile: str,
    requested_lang: str | None,
    accept_language: str | None,
    supported_langs: list[str],
) -> LangCode:
    candidates: list[str] = []
    if requested_lang:
        candidates.append(requested_lang.lower()[:2])
    elif accept_language:
        for part in accept_language.split(","):
            code = part.split(";")[0].strip().lower()[:2]
            if code:
                candidates.append(code)

    for cand in candidates:
        if cand in supported_langs and cand in ("zh", "en", "de"):
            return cand  # type: ignore[return-value]

    if region_profile == "global":
        return "en"
    return "zh"


def strip_amazon_outbound_links(spares: list[dict], batches: list[dict]) -> tuple[list[dict], list[dict]]:
    sp_copy = copy.deepcopy(spares)
    b_copy = copy.deepcopy(batches)
    for spare in sp_copy:
        spare["reorder_url"] = None
    for batch in b_copy:
        for step in batch.get("content", {}).get("steps", []):
            step["consumable_reorder"] = None
    return sp_copy, b_copy


def apply_expired_basic_text_mode(batches: list[dict]) -> list[dict]:
    """Strip media & AI photo checks on expired tenants so buyers still get basic instructions cleanly."""
    out = copy.deepcopy(batches)
    for batch in out:
        for step in batch.get("content", {}).get("steps", []):
            step["video_url"] = None
            step["voice_url"] = {}
            step["quick_faqs"] = []
            if step.get("photo_check"):
                step["photo_check"]["enabled"] = False
    return out


async def resolve_product(
    db: AsyncSession,
    *,
    short_code: str,
    requested_lang: str | None = None,
    accept_language: str | None = None,
    compliance_override: ChannelComplianceProfile | None = None,
    existing_did_cookie: str | None = None,
    existing_did_header: str | None = None,
    preview: int = 0,
    client_ip: str = "127.0.0.1",
) -> tuple[ResolveProductResponse, str]:
    soft_limiter.allow_resolve_ip(client_ip)

    ch_res = await db.execute(select(QrChannel).where(QrChannel.short_code == short_code))
    channel = ch_res.scalar_one_or_none()
    if not channel:
        raise HTTPException(status_code=404, detail=f"Channel '{short_code}' not found")

    p_res = await db.execute(select(Product).where(Product.id == channel.product_id))
    product = p_res.scalar_one()

    t_res = await db.execute(select(Tenant).where(Tenant.id == channel.tenant_id))
    tenant = t_res.scalar_one()

    guides_query = select(ProductGuide).where(
        ProductGuide.product_id == product.id,
        ProductGuide.is_active.is_(True),
    )
    if preview != 1:
        guides_query = guides_query.where(ProductGuide.content_confirmed_at.is_not(None))

    g_res = await db.execute(guides_query.order_by(ProductGuide.published_at.desc()))
    guides = g_res.scalars().all()
    if not guides:
        raise HTTPException(
            status_code=403,
            detail="Guide content is awaiting merchant authorization lock (preview=1 required)",
        )

    # Refresh cross-month quota lazily
    now_ym = soft_limiter.current_ym()
    if tenant.quota_ym != now_ym:
        tenant.quota_ym = now_ym
        tenant.used_ai_count = 0

    now_dt = datetime.now(timezone.utc)
    mode: ResolveMode = "FULL_AI"
    if tenant.expires_at and tenant.expires_at.replace(tzinfo=timezone.utc) < now_dt:
        mode = "EXPIRED_BASIC_TEXT"
    elif tenant.first_scanned_at:
        exp = tenant.first_scanned_at.replace(tzinfo=timezone.utc) + timedelta(days=tenant.pilot_valid_days)
        if exp < now_dt and tenant.plan_tier.startswith("PILOT"):
            mode = "EXPIRED_BASIC_TEXT"
    if mode == "FULL_AI" and tenant.used_ai_count >= tenant.monthly_ai_quota:
        mode = "LITE_VIDEO_STATIC"

    verified_did = verify_device_id(existing_did_cookie) or verify_device_id(existing_did_header)
    signed_did = existing_did_cookie if (verified_did and existing_did_cookie) else sign_device_id(verified_did)
    raw_did = verified_did or signed_did.split(".")[0]
    did_hash = hash_device_id(raw_did)

    if preview != 1:
        channel.real_scan_count += 1
        seen_res = await db.execute(
            select(TelemetryEvent.id)
            .where(
                TelemetryEvent.tenant_id == tenant.id,
                TelemetryEvent.product_id == product.id,
                TelemetryEvent.device_fp_hash == did_hash,
            )
            .limit(1)
        )
        if seen_res.scalar_one_or_none() is None:
            channel.unique_device_count += 1
        await db.commit()

    batches: list[dict[str, Any]] = [
        {
            "guide_id": g.id,
            "batch_code": g.batch_code,
            "batch_label_i18n": g.batch_label_i18n,
            "batch_thumb_url": g.batch_thumb_url or "/cdn/part_host.webp",
            "content": g.content_json,
        }
        for g in guides
    ]

    compliance: ChannelComplianceProfile = compliance_override or channel.channel_compliance_profile  # type: ignore[assignment]
    spares = product.spares_json or []
    if compliance == "AMAZON_PURE_SUPPORT":
        spares, batches = strip_amazon_outbound_links(spares, batches)
    if mode == "EXPIRED_BASIC_TEXT":
        batches = apply_expired_basic_text_mode(batches)

    first_content = batches[0]["content"]
    effective_lang = resolve_effective_lang(
        tenant.region_profile,
        requested_lang,
        accept_language,
        first_content.get("supported_langs", ["zh", "en"]),
    )

    session_id = uuid.uuid4().hex
    active_guide_id = batches[0]["guide_id"]
    token = issue_session_token(
        session_id=session_id,
        short_code=short_code,
        tenant_id=tenant.id,
        product_id=product.id,
        guide_id=active_guide_id,
        did_hash=did_hash,
        compliance_profile=compliance,
    )

    confirmed_iso = (
        guides[0].content_confirmed_at.isoformat() if guides[0].content_confirmed_at else None
    )
    live_ai = bool(settings.dashscope_api_key.strip() or settings.gemini_api_key.strip())
    resp = ResolveProductResponse(
        mode=mode,
        short_code=channel.short_code,
        region_profile=tenant.region_profile,  # type: ignore[arg-type]
        brand_name=product.brand_name_i18n or {"zh": tenant.name, "en": tenant.name},
        product_id=product.id,
        model_code=product.model_code,
        product_name=product.name_i18n,
        channel_compliance_profile=compliance,
        effective_lang=effective_lang,
        ai_live_enabled=live_ai,
        session_token=token,
        active_guide_id=active_guide_id,
        batches=batches,  # type: ignore[arg-type]
        spares=spares,  # type: ignore[arg-type]
        emergency_contact=product.emergency_contact or {},
        content_confirmed_at=confirmed_iso,
    )
    return resp, signed_did


def _subnet_prefix(ip: str) -> str:
    parts = ip.split(".")
    return ".".join(parts[:3]) if len(parts) == 4 else ip[:24]


async def record_telemetry_batch(
    db: AsyncSession,
    *,
    claims: dict[str, Any],
    events: list[dict[str, Any]],
    client_ip: str = "127.0.0.1",
) -> int:
    did_hash = claims["did"]
    tid = claims["tid"]
    pid = claims["pid"]
    gid = claims["gid"]
    sid = claims["sid"]
    short_code = claims["sc"]

    has_scene_select = False
    for ev in events:
        if ev["event_type"] == "SCENE_SELECT":
            has_scene_select = True
        db.add(
            TelemetryEvent(
                tenant_id=tid,
                product_id=pid,
                guide_id=gid,
                session_id=sid,
                device_fp_hash=did_hash,
                scene=ev["scene"],
                step_id=ev.get("step_id"),
                event_type=ev["event_type"],
            )
        )

    # Pilot activation rule: 5 independent devices + >= 3 distinct /24 subnets reaching SCENE_SELECT
    if has_scene_select:
        t_res = await db.execute(select(Tenant).where(Tenant.id == tid))
        tenant = t_res.scalar_one_or_none()
        ch_res = await db.execute(select(QrChannel).where(QrChannel.short_code == short_code))
        channel = ch_res.scalar_one_or_none()
        if tenant and channel and tenant.first_scanned_at is None:
            devices = list(channel.pilot_seed_devices or [])
            subnets = list(channel.pilot_seed_subnets or [])
            subnet = _subnet_prefix(client_ip)
            if did_hash not in devices and len(devices) < 10:
                devices.append(did_hash)
            if subnet not in subnets and len(subnets) < 10:
                subnets.append(subnet)
            channel.pilot_seed_devices = devices
            channel.pilot_seed_subnets = subnets
            if len(devices) >= 5 and len(subnets) >= 3:
                now_dt = datetime.now(timezone.utc)
                tenant.first_scanned_at = now_dt
                channel.first_scanned_at = now_dt

    await db.commit()
    return len(events)
