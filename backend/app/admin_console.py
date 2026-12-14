from __future__ import annotations

import hmac
from fastapi import FastAPI
from sqladmin import Admin, ModelView
from sqladmin.authentication import AuthenticationBackend
from starlette.middleware.sessions import SessionMiddleware
from starlette.requests import Request

from app.core.config import settings
from app.core.database import engine
from app.models.db_models import (
    InspectLog,
    Product,
    ProductGuide,
    QrChannel,
    TelemetryEvent,
    Tenant,
    Voucher,
)


class SuperAdminAuth(AuthenticationBackend):
    async def login(self, request: Request) -> bool:
        form = await request.form()
        username = str(form.get("username", ""))
        password = str(form.get("password", ""))
        if hmac.compare_digest(username, settings.superadmin_user) and hmac.compare_digest(
            password, settings.superadmin_pass
        ):
            request.session.update({"superadmin": username})
            return True
        return False

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        return bool(request.session.get("superadmin"))


class TenantAdmin(ModelView, model=Tenant):
    name = "租户管理"
    name_plural = "1. 租户与额度"
    icon = "fa-solid fa-building"
    column_list = [
        Tenant.name,
        Tenant.login_account,
        Tenant.region_profile,
        Tenant.plan_tier,
        Tenant.quota_ym,
        Tenant.used_ai_count,
        Tenant.monthly_ai_quota,
        Tenant.ai_cost_fen_total,
        Tenant.first_scanned_at,
    ]
    column_searchable_list = [Tenant.name, Tenant.login_account]


class ProductAdmin(ModelView, model=Product):
    name = "硬件商品"
    name_plural = "2. 硬件与退货尺子"
    icon = "fa-solid fa-box"
    column_list = [
        Product.model_code,
        Product.template_type,
        Product.currency,
        Product.unit_return_loss,
        Product.loss_confirmed_by,
        Product.created_at,
    ]


class ProductGuideAdmin(ModelView, model=ProductGuide):
    name = "教程版本"
    name_plural = "3. 批次教程与授权锁"
    icon = "fa-solid fa-book-open"
    column_list = [
        ProductGuide.batch_code,
        ProductGuide.version_no,
        ProductGuide.is_active,
        ProductGuide.content_confirmed_by,
        ProductGuide.content_confirmed_at,
        ProductGuide.published_at,
    ]


class QrChannelAdmin(ModelView, model=QrChannel):
    name = "贴纸活码"
    name_plural = "4. 短码通道与试跑种子"
    icon = "fa-solid fa-qrcode"
    column_list = [
        QrChannel.short_code,
        QrChannel.channel_compliance_profile,
        QrChannel.sticker_mount_type,
        QrChannel.unique_device_count,
        QrChannel.real_scan_count,
        QrChannel.first_scanned_at,
    ]


class InspectLogAdmin(ModelView, model=InspectLog):
    name = "拍照质检"
    name_plural = "5. 拍照核验记录"
    icon = "fa-solid fa-camera"
    column_list = [
        InspectLog.step_id,
        InspectLog.verdict,
        InspectLog.confidence,
        InspectLog.matched_spare_sku,
        InspectLog.bound_to_voucher,
        InspectLog.raw_purged,
        InspectLog.created_at,
    ]


class VoucherAdmin(ModelView, model=Voucher):
    name = "补发凭证"
    name_plural = "6. 4位口令与核销台账"
    icon = "fa-solid fa-ticket"
    column_list = [
        Voucher.voucher_no,
        Voucher.matched_spare_sku,
        Voucher.outcome,
        Voucher.net_saved_amount,
        Voucher.dup_claim_count,
        Voucher.confirmed_by,
        Voucher.created_at,
    ]
    column_searchable_list = [Voucher.voucher_no, Voucher.matched_spare_sku]


class TelemetryEventAdmin(ModelView, model=TelemetryEvent):
    name = "漏斗埋点"
    name_plural = "7. 扫码漏斗与卡点埋点"
    icon = "fa-solid fa-chart-line"
    column_list = [
        TelemetryEvent.scene,
        TelemetryEvent.step_id,
        TelemetryEvent.event_type,
        TelemetryEvent.created_at,
    ]


def setup_sqladmin(app: FastAPI) -> Admin:
    """Mount open-source SQLAdmin enterprise superadmin DB console at /sys-admin."""
    app.add_middleware(SessionMiddleware, secret_key=settings.app_secret)
    auth_backend = SuperAdminAuth(secret_key=settings.app_secret)
    admin = Admin(
        app=app,
        engine=engine,
        title="AKKK 超管台 (SQLAdmin)",
        base_url="/sys-admin",
        authentication_backend=auth_backend,
    )
    admin.add_view(TenantAdmin)
    admin.add_view(ProductAdmin)
    admin.add_view(ProductGuideAdmin)
    admin.add_view(QrChannelAdmin)
    admin.add_view(InspectLogAdmin)
    admin.add_view(VoucherAdmin)
    admin.add_view(TelemetryEventAdmin)
    return admin
