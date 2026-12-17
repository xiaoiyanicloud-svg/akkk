from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.merchant_routes import merchant_login, require_merchant_auth
from app.core.database import get_db
from app.models.db_models import Merchant, MerchantUser, ProductModel
from app.schemas.api_schemas import (
    AiGenerateFaultRequest,
    AiGenerateFaultResponse,
    AiPolishContentRequest,
    AiPolishContentResponse,
    AiRecommendPartsRequest,
    AiRecommendPartsResponse,
    MerchantLoginRequest,
)
from app.schemas.guide import (
    AiManualParseRequest,
    AiManualParseResponse,
    ChannelConfigUpdateRequest,
    GuideAuthorizeRequest,
    GuideCreateUpdateRequest,
    LangCode,
    MerchantComplianceUpdateRequest,
    MerchantSettingsUpdateRequest,
    ProductCreateRequest,
    ProductUpdateRequest,
)
from app.services.ai_assist_svc import (
    generate_fault_card,
    parse_manual_and_reviews_to_config,
    polish_merchant_content,
    recommend_wearable_parts,
)
from app.services.backup_svc import build_offline_backup_zip
from app.services.merchant_svc import (
    authorize_guide,
    create_merchant_cs_user,
    create_product_and_channel,
    delete_guide_batch,
    delete_product_safely,
    get_backup_status,
    list_merchant_users,
    list_merchant_workspace,
    push_merchant_weekly_report,
    save_or_update_guide,
    test_merchant_webhook,
    toggle_guide_batch_status,
    update_channel_config,
    update_merchant_compliance,
    update_merchant_user,
    update_merchant_webhook_settings,
    update_product_commercials,
    upload_merchant_media,
    upload_merchant_video,
)
from app.services.sticker_svc import render_model_sticker_svg

router = APIRouter(prefix="/api/v1", tags=["merchant-v1"])


def require_owner_auth(
    auth: tuple[MerchantUser, Merchant] = Depends(require_merchant_auth),
) -> tuple[MerchantUser, Merchant]:
    user, merchant = auth
    if user.role != "owner":
        raise HTTPException(status_code=403, detail="仅老板 (owner) 账号可操作机型编排与部署配置")
    return user, merchant


@router.get("/sticker/{short_code}.svg")
async def get_v1_sticker_svg(
    short_code: str,
    size: str = Query(default="50x30", pattern="^(50x30|60x40)$"),
    lang: LangCode | None = Query(default=None),
    batch: str | None = Query(default=None),
    tagline: str | None = Query(default=None),
    show_batch: int = Query(default=1),
    download: int = Query(default=0),
    db: AsyncSession = Depends(get_db),
) -> Response:
    needle = short_code.strip()
    candidates = list(
        (await db.execute(select(ProductModel))).scalars().all()
    )
    needle_l = needle.lower()
    model = next((pm for pm in candidates if pm.id == needle), None)
    if not model:
        model = next((pm for pm in candidates if pm.code.lower() == needle_l), None)
    if not model:
        model = next(
            (pm for pm in candidates if str((pm.config_json or {}).get("short_code") or "").strip().lower() == needle_l),
            None,
        )
    if not model:
        raise HTTPException(status_code=404, detail=f"Sticker short code '{short_code}' not found")

    m_res = await db.execute(select(Merchant).where(Merchant.id == model.merchant_id))
    merchant = m_res.scalar_one()

    svg_text = render_model_sticker_svg(
        model,
        merchant,
        batch_code=batch,
        size_preset=size,
        lang=lang,
        tagline=tagline,
        show_batch=bool(show_batch == 1),
    )
    headers = {
        "Cache-Control": "no-store",
        "Content-Security-Policy": "default-src 'none'; sandbox",
        "X-Content-Type-Options": "nosniff",
    }
    if download == 1:
        headers["Content-Disposition"] = f'attachment; filename="sticker-{model.id}-{size}.svg"'
    return Response(content=svg_text, media_type="image/svg+xml", headers=headers)


@router.post("/merchant/login")
async def api_v1_merchant_login(
    req: MerchantLoginRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await merchant_login(req, db)


@router.get("/merchant/workspace")
async def api_v1_merchant_workspace(
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await list_merchant_workspace(db, merchant=merchant)


@router.post("/merchant/products")
async def api_v1_merchant_create_product(
    req: ProductCreateRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await create_product_and_channel(db, merchant=merchant, req=req)


@router.put("/merchant/products/{product_id}")
async def api_v1_merchant_update_product(
    product_id: str,
    req: ProductUpdateRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await update_product_commercials(db, merchant=merchant, product_id=product_id, req=req)


@router.delete("/merchant/products/{product_id}")
async def api_v1_merchant_delete_product(
    product_id: str,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await delete_product_safely(db, merchant=merchant, product_id=product_id)


@router.post("/merchant/guides")
async def api_v1_merchant_create_guide(
    req: GuideCreateUpdateRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await save_or_update_guide(db, merchant=merchant, req=req)


@router.put("/merchant/guides/{guide_id}")
async def api_v1_merchant_update_guide(
    guide_id: str,
    req: GuideCreateUpdateRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await save_or_update_guide(db, merchant=merchant, req=req, guide_id=guide_id)


@router.post("/merchant/guides/{guide_id}/authorize")
async def api_v1_merchant_authorize_guide(
    guide_id: str,
    req: GuideAuthorizeRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await authorize_guide(db, merchant=merchant, guide_id=guide_id, req=req)


class GuideBatchStatusPatchRequest(BaseModel):
    is_active: bool


@router.patch("/merchant/guides/{guide_id}/status")
async def api_v1_merchant_patch_guide_status(
    guide_id: str,
    req: GuideBatchStatusPatchRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await toggle_guide_batch_status(db, merchant=merchant, guide_id=guide_id, is_active=req.is_active)


@router.delete("/merchant/guides/{guide_id}")
async def api_v1_merchant_delete_guide(
    guide_id: str,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await delete_guide_batch(db, merchant=merchant, guide_id=guide_id)


@router.put("/merchant/channels/{channel_id}")
async def api_v1_merchant_update_channel(
    channel_id: str,
    req: ChannelConfigUpdateRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await update_channel_config(db, merchant=merchant, channel_id=channel_id, req=req)


async def _read_upload_capped(file: UploadFile, max_bytes: int, *, status_code: int = 400) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(status_code=status_code, detail=f"上传文件体积不能超过 {max_bytes // (1024 * 1024)}MB")
        chunks.append(chunk)
    return b"".join(chunks)


@router.post("/merchant/media/upload")
async def api_v1_merchant_upload_media(
    file: UploadFile = File(...),
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
) -> dict[str, str]:
    _user, merchant = auth
    raw = await _read_upload_capped(file, 10 * 1024 * 1024, status_code=400)
    return upload_merchant_media(merchant_id=merchant.id, raw_bytes=raw)


@router.post("/merchant/media/video")
async def api_v1_merchant_upload_video(
    file: UploadFile = File(...),
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
) -> dict[str, Any]:
    _user, merchant = auth
    raw = await _read_upload_capped(file, 15 * 1024 * 1024, status_code=400)
    return await asyncio.to_thread(
        upload_merchant_video,
        merchant_id=merchant.id,
        filename=file.filename,
        content_type=file.content_type,
        raw_bytes=raw,
    )


@router.get("/merchant/backup/status")
async def api_v1_merchant_backup_status(
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await get_backup_status(db, merchant=merchant)


class MerchantTeamUserCreateRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=6, max_length=128)


class MerchantTeamUserPatchRequest(BaseModel):
    is_active: bool | None = None
    new_password: str | None = Field(default=None, max_length=128)


@router.get("/merchant/users")
async def api_v1_merchant_list_users(
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await list_merchant_users(db, merchant=merchant)


@router.post("/merchant/users")
async def api_v1_merchant_create_user(
    req: MerchantTeamUserCreateRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await create_merchant_cs_user(
        db,
        merchant=merchant,
        username=req.username,
        password=req.password,
    )


@router.patch("/merchant/users/{user_id}")
async def api_v1_merchant_patch_user(
    user_id: str,
    req: MerchantTeamUserPatchRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    operator, merchant = auth
    return await update_merchant_user(
        db,
        merchant=merchant,
        operator=operator,
        user_id=user_id,
        is_active=req.is_active,
        new_password=req.new_password,
    )


@router.post("/merchant/report/push-weekly")
async def api_v1_merchant_push_weekly_report(
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await push_merchant_weekly_report(db, merchant=merchant, force=True)


@router.get("/merchant/backup/offline.zip")
async def api_v1_merchant_offline_backup(
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> Response:
    _user, merchant = auth
    filename, raw_zip, meta = await build_offline_backup_zip(db, merchant_id=merchant.id)
    return Response(
        content=raw_zip,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Backup-Size": str(meta["size_bytes"]),
            "Cache-Control": "no-store",
        },
    )


@router.put("/merchant/compliance")
async def api_v1_merchant_update_compliance(
    req: MerchantComplianceUpdateRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await update_merchant_compliance(db, merchant=merchant, req=req)


@router.put("/merchant/settings")
async def api_v1_merchant_update_settings(
    req: MerchantSettingsUpdateRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await update_merchant_webhook_settings(db, merchant=merchant, req=req)


async def _assert_product_belongs_to_merchant(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str | None,
) -> None:
    if not product_id or not product_id.strip():
        return
    needle = product_id.strip()
    res = await db.execute(select(ProductModel).where(ProductModel.id == needle))
    model = res.scalar_one_or_none()
    if not model:
        raise HTTPException(status_code=404, detail=f"机型 '{needle}' 不存在")
    if model.merchant_id != merchant_id:
        raise HTTPException(status_code=403, detail="无权操作其他厂家的机型配置")


@router.post("/merchant/ai/parse-manual", response_model=AiManualParseResponse)
async def api_v1_merchant_ai_parse_manual(
    req: AiManualParseRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> AiManualParseResponse:
    _user, merchant = auth
    await _assert_product_belongs_to_merchant(db, merchant_id=merchant.id, product_id=req.product_id)
    has_text = bool(req.manual_text.strip() or req.bad_reviews or req.reviews or req.bad_reviews_text.strip())
    has_images = any(isinstance(img, str) and img.strip() for img in req.images)
    if not has_text and not has_images:
        raise HTTPException(status_code=400, detail="请至少粘贴产品说明书文本、高频差评内容或上传说明书图片")
    return await parse_manual_and_reviews_to_config(
        model_code=req.model_code.strip(),
        product_name=req.product_name.strip(),
        template_type=req.template_type,
        region_profile=req.region_profile,
        manual_text=req.manual_text,
        bad_reviews=req.bad_reviews,
        reviews=req.reviews,
        bad_reviews_text=req.bad_reviews_text,
        images=req.images,
    )


@router.post("/merchant/ai/polish-content", response_model=AiPolishContentResponse)
async def api_v1_merchant_ai_polish_content(
    req: AiPolishContentRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> AiPolishContentResponse:
    _user, merchant = auth
    await _assert_product_belongs_to_merchant(db, merchant_id=merchant.id, product_id=req.product_id)
    if not req.payload:
        raise HTTPException(status_code=400, detail="payload 不能为空")
    return await polish_merchant_content(
        mode=req.mode,
        target_type=req.target_type,
        template_type=req.template_type,
        payload=req.payload,
    )


@router.post("/merchant/ai/generate-fault", response_model=AiGenerateFaultResponse)
async def api_v1_merchant_ai_generate_fault(
    req: AiGenerateFaultRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> AiGenerateFaultResponse:
    _user, merchant = auth
    await _assert_product_belongs_to_merchant(db, merchant_id=merchant.id, product_id=req.product_id)
    if not req.symptom.strip():
        raise HTTPException(status_code=400, detail="请输入故障现象描述")
    return await generate_fault_card(
        symptom=req.symptom,
        template_type=req.template_type,
        existing_steps=req.existing_steps,
        existing_parts=req.existing_parts,
    )


@router.post("/merchant/ai/recommend-parts", response_model=AiRecommendPartsResponse)
async def api_v1_merchant_ai_recommend_parts(
    req: AiRecommendPartsRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> AiRecommendPartsResponse:
    _user, merchant = auth
    await _assert_product_belongs_to_merchant(db, merchant_id=merchant.id, product_id=req.product_id)
    return await recommend_wearable_parts(
        model_name=req.model_name.strip(),
        template_type=req.template_type,
        existing_part_names=req.existing_part_names,
    )


@router.post("/merchant/webhook/test")
async def api_v1_merchant_test_webhook(
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
) -> dict[str, Any]:
    _user, merchant = auth
    return await test_merchant_webhook(merchant=merchant)
