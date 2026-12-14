from __future__ import annotations

from fastapi import APIRouter, Depends, File, Header, HTTPException, Query, Response, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_token
from app.schemas.guide import (
    ChannelConfigUpdateRequest,
    DashboardResponse,
    GuideAuthorizeRequest,
    GuideCreateUpdateRequest,
    MerchantLoginRequest,
    MerchantLoginResponse,
    MerchantSettingsUpdateRequest,
    ProductCreateRequest,
    ProductUpdateRequest,
    VoucherConfirmRequest,
    VoucherConfirmResponse,
    VoucherDetailDTO,
)
from app.services.backup_svc import build_offline_backup_zip
from app.services.merchant_svc import (
    authenticate_merchant,
    authorize_guide,
    confirm_voucher,
    create_product_and_channel,
    get_merchant_dashboard,
    list_merchant_workspace,
    lookup_vouchers,
    save_or_update_guide,
    test_merchant_webhook,
    update_channel_config,
    update_merchant_settings,
    update_product_commercials,
    upload_merchant_media,
)

router = APIRouter(prefix="/api/v1/merchant", tags=["merchant"])


def _require_merchant(authorization: str | None) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing merchant access token")
    token = authorization.split(" ", 1)[1].strip()
    try:
        claims = decode_token(token)
        if claims.get("typ") != "merchant":
            raise ValueError("Invalid token role")
        return claims
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Merchant token expired or invalid") from exc


@router.post("/login", response_model=MerchantLoginResponse)
async def api_merchant_login(
    req: MerchantLoginRequest,
    db: AsyncSession = Depends(get_db),
) -> MerchantLoginResponse:
    return await authenticate_merchant(db, account=req.account, password=req.password)


@router.get("/dashboard", response_model=DashboardResponse)
async def api_merchant_dashboard(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> DashboardResponse:
    claims = _require_merchant(authorization)
    return await get_merchant_dashboard(db, tenant_id=claims["tid"])


@router.get("/workspace")
async def api_merchant_workspace(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict:
    claims = _require_merchant(authorization)
    return await list_merchant_workspace(db, tenant_id=claims["tid"])


@router.post("/products")
async def api_merchant_create_product(
    req: ProductCreateRequest,
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict:
    claims = _require_merchant(authorization)
    return await create_product_and_channel(db, tenant_id=claims["tid"], req=req)


@router.put("/products/{product_id}")
async def api_merchant_update_product(
    product_id: str,
    req: ProductUpdateRequest,
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict:
    claims = _require_merchant(authorization)
    return await update_product_commercials(db, tenant_id=claims["tid"], product_id=product_id, req=req)


@router.post("/guides")
async def api_merchant_create_guide(
    req: GuideCreateUpdateRequest,
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict:
    claims = _require_merchant(authorization)
    return await save_or_update_guide(db, tenant_id=claims["tid"], req=req)


@router.put("/guides/{guide_id}")
async def api_merchant_update_guide(
    guide_id: str,
    req: GuideCreateUpdateRequest,
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict:
    claims = _require_merchant(authorization)
    return await save_or_update_guide(db, tenant_id=claims["tid"], req=req, guide_id=guide_id)


@router.post("/guides/{guide_id}/authorize")
async def api_merchant_authorize_guide(
    guide_id: str,
    req: GuideAuthorizeRequest,
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict:
    claims = _require_merchant(authorization)
    return await authorize_guide(db, tenant_id=claims["tid"], guide_id=guide_id, req=req)


@router.put("/channels/{channel_id}")
async def api_merchant_update_channel(
    channel_id: str,
    req: ChannelConfigUpdateRequest,
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict:
    claims = _require_merchant(authorization)
    return await update_channel_config(db, tenant_id=claims["tid"], channel_id=channel_id, req=req)


@router.get("/vouchers", response_model=list[VoucherDetailDTO])
async def api_merchant_lookup_vouchers(
    q: str = Query(default=""),
    outcome: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[VoucherDetailDTO]:
    claims = _require_merchant(authorization)
    return await lookup_vouchers(db, tenant_id=claims["tid"], q=q, outcome=outcome, limit=limit)


@router.post("/vouchers/{voucher_id_or_no}/confirm", response_model=VoucherConfirmResponse)
async def api_merchant_confirm_voucher(
    voucher_id_or_no: str,
    req: VoucherConfirmRequest,
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> VoucherConfirmResponse:
    claims = _require_merchant(authorization)
    return await confirm_voucher(
        db,
        tenant_id=claims["tid"],
        voucher_id_or_no=voucher_id_or_no,
        req=req,
    )


@router.post("/media/upload")
async def api_merchant_upload_media(
    file: UploadFile = File(...),
    authorization: str | None = Header(default=None),
) -> dict:
    claims = _require_merchant(authorization)
    raw = await file.read()
    return upload_merchant_media(tenant_id=claims["tid"], raw_bytes=raw)


@router.get("/backup/offline.zip")
async def api_merchant_offline_backup(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> Response:
    claims = _require_merchant(authorization)
    filename, raw_zip = await build_offline_backup_zip(db, tenant_id=claims["tid"])
    return Response(
        content=raw_zip,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.put("/settings")
async def api_merchant_update_settings(
    req: MerchantSettingsUpdateRequest,
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict:
    claims = _require_merchant(authorization)
    return await update_merchant_settings(db, tenant_id=claims["tid"], req=req)


@router.post("/webhook/test")
async def api_merchant_test_webhook(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict:
    claims = _require_merchant(authorization)
    return await test_merchant_webhook(db, tenant_id=claims["tid"])
