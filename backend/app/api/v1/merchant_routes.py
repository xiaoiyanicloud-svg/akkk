from __future__ import annotations

import asyncio
import hashlib
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile
from pathlib import Path
from typing import Annotated, Any, Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Path as PathParam, Query, Request, Response, UploadFile
from pydantic import BaseModel, Field
import hmac
from app.services import sample_scan
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.merchant_routes import merchant_login, require_merchant_auth
from app.core.database import get_db
from app.core.soft_limiter import get_client_ip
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
from app.services import extraction_svc, guide_materials, knowledge_studio_svc, release_svc, source_inbox_svc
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
from app.services.official_state_svc import resolve_official_product_state
from app.services.source_inbox_svc import normalize_token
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
    state = await resolve_official_product_state(db, model_id_or_code=short_code)
    if state.model is None or state.merchant is None:
        raise HTTPException(status_code=state.http_status, detail=state.detail)
    model, merchant = state.model, state.merchant

    svg_text = render_model_sticker_svg(
        model,
        merchant,
        entry_code=state.entry.token_key if state.entry else None,
        channel=state.entry.channel_limit if state.entry else None,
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


class StickerDesignRequest(BaseModel):
    entry_code: str = Field(..., min_length=1, max_length=96)
    size: Literal["50x30", "60x40"] = "50x30"
    lang: LangCode | None = None
    tagline: str | None = Field(default=None, max_length=120)


class SampleDesign(StickerDesignRequest):
    batch_code: str = Field(..., min_length=1, max_length=64)
    publication_id: str = Field(..., min_length=1, max_length=64)


class SampleStatusRequest(SampleDesign):
    batch_codes: list[str] | None = Field(default=None, min_length=1, max_length=100)


class SampleStickerRequest(SampleDesign):
    request_key: str = Field(..., min_length=1, max_length=128)
    result: Literal["pass", "fail", "start"]
    receipt: str = Field(default="", max_length=10, pattern=r"^[A-Fa-f0-9]*$")


class BulkStickerRequest(StickerDesignRequest):
    publication_id: str = Field(..., min_length=1, max_length=64)
    batch_codes: list[str] = Field(..., min_length=1, max_length=100)


async def _current_sticker_state(db, merchant: Merchant, product_id: str, design: StickerDesignRequest):
    state = await resolve_official_product_state(db, model_id_or_code=product_id, entry_code=design.entry_code)
    if (not state.model or state.model.id != product_id or state.model.merchant_id != merchant.id or not state.entry
            or state.entry.token_key != normalize_token(design.entry_code)):
        raise HTTPException(status_code=404, detail="找不到本企业该机型的贴纸入口")
    if (
        state.status != "v1_published" or not state.publication or not state.snapshot
        or state.entry.status != "active" or state.publication.event_id != design.publication_id
    ):
        raise HTTPException(status_code=409, detail="请先正式发布，或重新确认当前发布版本后试扫样贴")
    await release_svc.read_public_published_bundle(
        db, token_or_id=product_id, entry_code=state.entry.token_key, requested_lang=design.lang,
    )
    return state


def _sticker_design(state, req: StickerDesignRequest, batch: str) -> tuple[str, str]:
    known = {str(b.get("batch_code") or "") for b in (state.model.config_json or {}).get("batches", [])}
    if batch not in known:
        raise HTTPException(status_code=422, detail="存在不属于当前机型的出厂批次")
    svg = render_model_sticker_svg(
        state.model, state.merchant, batch_code=batch, size_preset=req.size,
        lang=req.lang, tagline=req.tagline, show_batch=True, entry_code=state.entry.token_key,
        channel=state.entry.channel_limit,
    )
    fingerprint = hashlib.sha256(svg.encode("utf-8")).hexdigest()
    return svg, f"sticker:{fingerprint[:40]}"


async def _sticker_checks(db, state, req, batches):
    """状态预检和批印用同一套版本、版式与复核判断。每次仅查一次本版记录。"""
    entry = state.entry.token_key
    history = await sample_scan.history_by_scope(db, state.model, state.publication, entry=entry)
    reports = {}
    for batch in dict.fromkeys(batches):
        svg, case = _sticker_design(state, req, batch)
        report = sample_scan.status(history.get((entry, batch), []))
        same = report["case"] == case and report["lang"] == req.lang
        reports[batch] = (svg, report, same)
    return reports


@router.post("/merchant/products/{product_id}/stickers/status")
async def current_sample_status(
    product_id: str, req: SampleStatusRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth), db: AsyncSession = Depends(get_db),
):
    state = await _current_sticker_state(db, auth[1], product_id, req)
    batches = req.batch_codes or [req.batch_code]
    if req.batch_code not in batches:
        raise HTTPException(422, "本批次不在印刷范围内")
    reports = await _sticker_checks(db, state, req, batches)
    _, report, same_design = reports[req.batch_code]
    pending = [batch for batch, (_, row, same) in reports.items() if not same or not row["printable"]]
    return {"status": report["status"] if same_design else "missing", "pending_batches": pending,
            "printable": not pending,
            "review": report["review"], "reason": report["reason"],
            "same_design": same_design, "size": report["size"], "lang": report["lang"],
            "publication_id": req.publication_id, "batch_code": req.batch_code}


@router.post("/merchant/products/{product_id}/stickers/sample-check")
async def record_current_sample_sticker(
    product_id: str,
    req: SampleStickerRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user, merchant = auth
    # 串行化同款的开始、退回与核准，旧回执不能跨次复用。
    await sample_scan.lock_product(db, product_id, merchant.id)
    state = await _current_sticker_state(db, merchant, product_id, req)
    _, case = _sticker_design(state, req, req.batch_code)
    history = await sample_scan.records(db, state, req.batch_code)
    report = sample_scan.status(history)
    previous = next((x for x in history if x.request_key == req.request_key.strip()), None)
    if previous and (previous != history[0] or previous.executor_kind != "sample_sticker" or previous.actor_id != user.id):
        raise HTTPException(409, "该验样请求已被后续记录取代，请刷新核对")
    if req.result == "pass":
        pending = next((x for x in history if x.check_id == previous.observed.get("pending")), None) if previous else (history[0] if history else None)
        if (not pending or pending.case_key != case or not req.receipt
                or pending.observed.get("lang") != req.lang
                or pending.observed.get("review_ref") != report["review_ref"]
                or not hmac.compare_digest(req.receipt.upper(), sample_scan.receipt(pending))):
            raise HTTPException(409, "请重新开始验样，用手机扫本版、本批次样贴并输入有效复核码")
    return await release_svc.record_release_check(
        db, merchant_id=merchant.id, product_id=product_id, snapshot_id=state.snapshot.snapshot_id,
        actor_id=user.id, request_key=req.request_key, manifest_digest=state.snapshot.manifest_digest,
        audience_key="*", case_key=case, executor_kind="sample_sticker", verified_design=True,
        result="blocked" if req.result == "start" else req.result,
        observed={"publication_id": state.publication.event_id, "entry_code": state.entry.token_key,
                  "batch_code": req.batch_code, "basis": "entry_scan_v2",
                  "size": req.size, "lang": req.lang, "review_ref": report["review_ref"],
                  "pending": pending.check_id if req.result == "pass" else None},
    )


@router.post("/merchant/products/{product_id}/stickers/bulk")
async def download_current_sticker_batch(
    product_id: str,
    req: BulkStickerRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> Response:
    _, merchant = auth
    await sample_scan.lock_product(db, product_id, merchant.id)
    state = await _current_sticker_state(db, merchant, product_id, req)
    batch_codes = list(dict.fromkeys(req.batch_codes))
    designs = await _sticker_checks(db, state, req, batch_codes)
    pending = []
    for batch, (_, report, same) in designs.items():
        if report["review"] in ("flagged", "ready"):
            raise HTTPException(409, f"批次 {batch} 尚有样贴异常，请先由厂家重新验样并完成平台复核")
        if not same or not report["printable"]:
            pending.append(batch)
    if pending:
        raise HTTPException(status_code=409, detail=f"请先试扫当前版样贴并确认通过：{'、'.join(pending)}")
    archive = BytesIO()
    with ZipFile(archive, "w", ZIP_DEFLATED) as zip_file:
        for index, (batch, (svg, _, _)) in enumerate(designs.items(), start=1):
            safe_batch = quote(batch, safe="-_")
            zip_file.writestr(f"{index:03d}-{safe_batch}-{req.size}.svg", svg)
    return Response(archive.getvalue(), media_type="application/zip", headers={
        "Cache-Control": "private, no-store", "Content-Disposition": 'attachment; filename="sticker-batch.zip"',
    })


@router.post("/merchant/login")
async def api_v1_merchant_login(
    req: MerchantLoginRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await merchant_login(req, db)


@router.get("/merchant/products/{product_id}/guides/{guide_id}/preview")
async def api_v1_merchant_preview_guide(
    product_id: str,
    guide_id: str,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> Response:
    import json as _json
    from app.api.h5_routes import _sanitize_cross_border_config

    _user, merchant = auth
    pm = (
        await db.execute(
            select(ProductModel).where(
                ProductModel.id == product_id,
                ProductModel.merchant_id == merchant.id,
            )
        )
    ).scalar_one_or_none()
    if not pm:
        raise HTTPException(status_code=404, detail="机型不存在或无权访问")

    cfg = _sanitize_cross_border_config(pm.config_json or {}, merchant, preview=True)
    target = next(
        (
            b
            for b in cfg.get("batches", [])
            if (b.get("guide_id") or f"guide_{pm.id}_{b.get('batch_code', 'std')}") == guide_id
        ),
        None,
    )
    if not target:
        raise HTTPException(status_code=404, detail="未找到该硬件批次")

    cfg["batches"] = [target]
    payload = {
        "id": pm.id,
        "merchant_id": merchant.id,
        "merchant_name": merchant.name,
        "code": pm.code,
        "currency": cfg.get("currency") or merchant.currency,
        "cross_border_mode": cfg.get("channel_compliance_profile") == "AMAZON_PURE_SUPPORT",
        "preview": True,
        "guide_id": guide_id,
        "config": cfg,
    }
    return Response(
        content=_json.dumps(payload, ensure_ascii=False),
        media_type="application/json",
        headers={"Cache-Control": "private, no-store"},
    )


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


class SupportContactUpdateRequest(BaseModel):
    model_config = {"extra": "forbid"}
    expected_contact_version: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    label: str = Field(default="", max_length=60)
    phone: str = Field(default="", max_length=40)
    email: str = Field(default="", max_length=120)
    service_hours: str = Field(default="", max_length=80)
    note: str = Field(default="", max_length=200)


@router.patch("/merchant/products/{product_id}/support-contact")
async def api_v1_merchant_update_support_contact(
    product_id: str,
    req: SupportContactUpdateRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """仅更新联络字段，发布指南和申领政策仍由单独的核准流程维护。"""
    from app.services.official_state_svc import _default_channel_for_model, resolve_safe_support_contact
    from app.services.support_contact import contact_info, safe_contact

    _user, merchant = auth
    pm = await db.scalar(
        select(ProductModel).where(ProductModel.id == product_id, ProductModel.merchant_id == merchant.id)
        .with_for_update()
    )
    if pm is None:
        raise HTTPException(status_code=404, detail="找不到本企业该产品")
    channel = _default_channel_for_model(pm, merchant)
    cleaned = safe_contact(req.model_dump(), channel, writing=True)
    cfg = dict(pm.config_json or {})
    previous = contact_info(cfg, channel)
    if req.expected_contact_version is not None and req.expected_contact_version != previous["contact_version"]:
        raise HTTPException(409, "服务联系方式已更新，请重新读取并核对后再保存")
    cfg["emergency_contact"] = cleaned
    result = await db.execute(
        update(ProductModel).where(
            ProductModel.id == product_id, ProductModel.merchant_id == merchant.id,
            ProductModel.row_revision == pm.row_revision,
        ).values(config_json=cfg, row_revision=ProductModel.row_revision + 1)
    )
    if result.rowcount != 1:
        raise HTTPException(409, "产品已更新，请重新读取后再保存")
    await db.commit()
    await db.refresh(pm)
    return {
        "product_id": pm.id,
        "emergency_contact": cleaned,
        **contact_info(pm.config_json or {}, channel),
        "support_contact": resolve_safe_support_contact(pm, merchant, channel=channel, suspended=False),
    }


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


MATERIALS = "/merchant/products/{product_id}/guides/{guide_id}/materials"
MaterialId = Annotated[str, PathParam(pattern=r"^[a-f0-9]{64}$", max_length=64)]


async def material_directory(
    product_id: str,
    guide_id: str,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> Path:
    return await guide_materials.owned_batch_directory(db, auth[1].id, product_id, guide_id)


@router.get(MATERIALS)
async def list_guide_materials(root: Path = Depends(material_directory)) -> list[dict]:
    return await asyncio.to_thread(guide_materials.list_materials, root)


@router.post(MATERIALS + "/{category}")
async def upload_guide_material(
    category: guide_materials.Category,
    file: UploadFile = File(...),
    root: Path = Depends(material_directory),
) -> dict:
    ext = Path(file.filename or "").suffix.lower()
    if ext in guide_materials.IMAGE_FORMATS:
        cap = 10 * 1024 * 1024
    elif ext in source_inbox_svc.VIDEO_EXTENSIONS:
        cap = 15 * 1024 * 1024
    else:
        cap = 30 * 1024 * 1024
    raw = await _read_upload_capped(file, cap, status_code=413)
    return await asyncio.to_thread(guide_materials.save_material, root, category, file.filename or "", raw)


@router.get(MATERIALS + "/{category}/{material_id}")
async def download_guide_material(
    category: guide_materials.Category,
    material_id: MaterialId,
    root: Path = Depends(material_directory),
) -> Response:
    info, raw = await asyncio.to_thread(guide_materials.read_material, root / category / material_id)
    return Response(raw, media_type=info["media_type"], headers={
        "Cache-Control": "private, no-store",
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(info['name'], safe='')}",
        "Content-Security-Policy": "default-src 'none'; sandbox",
        "X-Content-Type-Options": "nosniff",
    })


@router.post(MATERIALS + "/{category}/{material_id}/import")
async def import_legacy_guide_material(
    product_id: str,
    guide_id: str,
    category: guide_materials.Category,
    material_id: MaterialId,
    root: Path = Depends(material_directory),
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user, merchant = auth
    info, raw = await asyncio.to_thread(guide_materials.read_material, root / category / material_id)
    return await source_inbox_svc.ingest_private_source(
        db, merchant_id=merchant.id, uploaded_by=user.id,
        receipt_key=f"legacy:{guide_id}:{category}:{material_id}",
        filename=info["name"], raw_bytes=raw, origin="migration",
        product_id=product_id, purpose_tags=[category],
    )


@router.delete(MATERIALS + "/{category}/{material_id}")
async def delete_guide_material(
    category: guide_materials.Category,
    material_id: MaterialId,
    root: Path = Depends(material_directory),
) -> dict:
    await asyncio.to_thread(guide_materials.remove_materials, root / category / material_id)
    return {"deleted": True}


# =============================================================================
# E1 Standard Private Source Inbox (T07/T08) & Permanent Entries (T06)
# =============================================================================


class SourceBindingRequest(BaseModel):
    version_no: int = Field(..., ge=1)
    request_key: str = Field(..., min_length=1, max_length=128)
    decision: source_inbox_svc.BindingDecision = "grant"
    binding_id: str | None = Field(default=None, max_length=64)
    expected_grant_rev: int | None = Field(default=None, ge=1)
    product_id: str | None = Field(default=None, max_length=64)
    context_key: str | None = Field(default=None, max_length=64)
    purpose_tags: list[str] | None = None
    redaction_state: str | None = None
    ai_allowed: bool = False
    rights: list[str] | None = None
    allowed_channels: list[str] | None = None
    allowed_locales: list[str] | None = None
    permitted_ranges: dict | list | None = None
    allowed_run_id: str | None = None
    valid_from: str | None = None
    valid_until: str | None = None
    reason: str | None = Field(default=None, max_length=500)


@router.post("/merchant/sources")
async def api_v1_merchant_upload_source(
    receipt_key: str = Form(..., min_length=1, max_length=128),
    file: UploadFile | None = File(default=None),
    pasted_text: str | None = Form(default=None),
    pasted_name: str | None = Form(default=None),
    product_id: str | None = Form(default=None),
    source_id: str | None = Form(default=None),
    expected_version_no: int | None = Form(default=None),
    purpose_tags: str | None = Form(default=None),
    redaction_state: str = Form(default="not_applicable"),
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    user, merchant = auth
    tags = [t.strip() for t in (purpose_tags or "").split(",") if t.strip()]
    if file is not None:
        filename = file.filename or "source.bin"
        cap = source_inbox_svc.max_bytes_for_filename(filename)
        raw = await _read_upload_capped(file, cap, status_code=413)
        origin: Any = "upload"
    elif pasted_text is not None and pasted_text.strip():
        safe_title = (pasted_name or "note").strip()[:100]
        filename = safe_title if safe_title.lower().endswith(".txt") else f"{safe_title}.txt"
        raw = pasted_text.encode("utf-8")
        if len(raw) > source_inbox_svc.max_bytes_for_filename(filename):
            raise HTTPException(status_code=413, detail="粘贴文本超出上限（30MB）")
        origin = "paste"
    else:
        raise HTTPException(status_code=400, detail="请上传文件或提供粘贴文字内容")

    return await source_inbox_svc.ingest_private_source(
        db,
        merchant_id=merchant.id,
        uploaded_by=user.id,
        receipt_key=receipt_key,
        filename=filename,
        raw_bytes=raw,
        origin=origin,
        product_id=product_id,
        source_id=source_id,
        expected_version_no=expected_version_no,
        purpose_tags=tags,
        redaction_state=redaction_state,
    )


@router.get("/merchant/sources")
async def api_v1_merchant_list_sources(
    product_id: str | None = Query(default=None),
    unfiled: int = Query(default=0),
    purpose_tag: str | None = Query(default=None),
    include_unfiled: bool = Query(default=False),
    limit: int | None = Query(default=None, ge=1, le=100),
    before: str | None = Query(default=None, min_length=1, max_length=64),
    version_id: list[str] | None = Query(default=None, max_length=16),
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    items = await source_inbox_svc.list_merchant_sources(
        db,
        merchant_id=merchant.id,
        product_id=product_id,
        unfiled_only=bool(unfiled == 1),
        purpose_tag=purpose_tag,
        include_unfiled=include_unfiled,
        limit=limit + 1 if limit else None, before=before, version_ids=version_id,
    )
    if limit:
        return {"items": items[:limit], "next": items[limit-1]["source_version_id"] if len(items) > limit else None}
    return {"items": items}


@router.get("/merchant/sources/receipts/{receipt_key}")
async def api_v1_merchant_get_source_receipt(
    receipt_key: str,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await source_inbox_svc.get_source_receipt(db, merchant_id=merchant.id, receipt_key=receipt_key)


@router.post("/merchant/sources/{source_id}/bindings")
async def api_v1_merchant_bind_source(
    source_id: str,
    req: SourceBindingRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    user, merchant = auth
    return await source_inbox_svc.create_or_update_binding(
        db,
        merchant_id=merchant.id,
        grantor_account=user.id,
        source_id=source_id,
        version_no=req.version_no,
        request_key=req.request_key,
        decision=req.decision,
        binding_id=req.binding_id,
        expected_grant_rev=req.expected_grant_rev,
        product_id=req.product_id,
        context_key=req.context_key,
        purpose_tags=req.purpose_tags,
        redaction_state=req.redaction_state,
        ai_allowed=req.ai_allowed,
        rights=req.rights,
        allowed_channels=req.allowed_channels,
        allowed_locales=req.allowed_locales,
        permitted_ranges=req.permitted_ranges,
        allowed_run_id=req.allowed_run_id,
        valid_from=req.valid_from,
        valid_until=req.valid_until,
        reason=req.reason,
    )


@router.get("/merchant/sources/{source_version_id}/download")
async def api_v1_merchant_download_source(
    source_version_id: str,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> Response:
    _user, merchant = auth
    sv, raw = await source_inbox_svc.read_private_source_bytes(
        db,
        merchant_id=merchant.id,
        source_version_id=source_version_id,
    )
    return Response(
        raw,
        media_type=sv.mime,
        headers={
            "Cache-Control": "private, no-store",
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(sv.original_name, safe='')}",
            "Content-Security-Policy": "default-src 'none'; sandbox",
            "X-Content-Type-Options": "nosniff",
        },
    )


class CreateProductEntryRequest(BaseModel):
    token_key: str = Field(..., min_length=1, max_length=96)
    channel_limit: str | None = Field(default=None, max_length=32)
    kind: Literal["channel_entry"] = "channel_entry"
    expected_event_id: str | None = Field(default=None, min_length=1, max_length=96)


@router.get("/merchant/entries")
async def api_v1_merchant_list_entries(
    product_id: str | None = Query(default=None),
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    items = await source_inbox_svc.list_merchant_entries(db, merchant_id=merchant.id, product_id=product_id)
    return {"items": items}


@router.post("/merchant/products/{product_id}/entries")
async def api_v1_merchant_create_product_entry(
    product_id: str,
    req: CreateProductEntryRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await source_inbox_svc.create_product_entry(
        db,
        merchant_id=merchant.id,
        product_id=product_id,
        token_key=req.token_key,
        channel_limit=req.channel_limit,
        kind=req.kind,
        expected_event_id=req.expected_event_id,
    )


# =============================================================================
# E2 Private Knowledge Archive (T10-T14): Work, Changes, Impact & Decisions
# =============================================================================


class ProductChangesRequest(BaseModel):
    request_key: str = Field(..., min_length=1, max_length=128)
    operations: list[dict[str, Any]] = Field(..., min_length=1)
    reason: str | None = Field(default=None, max_length=500)


class ProductDecisionsRequest(BaseModel):
    request_key: str = Field(..., min_length=1, max_length=128)
    decisions: list[dict[str, Any]] = Field(..., min_length=1)


@router.get("/merchant/products/{product_id}/work")
async def api_v1_merchant_get_product_work(
    product_id: str,
    item_kind: str | None = Query(default=None),
    item_id: str | None = Query(default=None),
    include_archived: int = Query(default=0),
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await knowledge_studio_svc.get_product_work(
        db,
        merchant_id=merchant.id,
        product_id=product_id,
        item_kind=item_kind,
        item_id=item_id,
        include_archived=bool(include_archived == 1),
    )


@router.post("/merchant/products/{product_id}/changes")
async def api_v1_merchant_apply_product_changes(
    product_id: str,
    req: ProductChangesRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    user, merchant = auth
    return await knowledge_studio_svc.apply_product_changes(
        db,
        merchant_id=merchant.id,
        product_id=product_id,
        actor_id=user.id,
        request_key=req.request_key,
        operations=req.operations,
        reason=req.reason,
    )


@router.get("/merchant/products/{product_id}/impact")
async def api_v1_merchant_get_product_impact(
    product_id: str,
    item_id: str | None = Query(default=None),
    rev: int | None = Query(default=None),
    binding_id: str | None = Query(default=None),
    grant_rev: int | None = Query(default=None),
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await knowledge_studio_svc.compute_impact(
        db,
        merchant_id=merchant.id,
        product_id=product_id,
        item_id=item_id,
        rev=rev,
        binding_id=binding_id,
        grant_rev=grant_rev,
    )


@router.post("/merchant/products/{product_id}/decisions")
async def api_v1_merchant_record_decisions(
    product_id: str,
    req: ProductDecisionsRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    user, merchant = auth
    return await knowledge_studio_svc.record_review_decisions(
        db,
        merchant_id=merchant.id,
        product_id=product_id,
        actor_id=user.id,
        request_key=req.request_key,
        decisions=req.decisions,
    )


@router.get("/merchant/products/{product_id}/tasks/{task_id}/preview")
async def api_v1_merchant_preview_private_task(
    product_id: str,
    task_id: str,
    response: Response,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    response.headers["Cache-Control"] = "private, no-store"
    return await knowledge_studio_svc.build_private_task_preview(
        db,
        merchant_id=merchant.id,
        product_id=product_id,
        task_id=task_id,
    )


# =============================================================================
# E3 Frozen Candidates, Checks, Atomic Publish & Suspend (T15-T18)
# =============================================================================


class CreateCandidateRequest(BaseModel):
    request_key: str = Field(..., min_length=1, max_length=128)
    base_event_id: str | None = Field(default=None, max_length=64)
    selected_items: list[dict[str, Any]] = Field(default_factory=list)
    audience_keys: list[str] | None = None
    retain_from_base: bool = True
    remove_items: list[dict[str, str]] | None = None


class RecordCheckRequest(BaseModel):
    request_key: str = Field(..., min_length=1, max_length=128)
    manifest_digest: str = Field(..., min_length=1, max_length=64)
    audience_key: str = Field(..., min_length=1, max_length=128)
    case_key: str = Field(..., min_length=1, max_length=96)
    executor_kind: str = Field(..., min_length=1, max_length=24)
    result: str = Field(..., min_length=1, max_length=16)
    trial_session_id: str | None = Field(default=None, max_length=64)
    observed: dict[str, Any] | None = None


class StartTrialSessionRequest(BaseModel):
    request_key: str = Field(..., min_length=1, max_length=128)
    manifest_digest: str = Field(..., min_length=1, max_length=64)
    audience_key: str = Field(..., min_length=1, max_length=128)
    case_key: str = Field(..., min_length=1, max_length=96)


class TrialSessionEventRequest(BaseModel):
    event_type: str = Field(..., min_length=1, max_length=48)
    payload: dict[str, Any] | None = None


class PublishCandidateRequest(BaseModel):
    request_key: str = Field(..., min_length=1, max_length=128)
    snapshot_id: str = Field(..., min_length=1, max_length=64)
    manifest_digest: str = Field(..., min_length=1, max_length=64)
    base_event_id: str | None = Field(default=None, max_length=64)
    authorized_name: str = Field(..., max_length=128)
    authorization_ref: str = Field(default="", max_length=256)
    statement_version: str = Field(default="v1.0", max_length=64)
    agreed: bool = False


class SuspendProductRequest(BaseModel):
    request_key: str = Field(..., min_length=1, max_length=128)
    expected_event_id: str | None = Field(default=None, max_length=64)
    reason: str = Field(..., min_length=1, max_length=500)


class RestorePublicationRequest(BaseModel):
    request_key: str = Field(..., min_length=1, max_length=128)
    event_id: str = Field(..., min_length=1, max_length=64)


@router.get("/merchant/products/{product_id}/candidates")
async def api_v1_merchant_list_candidates(
    product_id: str,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    items = await release_svc.list_candidates(db, merchant_id=merchant.id, product_id=product_id)
    return {"items": items}


@router.post("/merchant/products/{product_id}/candidates")
async def api_v1_merchant_create_candidate(
    product_id: str,
    req: CreateCandidateRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    user, merchant = auth
    return await release_svc.create_candidate_snapshot(
        db,
        merchant_id=merchant.id,
        product_id=product_id,
        actor_id=user.id,
        request_key=req.request_key,
        base_event_id=req.base_event_id,
        selected_items=req.selected_items,
        audience_keys=req.audience_keys,
        retain_from_base=req.retain_from_base,
        remove_items=req.remove_items,
    )


@router.get("/merchant/products/{product_id}/candidates/{snapshot_id}/preview")
async def api_v1_merchant_preview_candidate(
    product_id: str,
    snapshot_id: str,
    response: Response,
    compact: bool = Query(default=False),
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    response.headers["Cache-Control"] = "private, no-store"
    return await release_svc.preview_candidate(
        db, merchant_id=merchant.id, product_id=product_id, snapshot_id=snapshot_id, compact=compact
    )


@router.get("/merchant/products/{product_id}/candidates/{snapshot_id}/media/{item_id}")
async def api_v1_merchant_preview_candidate_media(
    product_id: str,
    snapshot_id: str,
    item_id: str,
    audience_key: str | None = Query(default=None),
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> Response:
    _user, merchant = auth
    mime, raw = await release_svc.read_authorized_media_bytes(
        db,
        model_id_or_code=product_id,
        item_id=item_id,
        audience_key=audience_key,
        merchant_id_for_trial=merchant.id,
        snapshot_id_for_trial=snapshot_id,
    )
    return Response(
        content=raw,
        media_type=mime,
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


@router.post("/merchant/products/{product_id}/candidates/{snapshot_id}/trial-sessions")
async def api_v1_merchant_start_trial_session(
    product_id: str,
    snapshot_id: str,
    req: StartTrialSessionRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    user, merchant = auth
    return await release_svc.start_trial_session(
        db,
        merchant_id=merchant.id,
        product_id=product_id,
        snapshot_id=snapshot_id,
        actor_id=user.id,
        request_key=req.request_key,
        manifest_digest=req.manifest_digest,
        audience_key=req.audience_key,
        case_key=req.case_key,
    )


@router.post("/merchant/products/{product_id}/candidates/{snapshot_id}/trial-sessions/{session_id}/events")
async def api_v1_merchant_trial_session_event(
    product_id: str,
    snapshot_id: str,
    session_id: str,
    req: TrialSessionEventRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    user, merchant = auth
    return await release_svc.record_trial_session_event(
        db,
        merchant_id=merchant.id,
        product_id=product_id,
        snapshot_id=snapshot_id,
        session_id=session_id,
        actor_id=user.id,
        event_type=req.event_type,
        payload=req.payload,
    )


@router.post("/merchant/products/{product_id}/candidates/{snapshot_id}/checks")
async def api_v1_merchant_record_check(
    product_id: str,
    snapshot_id: str,
    req: RecordCheckRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    user, merchant = auth
    return await release_svc.record_release_check(
        db,
        merchant_id=merchant.id,
        product_id=product_id,
        snapshot_id=snapshot_id,
        actor_id=user.id,
        request_key=req.request_key,
        manifest_digest=req.manifest_digest,
        audience_key=req.audience_key,
        case_key=req.case_key,
        executor_kind=req.executor_kind,
        result=req.result,
        observed=req.observed,
        trial_session_id=req.trial_session_id,
    )


@router.get("/merchant/products/{product_id}/publications")
async def api_v1_merchant_list_publications(
    product_id: str,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await release_svc.list_publications(db, merchant_id=merchant.id, product_id=product_id)


@router.post("/merchant/products/{product_id}/publications")
async def api_v1_merchant_publish_candidate(
    product_id: str,
    req: PublishCandidateRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    user, merchant = auth
    return await release_svc.publish_candidate(
        db,
        merchant_id=merchant.id,
        product_id=product_id,
        operator_id=user.id,
        request_key=req.request_key,
        snapshot_id=req.snapshot_id,
        manifest_digest=req.manifest_digest,
        base_event_id=req.base_event_id,
        authorized_name=req.authorized_name,
        authorization_ref=req.authorization_ref,
        statement_version=req.statement_version,
        agreed=req.agreed,
    )


@router.get("/merchant/products/{product_id}/publications/receipts/{request_key}")
async def api_v1_merchant_get_publication_receipt(
    product_id: str,
    request_key: str,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await release_svc.get_publication_receipt(
        db, merchant_id=merchant.id, product_id=product_id, request_key=request_key
    )


@router.post("/merchant/products/{product_id}/suspensions")
async def api_v1_merchant_suspend_product(
    product_id: str,
    req: SuspendProductRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    user, merchant = auth
    return await release_svc.suspend_product(
        db,
        merchant_id=merchant.id,
        product_id=product_id,
        operator_id=user.id,
        request_key=req.request_key,
        expected_event_id=req.expected_event_id,
        reason=req.reason,
    )


@router.post("/merchant/products/{product_id}/restorations")
async def api_v1_merchant_restore_publication(
    product_id: str,
    req: RestorePublicationRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    user, merchant = auth
    return await release_svc.restore_publication_to_draft(
        db,
        merchant_id=merchant.id,
        product_id=product_id,
        actor_id=user.id,
        event_id=req.event_id,
        request_key=req.request_key,
    )


# =============================================================================
# E5 Segmented AI Extraction & Single-Question Coach (T09)
# =============================================================================


class CreateExtractionRequest(BaseModel):
    binding_id: str = Field(..., min_length=1, max_length=64)
    run_id: str | None = Field(default=None, max_length=64)
    mode: str = Field(default="offline_rule", max_length=24)
    chunk_size: int = Field(default=12000, ge=500, le=20000)
    overlap: int = Field(default=200, ge=0, le=1000)
    max_requests: int = Field(default=10, ge=1, le=100)
    process_first_chunk: bool = False


class ContinueExtractionRequest(BaseModel):
    max_chunks: int = Field(default=1, ge=1, le=20)
    max_requests: int | None = Field(default=None, ge=1, le=100)
    chunk_key: str | None = Field(default=None, max_length=64)


class AdoptExtractionRequest(BaseModel):
    product_id: str = Field(..., min_length=1, max_length=64)
    request_key: str = Field(..., min_length=1, max_length=128)
    candidate_ids: list[str] = Field(..., min_length=1)
    expected_revs: dict[str, int] | None = None
    reason: str | None = Field(default=None, max_length=500)


@router.get("/merchant/extractions")
async def api_v1_merchant_list_extractions(
    product_id: str | None = Query(default=None),
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    items = await extraction_svc.list_extraction_runs(
        db, merchant_id=merchant.id, product_id=product_id
    )
    return {"items": items}


@router.post("/merchant/extractions")
async def api_v1_merchant_create_extraction(
    req: CreateExtractionRequest,
    request: Request,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    user, merchant = auth
    return await extraction_svc.create_extraction_run(
        db,
        merchant_id=merchant.id,
        actor_id=user.id,
        binding_id=req.binding_id,
        run_id=req.run_id,
        mode=req.mode,
        chunk_size=req.chunk_size,
        overlap=req.overlap,
        max_requests=req.max_requests,
        client_ip=get_client_ip(request),
        process_first_chunk=req.process_first_chunk,
    )


@router.get("/merchant/extractions/{run_id}")
async def api_v1_merchant_get_extraction(
    run_id: str,
    response: Response,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    response.headers["Cache-Control"] = "private, no-store"
    return await extraction_svc.get_extraction_run(
        db, merchant_id=merchant.id, run_id=run_id
    )


@router.post("/merchant/extractions/{run_id}/continue")
async def api_v1_merchant_continue_extraction(
    run_id: str,
    req: ContinueExtractionRequest,
    request: Request,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    _user, merchant = auth
    return await extraction_svc.continue_extraction_run(
        db,
        merchant_id=merchant.id,
        run_id=run_id,
        max_chunks=req.max_chunks,
        max_requests=req.max_requests,
        client_ip=get_client_ip(request),
        chunk_key=req.chunk_key,
    )


class CoachAnswerRequest(BaseModel):
    question_key: str = Field(..., min_length=1, max_length=512)
    option_key: str = Field(..., min_length=1, max_length=128)


@router.post("/merchant/extractions/{run_id}/answers")
async def api_v1_merchant_answer_extraction(
    run_id: str,
    req: CoachAnswerRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await extraction_svc.answer_coach_question(
        db, merchant_id=auth[1].id, run_id=run_id, question_key=req.question_key, option_key=req.option_key
    )


@router.post("/merchant/extractions/{run_id}/adopt")
async def api_v1_merchant_adopt_extraction(
    run_id: str,
    req: AdoptExtractionRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    user, merchant = auth
    return await extraction_svc.adopt_extraction_candidates(
        db,
        merchant_id=merchant.id,
        actor_id=user.id,
        run_id=run_id,
        product_id=req.product_id,
        request_key=req.request_key,
        candidate_ids=req.candidate_ids,
        expected_revs=req.expected_revs,
        reason=req.reason,
    )


@router.post("/merchant/media/upload")
async def api_v1_merchant_upload_media(
    file: UploadFile = File(...),
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
) -> dict[str, str]:
    _user, merchant = auth
    raw = await _read_upload_capped(file, 10 * 1024 * 1024, status_code=400)
    return await asyncio.to_thread(upload_merchant_media, merchant_id=merchant.id, raw_bytes=raw)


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
) -> ProductModel | None:
    if not product_id or not product_id.strip():
        return
    needle = product_id.strip()
    res = await db.execute(select(ProductModel).where(ProductModel.id == needle))
    model = res.scalar_one_or_none()
    if not model:
        raise HTTPException(status_code=404, detail=f"机型 '{needle}' 不存在")
    if model.merchant_id != merchant_id:
        raise HTTPException(status_code=403, detail="无权操作其他厂家的机型配置")
    return model


@router.post("/merchant/ai/parse-manual", response_model=AiManualParseResponse)
async def api_v1_merchant_ai_parse_manual(
    req: AiManualParseRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_owner_auth),
    db: AsyncSession = Depends(get_db),
) -> AiManualParseResponse:
    _user, merchant = auth
    product = await _assert_product_belongs_to_merchant(db, merchant_id=merchant.id, product_id=req.product_id)
    if product and product.code != req.model_code.strip():
        raise HTTPException(409, "当前产品与待整理的完整型号不同，请核对后重新选择")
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
