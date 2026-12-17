from __future__ import annotations

from datetime import datetime, timezone
import uuid
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Merchant(Base):
    __tablename__ = "merchants"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    unit_save_cost: Mapped[float] = mapped_column(Float, nullable=False, default=300.0)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="CNY")
    cross_border_mode: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notify_webhook_url: Mapped[str | None] = mapped_column(String(512))
    contact_wechat: Mapped[str | None] = mapped_column(String(64))
    deploy_config_json: Mapped[dict | None] = mapped_column(JSON)


class MerchantUser(Base):
    __tablename__ = "merchant_users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False, default="cs")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class ProductModel(Base):
    __tablename__ = "product_models"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    config_json: Mapped[dict] = mapped_column(JSON, nullable=False)


class TelemetryEvent(Base):
    __tablename__ = "telemetry_events"
    __table_args__ = (
        Index("idx_telemetry_merchant_type", "merchant_id", "event_type", "created_at"),
        Index("idx_telemetry_merchant_fault", "merchant_id", "fault_id"),
        Index("idx_telemetry_merchant_device", "merchant_id", "device_fp_hash"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("product_models.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    fault_id: Mapped[str | None] = mapped_column(String(64))
    device_fp_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class ClaimTicket(Base):
    __tablename__ = "claim_tickets"
    __table_args__ = (
        Index("idx_claims_merchant_code", "merchant_id", "code"),
        Index("idx_claims_merchant_status", "merchant_id", "status", "created_at"),
        Index("idx_claims_merchant_device", "merchant_id", "device_fp_hash", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("product_models.id", ondelete="CASCADE"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(16), unique=True, nullable=False, index=True)
    part_name: Mapped[str] = mapped_column(String(128), nullable=False)
    fault_trace: Mapped[str | None] = mapped_column(String(256))
    photo_url: Mapped[str] = mapped_column(String(512), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="PENDING")
    remark: Mapped[str | None] = mapped_column(Text)
    ai_audit_note: Mapped[str | None] = mapped_column(Text)
    verified_by: Mapped[str | None] = mapped_column(String(64))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    device_fp_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    spare_part_cost: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    return_loss_avoided: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False, default="UNVERIFIED")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
