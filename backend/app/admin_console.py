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
    ClaimTicket,
    Merchant,
    MerchantUser,
    ProductModel,
    TelemetryEvent,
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


class MerchantAdmin(ModelView, model=Merchant):
    name = "商户租户"
    name_plural = "1. 商户与止损配置"
    icon = "fa-solid fa-building"
    column_list = [
        Merchant.id,
        Merchant.name,
        Merchant.unit_save_cost,
        Merchant.currency,
        Merchant.cross_border_mode,
        Merchant.notify_webhook_url,
    ]
    column_searchable_list = [Merchant.id, Merchant.name]


class MerchantUserAdmin(ModelView, model=MerchantUser):
    name = "商家账号"
    name_plural = "2. 老板与客服账号"
    icon = "fa-solid fa-users"
    column_list = [
        MerchantUser.username,
        MerchantUser.merchant_id,
        MerchantUser.role,
    ]
    column_searchable_list = [MerchantUser.username, MerchantUser.merchant_id]


class ProductModelAdmin(ModelView, model=ProductModel):
    name = "产品机型"
    name_plural = "3. 机型图纸与批次"
    icon = "fa-solid fa-box"
    column_list = [
        ProductModel.id,
        ProductModel.merchant_id,
        ProductModel.code,
    ]
    column_searchable_list = [ProductModel.id, ProductModel.code]


class TelemetryEventAdmin(ModelView, model=TelemetryEvent):
    name = "行为埋点"
    name_plural = "4. 扫码与排障埋点"
    icon = "fa-solid fa-chart-line"
    column_list = [
        TelemetryEvent.merchant_id,
        TelemetryEvent.model_id,
        TelemetryEvent.event_type,
        TelemetryEvent.fault_id,
        TelemetryEvent.created_at,
    ]


class ClaimTicketAdmin(ModelView, model=ClaimTicket):
    name = "补件核销单"
    name_plural = "5. 4位口令核销台账"
    icon = "fa-solid fa-ticket"
    column_list = [
        ClaimTicket.code,
        ClaimTicket.merchant_id,
        ClaimTicket.model_id,
        ClaimTicket.part_name,
        ClaimTicket.status,
        ClaimTicket.ai_audit_note,
        ClaimTicket.verified_by,
        ClaimTicket.verified_at,
        ClaimTicket.created_at,
    ]
    column_searchable_list = [ClaimTicket.code, ClaimTicket.part_name]


def setup_sqladmin(app: FastAPI) -> Admin:
    """Mount SQLAdmin internal ops console at /sys-admin."""
    app.add_middleware(SessionMiddleware, secret_key=settings.app_secret)
    auth_backend = SuperAdminAuth(secret_key=settings.app_secret)
    admin = Admin(
        app=app,
        engine=engine,
        title="AKKK 超管台 (SQLAdmin)",
        base_url="/sys-admin",
        authentication_backend=auth_backend,
    )
    admin.add_view(MerchantAdmin)
    admin.add_view(MerchantUserAdmin)
    admin.add_view(ProductModelAdmin)
    admin.add_view(TelemetryEventAdmin)
    admin.add_view(ClaimTicketAdmin)
    return admin
