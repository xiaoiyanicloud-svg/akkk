from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.guide import VoucherConfirmRequest, VoucherConfirmResponse, VoucherDetailDTO
from app.services.merchant_svc import confirm_voucher_by_magic_token, get_voucher_by_magic_token

router = APIRouter(prefix="/api/v1/magic", tags=["magic-confirm"])


@router.get("/vouchers/{raw_token}", response_model=VoucherDetailDTO)
async def api_magic_get_voucher(
    raw_token: str,
    db: AsyncSession = Depends(get_db),
) -> VoucherDetailDTO:
    return await get_voucher_by_magic_token(db, raw_token=raw_token)


@router.post("/vouchers/{raw_token}/confirm", response_model=VoucherConfirmResponse)
async def api_magic_confirm_voucher(
    raw_token: str,
    req: VoucherConfirmRequest,
    db: AsyncSession = Depends(get_db),
) -> VoucherConfirmResponse:
    return await confirm_voucher_by_magic_token(db, raw_token=raw_token, req=req)
