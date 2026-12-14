from __future__ import annotations

from datetime import datetime, timezone
import json
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import GUIDES_DIR
from app.core.security import hash_password
from app.core.soft_limiter import soft_limiter
from app.models.db_models import Product, ProductGuide, QrChannel, Tenant


async def seed_initial_tenants_and_guides(db: AsyncSession) -> None:
    """Idempotently load initial RO-600G (cn) & H1-5KW (global) bundles into SQL DB on first startup."""
    existing = await db.execute(select(Tenant.id).limit(1))
    if existing.scalar_one_or_none() is not None:
        return

    now_ym = soft_limiter.current_ym()
    now_dt = datetime.now(timezone.utc)

    # Tenant 1: Domestic RO Water Purifier (login: demo_cn / akkk2026)
    t_cn = Tenant(
        id="11111111-1111-1111-1111-111111111111",
        name="净泉家用净水科技（示范租户）",
        login_account="demo_cn",
        contact_wechat="purespring_cs",
        region_profile="cn",
        plan_tier="PILOT_2980",
        sku_limit=2,
        quota_ym=now_ym,
        monthly_ai_quota=500,
        pilot_valid_days=60,
        pilot_uv_limit=1000,
        first_scanned_at=now_dt,
        password_hash=hash_password("akkk2026"),
    )

    # Tenant 2: Cross-Border Diesel Heater (login: demo_global / akkk2026)
    t_gl = Tenant(
        id="22222222-2222-2222-2222-222222222222",
        name="NordHeat Outdoor Gear (Export Demo)",
        login_account="demo_global",
        contact_wechat="nordheat_ops",
        region_profile="global",
        plan_tier="GLOBAL_9800",
        sku_limit=3,
        quota_ym=now_ym,
        monthly_ai_quota=1500,
        pilot_valid_days=60,
        pilot_uv_limit=3000,
        first_scanned_at=now_dt,
        password_hash=hash_password("akkk2026"),
    )
    db.add_all([t_cn, t_gl])

    ro_bundle = json.loads((GUIDES_DIR / "ro600.json").read_text(encoding="utf-8"))
    h1_bundle = json.loads((GUIDES_DIR / "h1heat.json").read_text(encoding="utf-8"))

    p_ro = Product(
        id="prod_ro600",
        tenant_id=t_cn.id,
        model_code=ro_bundle["model_code"],
        name_i18n=ro_bundle["product_name"],
        brand_name_i18n=ro_bundle["brand_name"],
        template_type="water_v1",
        currency="CNY",
        unit_return_loss=300.0,
        loss_confirmed_by="张总（开户确认）",
        spares_json=ro_bundle["spares"],
        emergency_contact=ro_bundle["emergency_contact"],
    )
    p_h1 = Product(
        id="prod_h1heat",
        tenant_id=t_gl.id,
        model_code=h1_bundle["model_code"],
        name_i18n=h1_bundle["product_name"],
        brand_name_i18n=h1_bundle["brand_name"],
        template_type="mech_v1",
        currency="USD",
        unit_return_loss=110.0,
        loss_confirmed_by="Alex Chen (Ops Director)",
        spares_json=h1_bundle["spares"],
        emergency_contact=h1_bundle["emergency_contact"],
    )
    db.add_all([p_ro, p_h1])

    for b in ro_bundle["batches"]:
        db.add(
            ProductGuide(
                id=b["guide_id"],
                tenant_id=t_cn.id,
                product_id=p_ro.id,
                version_no=1,
                batch_code=b["batch_code"],
                batch_label_i18n=b["batch_label_i18n"],
                batch_thumb_url=b["batch_thumb_url"],
                content_json=b["content"],
                content_confirmed_by="净泉工程部",
                content_confirmed_at=now_dt,
                is_active=True,
            )
        )

    for b in h1_bundle["batches"]:
        db.add(
            ProductGuide(
                id=b["guide_id"],
                tenant_id=t_gl.id,
                product_id=p_h1.id,
                version_no=1,
                batch_code=b["batch_code"],
                batch_label_i18n=b["batch_label_i18n"],
                batch_thumb_url=b["batch_thumb_url"],
                content_json=b["content"],
                content_confirmed_by="NordHeat Engineering",
                content_confirmed_at=now_dt,
                is_active=True,
            )
        )

    ch_ro = QrChannel(
        id="chan_ro600",
        tenant_id=t_cn.id,
        product_id=p_ro.id,
        short_code="ro600",
        channel_compliance_profile=ro_bundle["channel_compliance_profile"],
        sticker_mount_type="SINGLE_FLAT_LABEL",
        printed_sticker_qty=500,
        sticker_config_json=ro_bundle["sticker_config"],
    )
    ch_h1 = QrChannel(
        id="chan_h1heat",
        tenant_id=t_gl.id,
        product_id=p_h1.id,
        short_code="h1heat",
        channel_compliance_profile=h1_bundle["channel_compliance_profile"],
        sticker_mount_type="SINGLE_FLAT_LABEL",
        printed_sticker_qty=500,
        sticker_config_json=h1_bundle["sticker_config"],
    )
    db.add_all([ch_ro, ch_h1])
    await db.commit()
