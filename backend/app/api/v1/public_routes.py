from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import decode_token
from app.models.db_models import Product, QrChannel, Tenant
from app.schemas.guide import (
    ChannelComplianceProfile,
    LangCode,
    ResolveProductResponse,
    StepAskRequest,
    StepAskResponse,
    StepInspectResponse,
    TelemetryBatchRequest,
    VoucherIssueRequest,
    VoucherIssueResponse,
)
from app.services.ask_svc import answer_step_question
from app.services.resolve_svc import BOT_UA_PATTERN, record_telemetry_batch, resolve_product
from app.services.sticker_svc import generate_sticker_svg_db
from app.services.vision_svc import inspect_step_photo
from app.services.voucher_svc import issue_voucher

router = APIRouter()


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "127.0.0.1"


def _require_buyer_session(authorization: str | None) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing buyer session token")
    token = authorization.split(" ", 1)[1].strip()
    try:
        claims = decode_token(token)
        if claims.get("typ") not in (None, "buyer"):
            raise ValueError("Invalid token type")
        return claims
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Session token expired or invalid") from exc


@router.get("/healthz")
def healthz() -> dict:
    return {
        "status": "ok",
        "stage": "commercial-v5.2",
        "database": "sqlite+aiosqlite" if "sqlite" in settings.database_url else "postgresql",
        "live_ai_configured": bool(settings.dashscope_api_key.strip() or settings.gemini_api_key.strip()),
    }


@router.get("/g/{short_code}")
def short_entry_redirect(short_code: str, request: Request, user_agent: str | None = Header(default=None)):
    """Pure 302 entry-domain redirect -> render frontend separation."""
    if user_agent and BOT_UA_PATTERN.search(user_agent):
        return HTMLResponse(
            f"<html><head><title>Support Guide {short_code}</title></head><body>Technical Product Guide</body></html>"
        )
    target = f"{settings.public_base_url.rstrip('/')}/s/{short_code}"
    if request.url.query:
        target = f"{target}?{request.url.query}"
    return RedirectResponse(url=target, status_code=302)


@router.get("/api/v1/demo/catalog")
async def api_demo_catalog(db: AsyncSession = Depends(get_db)) -> dict:
    ch_res = await db.execute(select(QrChannel))
    channels = list(ch_res.scalars().all())
    p_res = await db.execute(select(Product))
    products = {p.id: p for p in p_res.scalars().all()}
    t_res = await db.execute(select(Tenant))
    tenants = {t.id: t for t in t_res.scalars().all()}

    items = []
    for ch in channels:
        prod = products.get(ch.product_id)
        ten = tenants.get(ch.tenant_id)
        if not prod or not ten:
            continue
        items.append(
            {
                "short_code": ch.short_code,
                "model_code": prod.model_code,
                "name_i18n": prod.name_i18n,
                "brand_name_i18n": prod.brand_name_i18n,
                "region_profile": ten.region_profile,
                "compliance_profile": ch.channel_compliance_profile,
                "login_account": ten.login_account,
                "currency": prod.currency,
                "unit_return_loss": float(prod.unit_return_loss),
            }
        )
    return {"items": items}


@router.get("/api/v1/resolve/{short_code}", response_model=ResolveProductResponse)
async def api_resolve_product(
    short_code: str,
    request: Request,
    response: Response,
    lang: LangCode | None = Query(default=None),
    compliance: ChannelComplianceProfile | None = Query(default=None),
    preview: int = Query(default=0),
    accept_language: str | None = Header(default=None),
    x_ak_did: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> ResolveProductResponse:
    existing_cookie = request.cookies.get("ak_did")
    payload, signed_did = await resolve_product(
        db,
        short_code=short_code,
        requested_lang=lang,
        accept_language=accept_language,
        compliance_override=compliance,
        existing_did_cookie=existing_cookie,
        existing_did_header=x_ak_did,
        preview=preview,
        client_ip=_client_ip(request),
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-AK-DID"] = signed_did
    response.set_cookie(
        key="ak_did",
        value=signed_did,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 30,
    )
    return payload


@router.post("/api/v1/step/ask", response_model=StepAskResponse)
async def api_step_ask(
    req: StepAskRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> StepAskResponse:
    claims = _require_buyer_session(authorization)
    return await answer_step_question(
        db,
        session_claims=claims,
        step_id=req.step_id,
        question=req.question,
        lang=req.lang,
        client_ip=_client_ip(request),
    )


@router.post("/api/v1/step/inspect", response_model=StepInspectResponse)
async def api_step_inspect(
    request: Request,
    step_id: str = Form(...),
    lang: LangCode = Form("zh"),
    spare_sku_hint: str | None = Form(default=None),
    simulate: str | None = Form(default=None),
    file: UploadFile = File(...),
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> StepInspectResponse:
    claims = _require_buyer_session(authorization)
    raw = await file.read()
    return await inspect_step_photo(
        db,
        session_claims=claims,
        step_id=step_id,
        raw_bytes=raw,
        lang=lang,
        spare_sku_hint=spare_sku_hint,
        simulate=simulate,
        client_ip=_client_ip(request),
    )


@router.post("/api/v1/voucher/issue", response_model=VoucherIssueResponse)
async def api_issue_voucher(
    req: VoucherIssueRequest,
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> VoucherIssueResponse:
    claims = _require_buyer_session(authorization)
    return await issue_voucher(db, session_claims=claims, req=req)


@router.get("/api/v1/sticker/{short_code}.svg")
async def api_get_sticker_svg(
    short_code: str,
    size: str = Query(default="50x30", pattern="^(50x30|60x40)$"),
    lang: LangCode | None = Query(default=None),
    compliance: ChannelComplianceProfile | None = Query(default=None),
    download: int = Query(default=0),
    db: AsyncSession = Depends(get_db),
) -> Response:
    svg_text = await generate_sticker_svg_db(
        db,
        short_code=short_code,
        size_preset=size,
        lang=lang,
        compliance_override=compliance,
    )
    headers = {"Cache-Control": "no-store"}
    if download == 1:
        headers["Content-Disposition"] = f'attachment; filename="sticker-{short_code}-{size}.svg"'
    return Response(content=svg_text, media_type="image/svg+xml", headers=headers)


@router.post("/api/v1/events/batch")
async def api_telemetry_batch(
    req: TelemetryBatchRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
    claims = _require_buyer_session(authorization)
    accepted = await record_telemetry_batch(
        db,
        claims=claims,
        events=[ev.model_dump() for ev in req.events],
        client_ip=_client_ip(request),
    )
    return JSONResponse({"accepted": accepted})
