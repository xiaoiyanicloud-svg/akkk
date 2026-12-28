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
    ReleaseCheck,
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


class InspectionOnly:
    can_create = False
    can_edit = False
    can_delete = False
    can_view_details = False
    can_export = False


class MerchantAdmin(InspectionOnly, ModelView, model=Merchant):
    name = "商户租户"
    name_plural = "1. 商户与止损配置"
    icon = "fa-solid fa-building"
    column_list = [
        Merchant.id,
        Merchant.name,
        Merchant.unit_save_cost,
        Merchant.currency,
        Merchant.cross_border_mode,
    ]
    column_searchable_list = [Merchant.id, Merchant.name]


class MerchantUserAdmin(InspectionOnly, ModelView, model=MerchantUser):
    name = "商家账号"
    name_plural = "2. 老板与客服账号"
    icon = "fa-solid fa-users"
    column_list = [
        MerchantUser.merchant_id,
        MerchantUser.role,
    ]
    column_searchable_list = [MerchantUser.merchant_id]


class ProductModelAdmin(InspectionOnly, ModelView, model=ProductModel):
    name = "产品机型"
    name_plural = "3. 机型发布状态"
    icon = "fa-solid fa-box"
    column_list = [
        ProductModel.id,
        ProductModel.merchant_id,
        ProductModel.code,
        ProductModel.read_mode,
        ProductModel.state_event_id,
    ]
    column_searchable_list = [ProductModel.id, ProductModel.code]


class TelemetryEventAdmin(InspectionOnly, ModelView, model=TelemetryEvent):
    name = "行为埋点"
    name_plural = "4. 扫码与排障埋点"
    icon = "fa-solid fa-chart-line"
    column_list = [
        TelemetryEvent.merchant_id,
        TelemetryEvent.model_id,
        TelemetryEvent.event_type,
        TelemetryEvent.created_at,
    ]


class ClaimTicketAdmin(InspectionOnly, ModelView, model=ClaimTicket):
    name = "补件核销单"
    name_plural = "5. 4位口令核销台账"
    icon = "fa-solid fa-ticket"
    column_list = [
        ClaimTicket.merchant_id,
        ClaimTicket.model_id,
        ClaimTicket.status,
        ClaimTicket.verified_at,
        ClaimTicket.created_at,
    ]
    column_searchable_list = [ClaimTicket.merchant_id, ClaimTicket.model_id]


class SampleInspectionAdmin(InspectionOnly, ModelView, model=ReleaseCheck):
    name = "样贴复核"
    name_plural = "6. 样贴记录 · 异常请提示厂家复核"
    column_list = [ReleaseCheck.merchant_id, ReleaseCheck.product_id, ReleaseCheck.snapshot_id,
                   ReleaseCheck.case_key, ReleaseCheck.result, ReleaseCheck.checked_at]
    column_searchable_list = [ReleaseCheck.merchant_id, ReleaseCheck.product_id]
    column_default_sort = [(ReleaseCheck.checked_at, True)]
    column_labels = {ReleaseCheck.result: "厂家记录（blocked 待验，fail 退回，pass 已验）"}

    def list_query(self, request):
        return super().list_query(request).where(ReleaseCheck.executor_kind == "sample_sticker",
                                                 ReleaseCheck.case_key.like("sticker:%"))

    def count_query(self, request):
        return super().count_query(request).where(ReleaseCheck.executor_kind == "sample_sticker",
                                                  ReleaseCheck.case_key.like("sticker:%"))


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
    admin.add_view(SampleInspectionAdmin)
    return admin
