from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from typing import Any
import uuid

from fastapi import HTTPException
from PIL import Image, ImageOps
import pillow_heif
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.notify_webhook import push_voucher_webhook
from app.core.config import GENERATED_CDN_DIR, settings
from app.core.security import hash_magic_token, issue_merchant_token, verify_password
from app.core.soft_limiter import soft_limiter
from app.models.db_models import Product, ProductGuide, QrChannel, TelemetryEvent, Tenant, Voucher
from app.schemas.guide import (
    ChannelConfigUpdateRequest,
    DashboardResponse,
    GuideAuthorizeRequest,
    GuideContentSchema,
    GuideCreateUpdateRequest,
    MerchantLoginResponse,
    MerchantSettingsUpdateRequest,
    ProductCreateRequest,
    ProductUpdateRequest,
    VoucherConfirmRequest,
    VoucherConfirmResponse,
    VoucherDetailDTO,
)
from app.services.sticker_svc import AMAZON_FORBIDDEN_WORDS

pillow_heif.register_heif_opener()

MAX_UPLOAD_BYTES = 10 * 1024 * 1024


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _build_cs_scripts(
    *,
    voucher_no: str,
    model_code: str,
    spare_sku: str | None,
    outcome: str,
    compliance: str,
) -> tuple[str, str]:
    part_label = spare_sku or "小配件"
    if outcome == "SELF_FIXED_NO_PART":
        zh = f"太好了！确认机器已恢复正常使用，核销单 {voucher_no}（{model_code}）已登记归档，无需寄件也不用退整机，后续有保养疑问随时联系我。"
        en = f"Glad your {model_code} is working properly! Case {voucher_no} is marked self-resolved—no return needed. Message us anytime if you need assistance."
    elif outcome == "STILL_RETURNED":
        zh = f"抱歉给您带来不便！口令 {voucher_no}（{model_code}）已登记为您开启退换货优先通道，请核对物流寄回面单，到仓后优先为您处理。"
        en = f"We apologize for the trouble with your {model_code}. Case {voucher_no} has been logged under standard return/exchange priority in your order support channel."
    else:
        zh = f"您好！核销口令 {voucher_no}（{model_code}）已核实通过，我们今日即为您免费加急补寄【{part_label}】，单号发出后第一时间同步您，无需退回整机，装好后有问题随时找我！"
        if compliance == "AMAZON_PURE_SUPPORT":
            en = f"Hello! Support code {voucher_no} ({model_code}) is verified. We are dispatching replacement part [{part_label}] free of charge today—no need to return the whole unit. Please reply in Amazon Order Messages once it arrives."
        else:
            en = f"Hello! Support code {voucher_no} ({model_code}) is verified. We are dispatching your replacement part [{part_label}] free of charge today—no need to return the entire unit!"
    return zh, en


def _voucher_to_dto(
    v: Voucher,
    product: Product,
    compliance: str = "STANDARD_DIRECT",
) -> VoucherDetailDTO:
    created = _ensure_utc(v.created_at) or datetime.now(timezone.utc)
    confirmed = _ensure_utc(v.confirmed_at)
    edit_deadline = created + timedelta(days=7)
    zh_name = product.name_i18n.get("zh") or product.name_i18n.get("en") or product.model_code
    script_zh, script_en = _build_cs_scripts(
        voucher_no=v.voucher_no,
        model_code=product.model_code,
        spare_sku=v.matched_spare_sku,
        outcome=v.outcome if v.outcome != "UNVERIFIED" else "INTERCEPTED_RETURN",
        compliance=compliance,
    )
    return VoucherDetailDTO(
        id=v.id,
        voucher_no=v.voucher_no,
        product_id=v.product_id,
        model_code=product.model_code,
        product_name=zh_name,
        matched_spare_sku=v.matched_spare_sku,
        proof_image_url=f"/uploads/{v.proof_image_key}",
        currency=v.currency,
        return_loss_avoided=float(v.return_loss_avoided),
        spare_part_cost=float(v.spare_part_cost),
        net_saved_amount=float(v.net_saved_amount),
        dup_claim_count=v.dup_claim_count,
        outcome=v.outcome,  # type: ignore[arg-type]
        merchant_order_memo=v.merchant_order_memo,
        confirmed_by=v.confirmed_by,
        confirmed_at=confirmed.strftime("%Y-%m-%dT%H:%M:%SZ") if confirmed else None,
        created_at=created.strftime("%Y-%m-%dT%H:%M:%SZ"),
        can_edit_until=edit_deadline.strftime("%Y-%m-%dT%H:%M:%SZ"),
        suggested_reply_zh=script_zh,
        suggested_reply_en=script_en,
    )


async def authenticate_merchant(db: AsyncSession, *, account: str, password: str) -> MerchantLoginResponse:
    res = await db.execute(select(Tenant).where(Tenant.login_account == account.strip()))
    tenant = res.scalar_one_or_none()
    if not tenant or not verify_password(password, tenant.password_hash):
        raise HTTPException(status_code=401, detail="Invalid merchant account or password")

    token = issue_merchant_token(tenant_id=tenant.id, account=tenant.login_account, name=tenant.name)
    return MerchantLoginResponse(
        access_token=token,
        tenant_id=tenant.id,
        tenant_name=tenant.name,
        region_profile=tenant.region_profile,
        plan_tier=tenant.plan_tier,
    )


async def _get_compliance_map(db: AsyncSession, tenant_id: str) -> dict[str, str]:
    res = await db.execute(select(QrChannel).where(QrChannel.tenant_id == tenant_id))
    return {ch.product_id: ch.channel_compliance_profile for ch in res.scalars().all()}


async def lookup_vouchers(
    db: AsyncSession,
    *,
    tenant_id: str,
    q: str = "",
    outcome: str | None = None,
    limit: int = 50,
) -> list[VoucherDetailDTO]:
    stmt = select(Voucher).where(Voucher.tenant_id == tenant_id).order_by(Voucher.created_at.desc()).limit(200)
    res = await db.execute(stmt)
    vouchers = list(res.scalars().all())

    p_res = await db.execute(select(Product).where(Product.tenant_id == tenant_id))
    products = {p.id: p for p in p_res.scalars().all()}
    comp_map = await _get_compliance_map(db, tenant_id)

    needle = q.strip().upper()
    out: list[VoucherDetailDTO] = []
    for v in vouchers:
        if outcome and outcome != "ALL" and v.outcome != outcome:
            continue
        if needle:
            memo = (v.merchant_order_memo or "").upper()
            sku = (v.matched_spare_sku or "").upper()
            if needle not in v.voucher_no.upper() and needle not in memo and needle not in sku:
                continue
        prod = products.get(v.product_id)
        if not prod:
            continue
        out.append(_voucher_to_dto(v, prod, comp_map.get(prod.id, "STANDARD_DIRECT")))
        if len(out) >= limit:
            break
    return out


async def _apply_voucher_confirmation(
    db: AsyncSession,
    *,
    v: Voucher,
    req: VoucherConfirmRequest,
) -> VoucherConfirmResponse:
    now = datetime.now(timezone.utc)
    created = _ensure_utc(v.created_at) or now
    if now > created + timedelta(days=7):
        raise HTTPException(status_code=403, detail="Voucher audit confirmation window (7 days) has locked")

    p_res = await db.execute(select(Product).where(Product.id == v.product_id))
    prod = p_res.scalar_one()
    ch_res = await db.execute(select(QrChannel).where(QrChannel.product_id == prod.id))
    ch = ch_res.scalars().first()
    compliance = ch.channel_compliance_profile if ch else "STANDARD_DIRECT"

    loss = float(v.return_loss_avoided)
    part_cost = float(v.spare_part_cost)
    if req.outcome == "INTERCEPTED_RETURN":
        net = max(loss - part_cost, 0.0)
    elif req.outcome == "SELF_FIXED_NO_PART":
        net = loss
    else:
        net = 0.0

    v.outcome = req.outcome
    v.confirmed_by = req.confirmed_by.strip()
    v.confirmed_at = now
    v.updated_at = now
    v.net_saved_amount = net
    if req.merchant_order_memo is not None:
        v.merchant_order_memo = req.merchant_order_memo.strip() or None

    await db.commit()
    await db.refresh(v)

    dto = _voucher_to_dto(v, prod, compliance)
    return VoucherConfirmResponse(
        voucher=dto,
        reply_script_zh=dto.suggested_reply_zh,
        reply_script_en=dto.suggested_reply_en,
    )


async def confirm_voucher(
    db: AsyncSession,
    *,
    tenant_id: str,
    voucher_id_or_no: str,
    req: VoucherConfirmRequest,
) -> VoucherConfirmResponse:
    code = voucher_id_or_no.strip().upper()
    res = await db.execute(
        select(Voucher).where(
            Voucher.tenant_id == tenant_id,
            (Voucher.id == voucher_id_or_no) | (Voucher.voucher_no == code),
        )
    )
    v = res.scalar_one_or_none()
    if not v:
        raise HTTPException(status_code=404, detail="Voucher not found")
    return await _apply_voucher_confirmation(db, v=v, req=req)


async def get_voucher_by_magic_token(db: AsyncSession, *, raw_token: str) -> VoucherDetailDTO:
    tok_hash = hash_magic_token(raw_token.strip())
    res = await db.execute(select(Voucher).where(Voucher.magic_token_hash == tok_hash))
    v = res.scalar_one_or_none()
    if not v:
        raise HTTPException(status_code=404, detail="Invalid or unknown magic confirmation link")

    expires = _ensure_utc(v.magic_expires_at)
    if expires and datetime.now(timezone.utc) > expires:
        raise HTTPException(status_code=410, detail="Magic confirmation link expired; please use PC workbench")

    p_res = await db.execute(select(Product).where(Product.id == v.product_id))
    prod = p_res.scalar_one()
    ch_res = await db.execute(select(QrChannel).where(QrChannel.product_id == prod.id))
    ch = ch_res.scalars().first()
    compliance = ch.channel_compliance_profile if ch else "STANDARD_DIRECT"
    return _voucher_to_dto(v, prod, compliance)


async def confirm_voucher_by_magic_token(
    db: AsyncSession,
    *,
    raw_token: str,
    req: VoucherConfirmRequest,
) -> VoucherConfirmResponse:
    tok_hash = hash_magic_token(raw_token.strip())
    res = await db.execute(select(Voucher).where(Voucher.magic_token_hash == tok_hash))
    v = res.scalar_one_or_none()
    if not v:
        raise HTTPException(status_code=404, detail="Invalid or unknown magic confirmation link")

    expires = _ensure_utc(v.magic_expires_at)
    if expires and datetime.now(timezone.utc) > expires:
        raise HTTPException(status_code=410, detail="Magic confirmation link expired; please use PC workbench")

    return await _apply_voucher_confirmation(db, v=v, req=req)


async def get_merchant_dashboard(db: AsyncSession, *, tenant_id: str) -> DashboardResponse:
    t_res = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
    tenant = t_res.scalar_one()
    now_ym = soft_limiter.current_ym()
    if tenant.quota_ym != now_ym:
        tenant.quota_ym = now_ym
        tenant.used_ai_count = 0

    p_res = await db.execute(select(Product).where(Product.tenant_id == tenant_id))
    products = list(p_res.scalars().all())
    primary_prod = products[0] if products else None
    currency = primary_prod.currency if primary_prod else "CNY"
    benchmark_loss = float(primary_prod.unit_return_loss) if primary_prod else 300.0
    loss_confirmed_by = primary_prod.loss_confirmed_by if primary_prod else None

    v_res = await db.execute(select(Voucher).where(Voucher.tenant_id == tenant_id))
    vouchers = list(v_res.scalars().all())

    confirmed_intercept = 0
    confirmed_taught = 0
    confirmed_saved = 0.0
    pending = 0
    cs_stats: dict[str, dict[str, Any]] = {}

    for v in vouchers:
        if v.outcome == "UNVERIFIED":
            pending += 1
        elif v.outcome == "INTERCEPTED_RETURN":
            confirmed_intercept += 1
            confirmed_saved += float(v.net_saved_amount)
        elif v.outcome == "SELF_FIXED_NO_PART":
            confirmed_taught += 1
            confirmed_saved += float(v.net_saved_amount)

        if v.confirmed_by and v.outcome in ("INTERCEPTED_RETURN", "SELF_FIXED_NO_PART"):
            entry = cs_stats.setdefault(
                v.confirmed_by,
                {"staff": v.confirmed_by, "confirmed_count": 0, "net_saved": 0.0},
            )
            entry["confirmed_count"] += 1
            entry["net_saved"] = round(entry["net_saved"] + float(v.net_saved_amount), 2)

    leaderboard = sorted(cs_stats.values(), key=lambda x: (x["net_saved"], x["confirmed_count"]), reverse=True)[:10]

    # Funnel & bottlenecks from TelemetryEvent
    ev_res = await db.execute(select(TelemetryEvent).where(TelemetryEvent.tenant_id == tenant_id))
    events = list(ev_res.scalars().all())

    scan_devices: set[str] = set()
    guide_sessions: set[str] = set()
    taught_sessions: set[str] = set()
    chip_hits = 0
    reorder_clicks = 0

    step_friction: dict[tuple[str, str], dict[str, int]] = defaultdict(
        lambda: {"views": 0, "frictions": 0, "inspects": 0}
    )

    for ev in events:
        et = (ev.event_type or "").upper()
        if et in ("PAGE_VIEW", "LANDING", "SCAN", "SCAN_OPEN", "QR_SCAN_VALID"):
            scan_devices.add(ev.device_fp_hash)
        if et in ("ENTER_GUIDE", "SCENE_SELECT", "GUIDE_STEP_VIEW", "STEP_VIEW", "STEP_ENTER", "FAULT_PICK"):
            guide_sessions.add(ev.session_id)
        if et in ("SELF_TAUGHT_DONE", "STEP_COMPLETE", "FIXED_SELF", "SELF_RESOLVED"):
            taught_sessions.add(ev.session_id)
        if et in ("CHIP_HIT", "ZERO_TOKEN_CHIP", "FAQ_CLICK", "QUICK_FAQ_CLICK", "FAQ_CHIP_CLICK"):
            chip_hits += 1
        if et in ("CONSUMABLE_CLICK", "REORDER_CLICK"):
            reorder_clicks += 1

        if ev.step_id:
            bucket = step_friction[(ev.guide_id, ev.step_id)]
            if et in ("STEP_VIEW", "GUIDE_STEP_VIEW", "STEP_ENTER"):
                bucket["views"] += 1
            elif et in (
                "INSPECT_FAIL",
                "PHOTO_INSPECT_FAIL",
                "PHOTO_CHECK_RETRY",
                "VOUCHER_ISSUE",
                "STEP_DROP",
                "STUCK_CLICK",
                "ASK_AI",
                "ASK_AI_SUBMIT",
            ):
                bucket["frictions"] += 1
                if et in ("INSPECT_FAIL", "PHOTO_INSPECT_FAIL", "PHOTO_CHECK_RETRY"):
                    bucket["inspects"] += 1

    # Resolve step titles cleanly from active guides
    g_res = await db.execute(select(ProductGuide).where(ProductGuide.tenant_id == tenant_id))
    step_titles: dict[tuple[str, str], str] = {}
    for g in g_res.scalars().all():
        for st in g.content_json.get("steps", []):
            title = st.get("title", {}).get("zh") or st.get("title", {}).get("en") or st.get("step_id", "")
            step_titles[(g.id, st.get("step_id", ""))] = f"{g.batch_code} · {title}"

    bottlenecks = []
    for (gid, sid), counts in step_friction.items():
        if counts["frictions"] == 0 and counts["views"] == 0:
            continue
        bottlenecks.append(
            {
                "guide_id": gid,
                "step_id": sid,
                "step_label": step_titles.get((gid, sid), sid),
                "views": counts["views"],
                "friction_hits": counts["frictions"],
                "inspect_fails": counts["inspects"],
            }
        )
    bottlenecks.sort(key=lambda x: (x["friction_hits"], x["views"]), reverse=True)

    await db.commit()
    return DashboardResponse(
        tenant_name=tenant.name,
        plan_tier=tenant.plan_tier,
        currency=currency,
        unit_return_loss_benchmark=benchmark_loss,
        loss_confirmed_by=loss_confirmed_by,
        used_ai_count=tenant.used_ai_count,
        monthly_ai_quota=tenant.monthly_ai_quota,
        ai_cost_fen_total=tenant.ai_cost_fen_total,
        confirmed_intercept_orders=confirmed_intercept,
        confirmed_net_saved=round(confirmed_saved, 2),
        confirmed_taught_orders=confirmed_taught,
        pending_orders=pending,
        uv_scanned=max(len(scan_devices), len(guide_sessions)),
        uv_entered_guide=len(guide_sessions),
        uv_self_taught_done=len(taught_sessions),
        zero_token_chip_hits=chip_hits,
        consumable_reorder_clicks=reorder_clicks,
        milestone_ready_for_renewal=(confirmed_intercept + confirmed_taught) >= 5,
        live_ai_configured=bool(settings.dashscope_api_key.strip() or settings.gemini_api_key.strip()),
        cs_leaderboard=leaderboard,
        top_bottlenecks=bottlenecks[:5],
    )


async def list_merchant_workspace(db: AsyncSession, *, tenant_id: str) -> dict[str, Any]:
    t_res = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
    tenant = t_res.scalar_one()
    p_res = await db.execute(select(Product).where(Product.tenant_id == tenant_id).order_by(Product.created_at.asc()))
    products = list(p_res.scalars().all())
    ch_res = await db.execute(select(QrChannel).where(QrChannel.tenant_id == tenant_id))
    channels = list(ch_res.scalars().all())
    g_res = await db.execute(select(ProductGuide).where(ProductGuide.tenant_id == tenant_id).order_by(ProductGuide.version_no.desc()))
    guides = list(g_res.scalars().all())

    ch_by_prod = defaultdict(list)
    for ch in channels:
        ch_by_prod[ch.product_id].append(
            {
                "id": ch.id,
                "short_code": ch.short_code,
                "channel_compliance_profile": ch.channel_compliance_profile,
                "sticker_mount_type": ch.sticker_mount_type,
                "printed_sticker_qty": ch.printed_sticker_qty,
                "sticker_config_json": ch.sticker_config_json,
                "unique_device_count": ch.unique_device_count,
                "real_scan_count": ch.real_scan_count,
                "entry_url": f"{settings.entry_short_base_url.rstrip('/')}/{ch.short_code}",
                "render_url": f"{settings.public_base_url.rstrip('/')}/s/{ch.short_code}",
            }
        )

    g_by_prod = defaultdict(list)
    for g in guides:
        confirmed_at = _ensure_utc(g.content_confirmed_at)
        g_by_prod[g.product_id].append(
            {
                "id": g.id,
                "batch_code": g.batch_code,
                "version_no": g.version_no,
                "batch_label_i18n": g.batch_label_i18n,
                "batch_thumb_url": g.batch_thumb_url,
                "is_active": g.is_active,
                "content_confirmed_by": g.content_confirmed_by,
                "content_confirmed_at": confirmed_at.strftime("%Y-%m-%dT%H:%M:%SZ") if confirmed_at else None,
                "content": g.content_json,
            }
        )

    return {
        "tenant": {
            "id": tenant.id,
            "name": tenant.name,
            "login_account": tenant.login_account,
            "contact_wechat": tenant.contact_wechat,
            "region_profile": tenant.region_profile,
            "plan_tier": tenant.plan_tier,
            "sku_limit": tenant.sku_limit,
            "notify_webhook_url": tenant.notify_webhook_url,
        },
        "products": [
            {
                "id": p.id,
                "model_code": p.model_code,
                "name_i18n": p.name_i18n,
                "brand_name_i18n": p.brand_name_i18n,
                "template_type": p.template_type,
                "currency": p.currency,
                "unit_return_loss": float(p.unit_return_loss),
                "loss_confirmed_by": p.loss_confirmed_by,
                "spares_json": p.spares_json,
                "emergency_contact": p.emergency_contact,
                "channels": ch_by_prod.get(p.id, []),
                "guides": g_by_prod.get(p.id, []),
            }
            for p in products
        ],
    }


async def create_product_and_channel(
    db: AsyncSession,
    *,
    tenant_id: str,
    req: ProductCreateRequest,
) -> dict[str, Any]:
    t_res = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
    tenant = t_res.scalar_one()
    existing_prods = await db.execute(select(Product.id).where(Product.tenant_id == tenant_id))
    if len(existing_prods.all()) >= tenant.sku_limit:
        raise HTTPException(
            status_code=403,
            detail=f"Current plan tier ({tenant.plan_tier}) allows up to {tenant.sku_limit} SKUs",
        )

    sc = req.short_code.strip().lower()
    dup_ch = await db.execute(select(QrChannel.id).where(QrChannel.short_code == sc))
    if dup_ch.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Short code '{sc}' already exists")

    prod_id = f"prod_{sc}_{uuid.uuid4().hex[:6]}"
    prod = Product(
        id=prod_id,
        tenant_id=tenant_id,
        model_code=req.model_code.strip(),
        name_i18n=req.name_i18n,
        brand_name_i18n=req.brand_name_i18n,
        template_type=req.template_type,
        currency=req.currency,
        unit_return_loss=req.unit_return_loss,
        loss_confirmed_by=req.loss_confirmed_by,
        spares_json=[
            {
                "sku": f"SP-{sc.upper()}-01",
                "name_i18n": {"zh": "原厂快接卡扣/密封备件包", "en": "OEM Clip & Seal Spare Kit"},
                "part_cost": 8.0,
                "reorder_url": None,
            }
        ],
        emergency_contact={"label": "Official Support", "phone": tenant.contact_wechat or "400-800-0000"},
    )
    db.add(prod)

    sticker_cfg = {
        "anti_mix_tag": f"{req.model_code.strip()} · 贴于永久平面",
        "title": {
            "zh": "扫码 1 分钟排查 / 缺件直接补发",
            "en": "Scan 1-Min Fix / Free Missing Parts",
        },
    }
    starter_content = {
        "schema_version": "1.2",
        "supported_langs": ["zh", "en"],
        "spec_options": [{"key": "std", "label": {"zh": "标准出厂款", "en": "Standard Edition"}}],
        "unboxing_items": [
            {
                "id": f"{sc}_u1",
                "name": {"zh": f"{req.model_code.strip()} 主机 ×1", "en": f"{req.model_code.strip()} Unit ×1"},
                "thumb_url": "/cdn/part_host.webp",
                "spare_sku": None,
            },
            {
                "id": f"{sc}_u2",
                "name": {"zh": "原厂快接卡扣/密封备件包", "en": "OEM Clip & Seal Spare Kit"},
                "thumb_url": "/cdn/part_clip.webp",
                "spare_sku": f"SP-{sc.upper()}-01",
            },
        ],
        "steps": [
            {
                "step_id": f"{sc}_s1",
                "scene": "unboxing_install",
                "apply_specs": ["std"],
                "title": {"zh": "第1步：检查接口密封与锁紧", "en": "Step 1: Verify Connector & Seal"},
                "instruction": {
                    "zh": "请核对主接口插接是否越过定位肩部并锁紧固定卡扣。",
                    "en": "Push the main connector past the locating shoulder and lock the clip.",
                },
                "pitfall_tip": {
                    "zh": "最常见假故障：80% 渗漏或报错源于接口差 3mm 未推到底。",
                    "en": "Most returns happen because the connector stopped 3mm short.",
                },
                "poster_url": "/cdn/ro_s2_diagram.webp",
                "hotspots": [{"x_pct": 52.0, "y_pct": 48.0, "label": {"zh": "接口锁紧位", "en": "Lock Position"}}],
                "quick_faqs": [
                    {
                        "q": {"zh": "通电后无反应怎么办？", "en": "No response after power on?"},
                        "a": {"zh": "先拔插主电源端子并长按复位键 3 秒。", "en": "Reseat power plug and hold RESET 3 seconds."},
                    }
                ],
                "photo_check": {
                    "enabled": True,
                    "svg_mask_type": "tube_connector_horizontal",
                    "pass_ref_img_url": "/cdn/ro_s2_pass.webp",
                    "fail_ref_img_url": "/cdn/ro_s2_fail.webp",
                    "difference_highlight": {
                        "zh": "关键：正确=无金属颈部外露；错误=留出缝隙未锁紧！",
                        "en": "Key: PASS = zero neck gap; FAIL = gap exposed!",
                    },
                    "min_confidence": 0.80,
                    "physical_verify_tip": {
                        "zh": "外观通过请开机运行 10 秒确认无渗漏。",
                        "en": "Run unit 10s to verify airtight seal.",
                    },
                    "check_prompt": f"Check {req.model_code.strip()} main connector seating and retaining clip engagement.",
                },
                "linked_fault_id": f"{sc}_f1",
            }
        ],
        "fault_cards": [
            {
                "fault_id": f"{sc}_f1",
                "error_code": "ERR-01",
                "led_anim_type": "red_solid",
                "symptom_title": {"zh": "疑似漏水 / 报错 / 无法正常启动", "en": "Suspected Leak / Error / Won't Start"},
                "symptom_desc": {"zh": "先检查主接口与复位状态，无需退整机", "en": "Verify connector & reset before returning"},
                "prechecks": [
                    {
                        "q": {"zh": "是否已拔掉运输保护塞并检查电源开关已打开？", "en": "Shipping plugs removed and power switch ON?"},
                        "expected_answer": "yes",
                    }
                ],
                "fix_steps_ref": [f"{sc}_s1"],
                "fallback_spare_sku": f"SP-{sc.upper()}-01",
            }
        ],
    }
    GuideContentSchema.model_validate(starter_content)

    guide = ProductGuide(
        id=f"guide_{sc}_{uuid.uuid4().hex[:6]}",
        tenant_id=tenant_id,
        product_id=prod.id,
        version_no=1,
        batch_code="STD",
        batch_label_i18n={"zh": "标准首批", "en": "Standard Batch"},
        batch_thumb_url="/cdn/ro_batch_clip.webp",
        content_json=starter_content,
        is_active=True,
    )
    channel = QrChannel(
        id=f"ch_{sc}",
        tenant_id=tenant_id,
        product_id=prod.id,
        short_code=sc,
        channel_compliance_profile=req.channel_compliance_profile,
        sticker_config_json=sticker_cfg,
    )
    db.add_all([guide, channel])
    await db.commit()
    return {"product_id": prod.id, "guide_id": guide.id, "short_code": sc}


async def update_product_commercials(
    db: AsyncSession,
    *,
    tenant_id: str,
    product_id: str,
    req: ProductUpdateRequest,
) -> dict[str, Any]:
    p_res = await db.execute(select(Product).where(Product.id == product_id, Product.tenant_id == tenant_id))
    prod = p_res.scalar_one_or_none()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found for tenant")

    prod.unit_return_loss = req.unit_return_loss
    prod.loss_confirmed_by = req.loss_confirmed_by.strip() if req.loss_confirmed_by else None
    prod.spares_json = [sp.model_dump(mode="json") for sp in req.spares]
    if req.emergency_contact:
        prod.emergency_contact = req.emergency_contact
    await db.commit()
    return {
        "product_id": prod.id,
        "unit_return_loss": float(prod.unit_return_loss),
        "loss_confirmed_by": prod.loss_confirmed_by,
        "spares_json": prod.spares_json,
    }


async def save_or_update_guide(
    db: AsyncSession,
    *,
    tenant_id: str,
    req: GuideCreateUpdateRequest,
    guide_id: str | None = None,
) -> dict[str, Any]:
    p_res = await db.execute(select(Product).where(Product.id == req.product_id, Product.tenant_id == tenant_id))
    prod = p_res.scalar_one_or_none()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found for tenant")

    validated = req.content.model_dump(mode="json")

    if guide_id:
        g_res = await db.execute(
            select(ProductGuide).where(ProductGuide.id == guide_id, ProductGuide.tenant_id == tenant_id)
        )
        guide = g_res.scalar_one_or_none()
        if not guide:
            raise HTTPException(status_code=404, detail="Guide not found")
        guide.batch_code = req.batch_code.strip()
        guide.batch_label_i18n = req.batch_label_i18n
        guide.batch_thumb_url = req.batch_thumb_url
        guide.content_json = validated
        guide.version_no += 1
        guide.published_at = datetime.now(timezone.utc)
        guide.content_confirmed_at = None
        guide.content_confirmed_by = None
    else:
        guide = ProductGuide(
            id=f"guide_{uuid.uuid4().hex[:8]}",
            tenant_id=tenant_id,
            product_id=prod.id,
            version_no=1,
            batch_code=req.batch_code.strip(),
            batch_label_i18n=req.batch_label_i18n,
            batch_thumb_url=req.batch_thumb_url,
            content_json=validated,
            is_active=True,
        )
        db.add(guide)

    await db.commit()
    return {
        "guide_id": guide.id,
        "version_no": guide.version_no,
        "requires_authorization": True,
    }


async def authorize_guide(
    db: AsyncSession,
    *,
    tenant_id: str,
    guide_id: str,
    req: GuideAuthorizeRequest,
) -> dict[str, Any]:
    g_res = await db.execute(
        select(ProductGuide).where(ProductGuide.id == guide_id, ProductGuide.tenant_id == tenant_id)
    )
    guide = g_res.scalar_one_or_none()
    if not guide:
        raise HTTPException(status_code=404, detail="Guide not found")

    now = datetime.now(timezone.utc)
    guide.content_confirmed_by = req.confirmed_by.strip()
    guide.content_confirmed_at = now
    guide.is_active = True
    await db.commit()
    return {
        "guide_id": guide.id,
        "content_confirmed_by": guide.content_confirmed_by,
        "content_confirmed_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


async def update_channel_config(
    db: AsyncSession,
    *,
    tenant_id: str,
    channel_id: str,
    req: ChannelConfigUpdateRequest,
) -> dict[str, Any]:
    ch_res = await db.execute(
        select(QrChannel).where(QrChannel.id == channel_id, QrChannel.tenant_id == tenant_id)
    )
    channel = ch_res.scalar_one_or_none()
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")

    if req.channel_compliance_profile == "AMAZON_PURE_SUPPORT":
        title_map = req.sticker_config_json.get("title", {})
        for v in title_map.values():
            if isinstance(v, str) and AMAZON_FORBIDDEN_WORDS.search(v):
                raise HTTPException(
                    status_code=400,
                    detail="AMAZON_PURE_SUPPORT forbids review/coupon/gift-card wording on sticker",
                )

    channel.channel_compliance_profile = req.channel_compliance_profile
    if req.sticker_config_json:
        channel.sticker_config_json = req.sticker_config_json
    await db.commit()
    return {
        "channel_id": channel.id,
        "channel_compliance_profile": channel.channel_compliance_profile,
        "sticker_config_json": channel.sticker_config_json,
    }


def upload_merchant_media(*, tenant_id: str, raw_bytes: bytes) -> dict[str, str]:
    if not raw_bytes or len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="Image must be non-empty and under 10MB")
    try:
        img = Image.open(BytesIO(raw_bytes))
        img = ImageOps.exif_transpose(img).convert("RGB")
        if max(img.width, img.height) > 1280:
            img.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
        filename = f"{uuid.uuid4().hex[:14]}.webp"
        out_path: Path = GENERATED_CDN_DIR / "merchant" / tenant_id / filename
        out_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(out_path, format="WEBP", quality=85)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Unsupported or corrupted image file") from exc

    return {"url": f"/cdn/merchant/{tenant_id}/{filename}"}


async def update_merchant_settings(
    db: AsyncSession,
    *,
    tenant_id: str,
    req: MerchantSettingsUpdateRequest,
) -> dict[str, Any]:
    t_res = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
    tenant = t_res.scalar_one()
    if req.notify_webhook_url is not None:
        cleaned = req.notify_webhook_url.strip()
        if cleaned and not cleaned.startswith(("http://", "https://")):
            raise HTTPException(status_code=400, detail="Webhook URL must start with http:// or https://")
        tenant.notify_webhook_url = cleaned or None
    if req.contact_wechat is not None:
        tenant.contact_wechat = req.contact_wechat.strip() or None
    await db.commit()
    return {
        "notify_webhook_url": tenant.notify_webhook_url,
        "contact_wechat": tenant.contact_wechat,
    }


async def test_merchant_webhook(db: AsyncSession, *, tenant_id: str) -> dict[str, Any]:
    t_res = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
    tenant = t_res.scalar_one()
    if not tenant.notify_webhook_url:
        raise HTTPException(status_code=400, detail="请先保存企微/飞书 Webhook 地址后再测试推送")
    await push_voucher_webhook(
        tenant.notify_webhook_url,
        voucher_no="DEMO",
        model_code="TEST-PING",
        spare_name="Webhook 连通性测试消息",
        dup_claim_count=0,
        magic_url=f"{settings.public_base_url.rstrip('/')}/demo",
    )
    return {"delivered": True, "detail": f"Test ping sent to {tenant.notify_webhook_url}"}
