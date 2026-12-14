from __future__ import annotations

from datetime import datetime, timezone
import uuid
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    login_account: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    contact_wechat: Mapped[str | None] = mapped_column(String(64))
    notify_webhook_url: Mapped[str | None] = mapped_column(String(512))
    region_profile: Mapped[str] = mapped_column(String(16), nullable=False, default="cn")
    plan_tier: Mapped[str] = mapped_column(String(24), nullable=False, default="PILOT_2980")
    sku_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    quota_ym: Mapped[str] = mapped_column(String(7), nullable=False, default="2026-12")
    monthly_ai_quota: Mapped[int] = mapped_column(Integer, nullable=False, default=500)
    used_ai_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ai_cost_fen_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    pilot_valid_days: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    pilot_uv_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=1000)
    first_scanned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class Product(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False, index=True)
    model_code: Mapped[str] = mapped_column(String(64), nullable=False)
    name_i18n: Mapped[dict] = mapped_column(JSON, nullable=False)
    brand_name_i18n: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    template_type: Mapped[str] = mapped_column(String(32), nullable=False, default="mech_v1")
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="CNY")
    unit_return_loss: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False, default=300.0)
    loss_confirmed_by: Mapped[str | None] = mapped_column(String(64))
    spares_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    emergency_contact: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class ProductGuide(Base):
    __tablename__ = "product_guides"
    __table_args__ = (Index("idx_guides_product_active", "product_id", "is_active"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False, index=True)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False)
    version_no: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    batch_code: Mapped[str] = mapped_column(String(32), nullable=False, default="STD")
    batch_label_i18n: Mapped[dict] = mapped_column(JSON, nullable=False)
    batch_thumb_url: Mapped[str | None] = mapped_column(String(512))
    content_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    offline_zip_key: Mapped[str | None] = mapped_column(String(512))
    content_confirmed_by: Mapped[str | None] = mapped_column(String(64))
    content_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class QrChannel(Base):
    __tablename__ = "qr_channels"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False, index=True)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False)
    short_code: Mapped[str] = mapped_column(String(16), unique=True, nullable=False)
    channel_compliance_profile: Mapped[str] = mapped_column(String(32), nullable=False, default="STANDARD_DIRECT")
    sticker_mount_type: Mapped[str] = mapped_column(String(24), nullable=False, default="SINGLE_FLAT_LABEL")
    printed_sticker_qty: Mapped[int] = mapped_column(Integer, nullable=False, default=500)
    sticker_config_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    pilot_seed_devices: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    pilot_seed_subnets: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    unique_device_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    real_scan_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    first_scanned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class InspectLog(Base):
    __tablename__ = "inspect_logs"
    __table_args__ = (
        Index("idx_inspect_purge", "raw_purged", "purge_after"),
        Index("idx_inspect_device_day", "device_fp_hash", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    guide_id: Mapped[str] = mapped_column(String(36), ForeignKey("product_guides.id"), nullable=False)
    session_id: Mapped[str] = mapped_column(String(64), nullable=False)
    device_fp_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    step_id: Mapped[str] = mapped_column(String(64), nullable=False)
    raw_image_key: Mapped[str] = mapped_column(String(512), nullable=False)
    verdict: Mapped[str] = mapped_column(String(24), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    ai_reason: Mapped[str | None] = mapped_column(Text)
    matched_spare_sku: Mapped[str | None] = mapped_column(String(64))
    cost_fen: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    bound_to_voucher: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    raw_purged: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    purge_after: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class Voucher(Base):
    __tablename__ = "vouchers"
    __table_args__ = (
        Index("idx_vouchers_tenant_time", "tenant_id", "outcome", "created_at"),
        Index("idx_vouchers_tenant_code", "tenant_id", "voucher_no"),
        Index("idx_vouchers_device_dup", "tenant_id", "device_fp_hash", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    voucher_no: Mapped[str] = mapped_column(String(16), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False)
    guide_id: Mapped[str] = mapped_column(String(36), ForeignKey("product_guides.id"), nullable=False)
    inspect_log_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("inspect_logs.id"))
    device_fp_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    dup_claim_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    voucher_type: Mapped[str] = mapped_column(String(24), nullable=False, default="SPARE_DISPATCH")
    merchant_order_memo: Mapped[str | None] = mapped_column(String(64))
    matched_spare_sku: Mapped[str | None] = mapped_column(String(64))
    proof_image_key: Mapped[str] = mapped_column(String(512), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="CNY")
    return_loss_avoided: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False, default=0.0)
    spare_part_cost: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False, default=0.0)
    net_saved_amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False, default=0.0)
    outcome: Mapped[str] = mapped_column(String(24), nullable=False, default="UNVERIFIED")
    hmac_sig: Mapped[str] = mapped_column(String(64), nullable=False)
    magic_token_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    magic_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    confirmed_by: Mapped[str | None] = mapped_column(String(64))
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class TelemetryEvent(Base):
    __tablename__ = "telemetry_events"
    __table_args__ = (
        Index("idx_events_funnel", "tenant_id", "product_id", "event_type", "created_at"),
        Index("idx_events_bottleneck", "guide_id", "step_id", "event_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    product_id: Mapped[str] = mapped_column(String(36), nullable=False)
    guide_id: Mapped[str] = mapped_column(String(36), nullable=False)
    session_id: Mapped[str] = mapped_column(String(64), nullable=False)
    device_fp_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    scene: Mapped[str] = mapped_column(String(32), nullable=False)
    step_id: Mapped[str | None] = mapped_column(String(64))
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
