from __future__ import annotations

from collections import Counter
import csv
from datetime import datetime, timedelta, timezone
import hmac
import io
from typing import Any, Literal

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Query, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import (
    decode_token,
    hash_password,
    issue_merchant_token,
    password_hash_fingerprint,
    verify_password,
)
from app.models.db_models import ClaimTicket, Merchant, MerchantUser, ProductModel, TelemetryEvent
from app.schemas.api_schemas import (
    CsLeaderboardItem,
    DashboardFunnelDTO,
    MerchantClaimDTO,
    MerchantClaimOutcomePatchRequest,
    MerchantClaimRemarkPatchRequest,
    MerchantClaimsSummaryResponse,
    MerchantDashboardResponse,
    MerchantInfoDTO,
    MerchantLoginRequest,
    MerchantSettingsPatchRequest,
    MerchantUserDTO,
    MerchantVerifyClaimRequest,
    PilotMilestoneDTO,
)
from app.services.merchant_svc import (
    as_utc,
    compute_honest_period_metrics,
    get_model_unit_return_loss,
    range_start_utc,
    resolve_fault_display,
)

router = APIRouter(prefix="/api/merchant", tags=["merchant"])


def _ensure_utc_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _merchant_to_dto(m: Merchant) -> MerchantInfoDTO:
    return MerchantInfoDTO(
        id=m.id,
        name=m.name,
        unit_save_cost=float(m.unit_save_cost),
        currency=m.currency,
        cross_border_mode=bool(m.cross_border_mode),
    )


def _build_reply_scripts(
    code: str,
    model_code: str,
    part_name: str,
    cross_border: bool,
    *,
    cost_promise: str = "unknown",
) -> tuple[str, str]:
    is_free_confirmed = cost_promise == "free"
    if is_free_confirmed:
        zh = (
            f"您好！核销口令 {code}（{model_code}）已核实通过，按当前售后政策今日为您免费补寄【{part_name}】，"
            "发出后同步物流单号，装好后有问题随时联系我们！"
        )
        en = (
            f"Hello! Support code {code} ({model_code}) is verified. Under the confirmed policy, we are dispatching your replacement part "
            f"[{part_name}] free of charge today. Please reply in Order Messages if you need further help."
            if cross_border
            else f"Hello! Support code {code} ({model_code}) is verified. Under the confirmed policy, we are dispatching your replacement part "
            f"[{part_name}] free of charge today."
        )
    else:
        zh = (
            f"您好！核销口令 {code}（{model_code}）已收到，我们正在核实【{part_name}】的适用规格与当前售后政策，"
            "确认后第一时间同步处理方案。"
        )
        en = (
            f"Hello! Support code {code} ({model_code}) has been received. We are confirming compatibility and policy eligibility for [{part_name}] and will follow up shortly."
        )
    return zh, en


def _ticket_return_loss(ticket: ClaimTicket, model: ProductModel | None, merchant: Merchant) -> float:
    stored = float(ticket.return_loss_avoided or 0.0)
    if stored > 0:
        return round(stored, 2)
    return get_model_unit_return_loss(model, merchant)


def _effective_spare_cost(ticket: ClaimTicket) -> float:
    if ticket.status != "VERIFIED" or ticket.outcome == "SELF_FIXED_NO_PART":
        return 0.0
    return max(float(ticket.spare_part_cost or 0.0), 0.0)


def _ticket_net_saved(ticket: ClaimTicket, model: ProductModel | None, merchant: Merchant) -> float:
    if ticket.status != "VERIFIED" or ticket.outcome == "SELF_FIXED_NO_PART":
        return 0.0
    cost = _effective_spare_cost(ticket)
    if ticket.outcome == "STILL_RETURNED":
        # Preserves honest negative cost impact when shipped part failed to prevent return
        return round(-cost, 2)
    loss = _ticket_return_loss(ticket, model, merchant)
    return round(loss - cost, 2)


async def _fetch_dup_claim_counts(
    db: AsyncSession,
    merchant_id: str,
    tickets: list[ClaimTicket],
) -> dict[str, int]:
    fps = {t.device_fp_hash.strip() for t in tickets if t.device_fp_hash and t.device_fp_hash.strip()}
    if not fps:
        return {}
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    rows = (
        await db.execute(
            select(ClaimTicket.id, ClaimTicket.device_fp_hash, ClaimTicket.created_at).where(
                ClaimTicket.merchant_id == merchant_id,
                ClaimTicket.device_fp_hash.in_(fps),
            )
        )
    ).all()
    by_fp: dict[str, set[str]] = {}
    for tid, fp, created_at in rows:
        if not fp or created_at is None:
            continue
        if as_utc(created_at) >= cutoff:
            by_fp.setdefault(fp.strip(), set()).add(tid)

    counts: dict[str, int] = {}
    for t in tickets:
        fp = (t.device_fp_hash or "").strip()
        if not fp:
            counts[t.id] = 0
        else:
            peer_ids = by_fp.get(fp, set())
            counts[t.id] = max(len(peer_ids - {t.id}), 0)
    return counts


def _resolve_model_filter_id(models_map: dict[str, ProductModel], model_id: str | None) -> str | None:
    if not model_id or not model_id.strip():
        return None
    needle = model_id.strip()
    if needle in models_map:
        return needle
    needle_l = needle.lower()
    for pm in models_map.values():
        if pm.code.lower() == needle_l:
            return pm.id
    return "__NO_SUCH_MODEL__"


def _matches_claim_search(ticket: ClaimTicket, model: ProductModel | None, q_lower: str) -> bool:
    if not q_lower:
        return True
    cfg = (model.config_json if model else {}) or {}
    name_map = cfg.get("product_name") or {}
    fields = [
        ticket.code,
        ticket.part_name,
        ticket.model_id,
        ticket.remark or "",
        ticket.fault_trace or "",
        model.code if model else "",
        str(name_map.get("zh") or ""),
        str(name_map.get("en") or ""),
    ]
    return any(q_lower in f.lower() for f in fields if f)


def _claim_to_dto(
    ticket: ClaimTicket,
    model: ProductModel | None,
    merchant: Merchant,
    *,
    dup_claim_count: int = 0,
) -> MerchantClaimDTO:
    cfg = (model.config_json if model else {}) or {}
    model_code = model.code if model else ticket.model_id
    name_map = cfg.get("product_name") or {}
    product_name = str(name_map.get("zh") or name_map.get("en") or model_code)
    fb = ticket.financial_basis if isinstance(ticket.financial_basis, dict) else {}
    cost_promise = str(fb.get("cost_promise") or "unknown")
    script_zh, script_en = _build_reply_scripts(
        ticket.code,
        model_code,
        ticket.part_name,
        bool(merchant.cross_border_mode),
        cost_promise=cost_promise,
    )
    return MerchantClaimDTO(
        id=ticket.id,
        code=ticket.code,
        merchant_id=ticket.merchant_id,
        model_id=ticket.model_id,
        model_code=model_code,
        product_name=product_name,
        part_name=ticket.part_name,
        fault_trace=ticket.fault_trace,
        photo_url=ticket.photo_url,
        status=ticket.status,  # type: ignore[arg-type]
        outcome=(ticket.outcome or "UNVERIFIED"),  # type: ignore[arg-type]
        outcome_at=_ensure_utc_iso(ticket.outcome_at),
        publication_id=ticket.publication_id,
        audience_key=ticket.audience_key,
        part_ref=ticket.part_ref,
        bundle_ref=ticket.bundle_ref,
        policy_ref=ticket.policy_ref,
        handoff_summary=ticket.handoff_summary,
        consent_at=_ensure_utc_iso(ticket.consent_at),
        spare_part_cost=round(
            0.0 if (ticket.status == "VERIFIED" and ticket.outcome == "SELF_FIXED_NO_PART") else max(float(ticket.spare_part_cost or 0.0), 0.0),
            2,
        ),
        return_loss_avoided=_ticket_return_loss(ticket, model, merchant),
        net_saved_amount=_ticket_net_saved(ticket, model, merchant),
        device_fp_hash=ticket.device_fp_hash,
        dup_claim_count=dup_claim_count,
        remark=ticket.remark,
        ai_audit_note=ticket.ai_audit_note,
        verified_by=ticket.verified_by,
        verified_at=_ensure_utc_iso(ticket.verified_at),
        created_at=_ensure_utc_iso(ticket.created_at) or "",
        reply_script_zh=script_zh,
        reply_script_en=script_en,
    )


async def require_merchant_auth(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> tuple[MerchantUser, Merchant]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing merchant access token")
    token = authorization.split(" ", 1)[1].strip()
    try:
        claims = decode_token(token)
        if claims.get("typ") != "merchant":
            raise ValueError("Invalid token type")
        user_id = str(claims["uid"])
        merchant_id = str(claims["mid"])
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Merchant token expired or invalid") from exc

    u_res = await db.execute(
        select(MerchantUser).where(MerchantUser.id == user_id, MerchantUser.merchant_id == merchant_id)
    )
    user = u_res.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="Merchant user no longer valid")
    if not bool(getattr(user, "is_active", True)):
        raise HTTPException(status_code=401, detail="该账号已被停用，请联系工厂管理员")
    token_ph = str(claims.get("ph") or "")
    expected_ph = password_hash_fingerprint(user.password_hash)
    if not token_ph or not hmac.compare_digest(token_ph, expected_ph):
        raise HTTPException(status_code=401, detail="登录凭证已失效（密码已修改或重置），请重新登录")

    m_res = await db.execute(select(Merchant).where(Merchant.id == merchant_id))
    merchant = m_res.scalar_one_or_none()
    if not merchant:
        raise HTTPException(status_code=401, detail="Merchant tenant not found")
    return user, merchant


@router.post("/login")
async def merchant_login(
    req: MerchantLoginRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    username = (req.username or req.account or "").strip()
    if not username:
        raise HTTPException(status_code=400, detail="请输入登录账号")

    u_res = await db.execute(
        select(MerchantUser).where(func.lower(MerchantUser.username) == username.lower())
    )
    user = u_res.scalar_one_or_none()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="账号或密码错误")
    if not bool(getattr(user, "is_active", True)):
        raise HTTPException(status_code=403, detail="该账号已被停用，请联系工厂管理员重新启用")

    m_res = await db.execute(select(Merchant).where(Merchant.id == user.merchant_id))
    merchant = m_res.scalar_one()

    token = issue_merchant_token(
        user_id=user.id,
        merchant_id=merchant.id,
        username=user.username,
        role=user.role,
        password_hash=user.password_hash,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": MerchantUserDTO(id=user.id, username=user.username, role=user.role).model_dump(),  # type: ignore[arg-type]
        "merchant": _merchant_to_dto(merchant).model_dump(),
    }


class MerchantPasswordChangeRequest(BaseModel):
    old_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=1, max_length=128)


@router.post("/me/password")
async def merchant_change_my_password(
    req: MerchantPasswordChangeRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_merchant_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    user, _merchant = auth
    if not verify_password(req.old_password, user.password_hash):
        raise HTTPException(status_code=400, detail="当前原密码不正确")
    if len(req.new_password.strip()) < 6:
        raise HTTPException(status_code=400, detail="新密码长度不能少于 6 位")
    user.password_hash = hash_password(req.new_password)
    await db.commit()
    await db.refresh(user)
    new_token = issue_merchant_token(
        user_id=user.id,
        merchant_id=user.merchant_id,
        username=user.username,
        role=user.role,
        password_hash=user.password_hash,
    )
    return {"ok": True, "username": user.username, "access_token": new_token}


@router.get("/claims", response_model=list[MerchantClaimDTO])
async def merchant_list_claims(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status: str | None = Query(default=None),
    model_id: str | None = Query(default=None),
    q: str | None = Query(default=None),
    auth: tuple[MerchantUser, Merchant] = Depends(require_merchant_auth),
    db: AsyncSession = Depends(get_db),
) -> list[MerchantClaimDTO]:
    _user, merchant = auth
    models = {
        pm.id: pm
        for pm in (
            await db.execute(select(ProductModel).where(ProductModel.merchant_id == merchant.id))
        )
        .scalars()
        .all()
    }
    target_model_id = _resolve_model_filter_id(models, model_id)
    if target_model_id == "__NO_SUCH_MODEL__":
        return []

    stmt = (
        select(ClaimTicket)
        .where(ClaimTicket.merchant_id == merchant.id)
        .order_by(ClaimTicket.created_at.desc())
    )
    if status in ("PENDING", "VERIFIED"):
        stmt = stmt.where(ClaimTicket.status == status)
    elif status == "STILL_RETURNED":
        stmt = stmt.where(ClaimTicket.outcome == "STILL_RETURNED")
    if target_model_id:
        stmt = stmt.where(ClaimTicket.model_id == target_model_id)

    tickets = list((await db.execute(stmt)).scalars().all())
    q_lower = (q or "").strip().lower()
    if q_lower:
        tickets = [t for t in tickets if _matches_claim_search(t, models.get(t.model_id), q_lower)]

    paged = tickets[offset : offset + limit]
    if not paged:
        return []

    dup_counts = await _fetch_dup_claim_counts(db, merchant.id, paged)
    return [
        _claim_to_dto(t, models.get(t.model_id), merchant, dup_claim_count=dup_counts.get(t.id, 0))
        for t in paged
    ]


@router.get("/claims/summary", response_model=MerchantClaimsSummaryResponse)
async def merchant_claims_summary(
    model_id: str | None = Query(default=None),
    range: Literal["7d", "30d", "month", "all"] = Query(default="all"),
    q: str | None = Query(default=None),
    auth: tuple[MerchantUser, Merchant] = Depends(require_merchant_auth),
    db: AsyncSession = Depends(get_db),
) -> MerchantClaimsSummaryResponse:
    _user, merchant = auth
    models = {
        pm.id: pm
        for pm in (
            await db.execute(select(ProductModel).where(ProductModel.merchant_id == merchant.id))
        )
        .scalars()
        .all()
    }
    target_model_id = _resolve_model_filter_id(models, model_id)
    if target_model_id == "__NO_SUCH_MODEL__":
        return MerchantClaimsSummaryResponse(total=0, pending=0, verified=0, still_returned=0, effective_verified=0)

    stmt = select(ClaimTicket).where(ClaimTicket.merchant_id == merchant.id)
    if target_model_id:
        stmt = stmt.where(ClaimTicket.model_id == target_model_id)
    tickets = list((await db.execute(stmt)).scalars().all())

    start_dt = range_start_utc(range)
    if start_dt is not None:
        tickets = [t for t in tickets if t.created_at and as_utc(t.created_at) >= start_dt]
    q_lower = (q or "").strip().lower()
    if q_lower:
        tickets = [t for t in tickets if _matches_claim_search(t, models.get(t.model_id), q_lower)]

    pending = sum(1 for t in tickets if t.status == "PENDING")
    verified = sum(1 for t in tickets if t.status == "VERIFIED")
    still_returned = sum(1 for t in tickets if t.outcome == "STILL_RETURNED")
    intercepted_return = sum(1 for t in tickets if t.status == "VERIFIED" and t.outcome == "INTERCEPTED_RETURN")
    self_fixed_no_part = sum(1 for t in tickets if t.status == "VERIFIED" and t.outcome == "SELF_FIXED_NO_PART")
    return MerchantClaimsSummaryResponse(
        total=len(tickets),
        pending=pending,
        verified=verified,
        still_returned=still_returned,
        effective_verified=intercepted_return,
        intercepted_return=intercepted_return,
        self_fixed_no_part=self_fixed_no_part,
    )


@router.get("/claims/lookup", response_model=MerchantClaimDTO)
async def merchant_lookup_claim(
    code: str = Query(..., min_length=1),
    auth: tuple[MerchantUser, Merchant] = Depends(require_merchant_auth),
    db: AsyncSession = Depends(get_db),
) -> MerchantClaimDTO:
    _user, merchant = auth
    normalized = code.strip().upper()
    if not normalized:
        raise HTTPException(status_code=400, detail="口令不能为空")

    res = await db.execute(
        select(ClaimTicket).where(
            ClaimTicket.merchant_id == merchant.id,
            ClaimTicket.code == normalized,
        )
    )
    ticket = res.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail=f"未在本厂记录中查到口令 {normalized}")

    pm_res = await db.execute(
        select(ProductModel).where(
            ProductModel.id == ticket.model_id,
            ProductModel.merchant_id == merchant.id,
        )
    )
    model = pm_res.scalar_one_or_none()
    dup_counts = await _fetch_dup_claim_counts(db, merchant.id, [ticket])
    return _claim_to_dto(ticket, model, merchant, dup_claim_count=dup_counts.get(ticket.id, 0))


@router.post("/claims/{code}/verify")
async def merchant_verify_claim(
    code: str,
    req: MerchantVerifyClaimRequest | None = Body(default=None),
    auth: tuple[MerchantUser, Merchant] = Depends(require_merchant_auth),
    db: AsyncSession = Depends(get_db),
):
    user, merchant = auth
    normalized = code.strip().upper()
    res = await db.execute(
        select(ClaimTicket).where(
            ClaimTicket.merchant_id == merchant.id,
            ClaimTicket.code == normalized,
        )
    )
    ticket = res.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail=f"未在本厂记录中查到口令 {normalized}")

    if ticket.status == "VERIFIED":
        verified_iso = _ensure_utc_iso(ticket.verified_at)
        return JSONResponse(
            status_code=409,
            content={
                "detail": f"口令 {ticket.code} 已于 {verified_iso} 核销，请勿重复补发",
                "code": ticket.code,
                "status": ticket.status,
                "verified_by": ticket.verified_by,
                "verified_at": verified_iso,
                "remark": ticket.remark,
            },
        )

    pm_res = await db.execute(
        select(ProductModel).where(
            ProductModel.id == ticket.model_id,
            ProductModel.merchant_id == merchant.id,
        )
    )
    model = pm_res.scalar_one_or_none()

    loss_val = float(ticket.return_loss_avoided or 0.0)
    if loss_val <= 0:
        loss_val = get_model_unit_return_loss(model, merchant)

    now_utc = datetime.now(timezone.utc)
    upd_values: dict[str, Any] = {
        "status": "VERIFIED",
        "outcome": "INTERCEPTED_RETURN",
        "verified_by": user.username,
        "verified_at": now_utc,
        "outcome_at": now_utc,
        "return_loss_avoided": loss_val,
    }
    if req and req.remark is not None:
        cleaned = req.remark.strip()
        upd_values["remark"] = cleaned or None

    upd = await db.execute(
        update(ClaimTicket)
        .where(ClaimTicket.id == ticket.id, ClaimTicket.status == "PENDING")
        .values(**upd_values)
    )
    await db.commit()
    await db.refresh(ticket)
    if upd.rowcount != 1:
        verified_iso = _ensure_utc_iso(ticket.verified_at)
        return JSONResponse(
            status_code=409,
            content={
                "detail": f"口令 {ticket.code} 已于 {verified_iso} 核销，请勿重复补发",
                "code": ticket.code,
                "status": ticket.status,
                "verified_by": ticket.verified_by,
                "verified_at": verified_iso,
                "remark": ticket.remark,
            },
        )

    dup_counts = await _fetch_dup_claim_counts(db, merchant.id, [ticket])
    return _claim_to_dto(ticket, model, merchant, dup_claim_count=dup_counts.get(ticket.id, 0))


@router.patch("/claims/{code}/outcome", response_model=MerchantClaimDTO)
async def merchant_update_claim_outcome(
    code: str,
    req: MerchantClaimOutcomePatchRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_merchant_auth),
    db: AsyncSession = Depends(get_db),
) -> MerchantClaimDTO:
    user, merchant = auth
    normalized = code.strip().upper()
    res = await db.execute(
        select(ClaimTicket).where(
            ClaimTicket.merchant_id == merchant.id,
            ClaimTicket.code == normalized,
        )
    )
    ticket = res.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail=f"未在本厂记录中查到口令 {normalized}")

    ref_dt = as_utc((ticket.verified_at if ticket.status == "VERIFIED" else None) or ticket.created_at)
    if datetime.now(timezone.utc) - ref_dt > timedelta(days=7):
        raise HTTPException(status_code=400, detail="超过 7 天核销纠错窗口，账本已封账不可改判")

    pm_res = await db.execute(
        select(ProductModel).where(
            ProductModel.id == ticket.model_id,
            ProductModel.merchant_id == merchant.id,
        )
    )
    model = pm_res.scalar_one_or_none()

    if req.outcome == "UNVERIFIED":
        ticket.status = "PENDING"
        ticket.outcome = "UNVERIFIED"
        ticket.verified_by = None
        ticket.verified_at = None
        ticket.outcome_at = None
    else:
        was_pending = ticket.status != "VERIFIED"
        now_utc = datetime.now(timezone.utc)
        ticket.outcome = req.outcome
        ticket.outcome_at = now_utc
        if was_pending:
            ticket.status = "VERIFIED"
            ticket.verified_by = user.username
            ticket.verified_at = now_utc
            if req.outcome in ("STILL_RETURNED", "SELF_FIXED_NO_PART"):
                ticket.spare_part_cost = 0.0
        elif req.outcome == "SELF_FIXED_NO_PART":
            ticket.spare_part_cost = 0.0
        if float(ticket.return_loss_avoided or 0.0) <= 0:
            ticket.return_loss_avoided = get_model_unit_return_loss(model, merchant)

    if req.remark is not None:
        cleaned = req.remark.strip()
        ticket.remark = cleaned or None

    await db.commit()
    await db.refresh(ticket)

    dup_counts = await _fetch_dup_claim_counts(db, merchant.id, [ticket])
    return _claim_to_dto(ticket, model, merchant, dup_claim_count=dup_counts.get(ticket.id, 0))


@router.patch("/claims/{code}/remark", response_model=MerchantClaimDTO)
async def merchant_update_claim_remark(
    code: str,
    req: MerchantClaimRemarkPatchRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_merchant_auth),
    db: AsyncSession = Depends(get_db),
) -> MerchantClaimDTO:
    _user, merchant = auth
    normalized = code.strip().upper()
    res = await db.execute(
        select(ClaimTicket).where(
            ClaimTicket.merchant_id == merchant.id,
            ClaimTicket.code == normalized,
        )
    )
    ticket = res.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail=f"未在本厂记录中查到口令 {normalized}")

    cleaned = req.remark.strip() if req.remark is not None else ""
    ticket.remark = cleaned or None
    await db.commit()
    await db.refresh(ticket)

    pm_res = await db.execute(
        select(ProductModel).where(
            ProductModel.id == ticket.model_id,
            ProductModel.merchant_id == merchant.id,
        )
    )
    model = pm_res.scalar_one_or_none()
    dup_counts = await _fetch_dup_claim_counts(db, merchant.id, [ticket])
    return _claim_to_dto(ticket, model, merchant, dup_claim_count=dup_counts.get(ticket.id, 0))


@router.get("/dashboard", response_model=MerchantDashboardResponse)
async def merchant_dashboard(
    range: Literal["7d", "30d", "month", "all"] = Query(default="all"),
    model_id: str | None = Query(default=None),
    auth: tuple[MerchantUser, Merchant] = Depends(require_merchant_auth),
    db: AsyncSession = Depends(get_db),
) -> MerchantDashboardResponse:
    _user, merchant = auth

    model_rows = list(
        (await db.execute(select(ProductModel).where(ProductModel.merchant_id == merchant.id))).scalars().all()
    )
    models_map = {pm.id: pm for pm in model_rows}
    target_model_id = _resolve_model_filter_id(models_map, model_id)

    ev_rows = list(
        (await db.execute(select(TelemetryEvent).where(TelemetryEvent.merchant_id == merchant.id))).scalars().all()
    )
    claim_rows = list(
        (await db.execute(select(ClaimTicket).where(ClaimTicket.merchant_id == merchant.id))).scalars().all()
    )

    start_dt = range_start_utc(range)
    if target_model_id == "__NO_SUCH_MODEL__":
        ev_rows = []
        claim_rows = []
    else:
        if target_model_id:
            ev_rows = [ev for ev in ev_rows if ev.model_id == target_model_id]
            claim_rows = [c for c in claim_rows if c.model_id == target_model_id]
        if start_dt is not None:
            ev_rows = [ev for ev in ev_rows if ev.created_at and as_utc(ev.created_at) >= start_dt]
            # Note: claim_rows are intentionally NOT pre-filtered by created_at;
            # compute_honest_period_metrics buckets pending by created_at, verified by verified_at,
            # and outcomes/net accounting by outcome_at (A13 cross-week correction rule).

    scan_count = 0
    install_done_count = 0
    fault_solved_count = 0
    reorder_click_count = 0
    uv_fps: set[str] = set()
    uv_null_scans = 0
    fault_solved_events: list[TelemetryEvent] = []
    fault_counter: Counter[tuple[str, str]] = Counter()

    for ev in ev_rows:
        et = (ev.event_type or "").upper()
        if et == "SCAN":
            scan_count += 1
            fp_clean = (ev.device_fp_hash or "").strip()
            if fp_clean:
                uv_fps.add(fp_clean)
            else:
                uv_null_scans += 1
        elif et == "INSTALL_DONE":
            install_done_count += 1
        elif et == "FAULT_SOLVED":
            fault_solved_count += 1
            fault_solved_events.append(ev)
        elif et == "REORDER_CLICK":
            reorder_click_count += 1
        if ev.fault_id:
            fault_counter[(ev.model_id, ev.fault_id)] += 1

    uv_scan_count = len(uv_fps) + uv_null_scans

    period = compute_honest_period_metrics(
        claim_rows, models_map, merchant, start_dt=start_dt, end_dt=None
    )
    pending_claims_count = period["pending_claims_count"]
    verified_claims_count = period["verified_claims_count"]
    intercepted_return_count = period["intercepted_return_count"]
    self_fixed_count = period["self_fixed_count"]
    still_returned_count = period["still_returned_count"]
    total_spare_cost = period["total_spare_cost"]
    verified_claims_saved = period["verified_claims_saved"]
    live_verified_claims_est = period["live_verified_claims_est"]
    cs_counts = period["cs_counts"]
    cs_gross = period["cs_gross"]
    cs_net = period["cs_net"]

    for c in claim_rows:
        if c.fault_trace:
            if start_dt is None or (c.created_at and as_utc(c.created_at) >= start_dt):
                fault_counter[(c.model_id, c.fault_trace)] += 1

    # Map known (model_id, fault_id) -> {error_code, label} from this merchant's product_models.config_json
    fault_meta: dict[tuple[str, str], dict[str, str]] = {}
    for pm in model_rows:
        cfg = pm.config_json or {}
        for batch in cfg.get("batches", []):
            for fc in (batch.get("content") or {}).get("fault_cards", []):
                fid = str(fc.get("fault_id", "")).strip()
                if not fid:
                    continue
                err_code = str(fc.get("error_code", "")).strip()
                title_map = fc.get("symptom_title") or {}
                label = str(title_map.get("zh") or title_map.get("en") or fid)
                fault_meta[(pm.id, fid)] = {"error_code": err_code, "label": label}

    top_faults: list[dict[str, Any]] = []
    for (mid, fid), count in fault_counter.most_common(5):
        pm = models_map.get(mid)
        err_code, label = resolve_fault_display(fid, fault_meta, model_id=mid)
        top_faults.append(
            {
                "model_id": mid,
                "model_code": pm.code if pm else mid,
                "fault_id": fid,
                "error_code": err_code,
                "label": label,
                "count": count,
            }
        )

    unit_cost = (
        get_model_unit_return_loss(models_map.get(target_model_id), merchant)
        if target_model_id and target_model_id != "__NO_SUCH_MODEL__"
        else float(merchant.unit_save_cost)
    )
    verified_saved = round(verified_claims_saved, 2)
    fault_solved_saved = round(
        sum(get_model_unit_return_loss(models_map.get(ev.model_id), merchant) for ev in fault_solved_events),
        2,
    )
    estimated_saved = round(live_verified_claims_est + fault_solved_saved, 2)
    # Honest net accounting: only INTERCEPTED_RETURN contributes avoided loss; subtract ALL incurred spare costs (no per-ticket clamp).
    total_spare_cost = round(total_spare_cost, 2)
    hard_net_saved = round(verified_saved - total_spare_cost, 2)

    cs_leaderboard = [
        CsLeaderboardItem(
            username=uname,
            verified_count=cnt,
            saved_amount=round(cs_gross[uname], 2),
            net_saved_amount=round(cs_net[uname], 2),
        )
        for uname, cnt in cs_counts.most_common(5)
    ]

    total_claims = pending_claims_count + verified_claims_count
    scan_denom = uv_scan_count or scan_count
    scan_to_install = round(min(install_done_count / scan_denom, 1.0), 4) if scan_denom > 0 else 0.0
    fault_self_denom = fault_solved_count + total_claims
    fault_self_solve = round(fault_solved_count / fault_self_denom, 4) if fault_self_denom > 0 else 0.0
    claim_intercept = round(intercepted_return_count / total_claims, 4) if total_claims > 0 else 0.0
    funnel = DashboardFunnelDTO(
        scan_to_install_rate=scan_to_install,
        fault_self_solve_rate=fault_self_solve,
        claim_intercept_rate=claim_intercept,
        install_done_count=install_done_count,
        fault_solved_count=fault_solved_count,
        total_claims_count=total_claims,
        effective_verified_count=intercepted_return_count,
    )

    if intercepted_return_count >= 10:
        milestone_status: Literal["COLLECTING", "READY_FOR_RENEWAL", "GOAL_REACHED"] = "GOAL_REACHED"
        milestone_label = f"已达成 {intercepted_return_count} 单确认拦截退货，可锁定年度续费"
    elif intercepted_return_count >= 5:
        milestone_status = "READY_FOR_RENEWAL"
        milestone_label = f"已达 {intercepted_return_count} 单（5–10 单续费触发窗口），可赠送 3,000 张接大货贴纸"
    else:
        milestone_status = "COLLECTING"
        milestone_label = f"试跑止损累计中（已确认拦截 {intercepted_return_count} 单，距 5 单续费触发还差 {5 - intercepted_return_count} 单）"

    pilot_milestone = PilotMilestoneDTO(
        effective_interceptions=intercepted_return_count,
        target_min=5,
        target_max=10,
        progress_pct=round(min(intercepted_return_count / 10 * 100, 100.0), 1),
        status=milestone_status,
        label=milestone_label,
    )

    return MerchantDashboardResponse(
        merchant=_merchant_to_dto(merchant),
        scan_count=scan_count,
        install_done_count=install_done_count,
        fault_solved_count=fault_solved_count,
        reorder_click_count=reorder_click_count,
        pending_claims_count=pending_claims_count,
        verified_claims_count=verified_claims_count,
        unit_save_cost=unit_cost,
        estimated_saved_cost=estimated_saved,
        verified_claims_saved=verified_saved,
        fault_solved_saved=fault_solved_saved,
        hard_net_saved=hard_net_saved,
        total_spare_cost=total_spare_cost,
        still_returned_count=still_returned_count,
        intercepted_return_count=intercepted_return_count,
        self_fixed_count=self_fixed_count,
        uv_scan_count=uv_scan_count,
        funnel=funnel,
        pilot_milestone=pilot_milestone,
        top_faults=top_faults,
        cs_leaderboard=cs_leaderboard,
    )


@router.patch("/settings")
async def merchant_update_settings(
    req: MerchantSettingsPatchRequest,
    auth: tuple[MerchantUser, Merchant] = Depends(require_merchant_auth),
    db: AsyncSession = Depends(get_db),
) -> MerchantInfoDTO:
    user, merchant = auth
    if user.role != "owner":
        raise HTTPException(status_code=403, detail="仅老板 (owner) 账号可修改止损基准配置")

    merchant.unit_save_cost = float(req.unit_save_cost)
    if req.currency is not None:
        merchant.currency = req.currency.strip().upper()
    if req.cross_border_mode is not None:
        merchant.cross_border_mode = bool(req.cross_border_mode)

    await db.commit()
    await db.refresh(merchant)
    return _merchant_to_dto(merchant)


_OUTCOME_LABELS: dict[str, str] = {
    "INTERCEPTED_RETURN": "拦截退货",
    "SELF_FIXED_NO_PART": "自愈免补件",
    "STILL_RETURNED": "仍退货",
    "UNVERIFIED": "待核销",
}


def _csv_safe(value: Any) -> str:
    text = "" if value is None else str(value)
    stripped = text.lstrip(" ")
    if stripped.startswith(("=", "+", "-", "@", "\t", "\r")) or text.startswith(("\t", "\r")):
        return f"'{text}"
    return text


@router.get("/claims/export")
async def merchant_export_claims_csv(
    status: str | None = Query(default=None),
    range: Literal["7d", "30d", "month", "all"] = Query(default="all"),
    model_id: str | None = Query(default=None),
    q: str | None = Query(default=None),
    auth: tuple[MerchantUser, Merchant] = Depends(require_merchant_auth),
    db: AsyncSession = Depends(get_db),
) -> Response:
    _user, merchant = auth

    models = {
        pm.id: pm
        for pm in (
            await db.execute(select(ProductModel).where(ProductModel.merchant_id == merchant.id))
        )
        .scalars()
        .all()
    }
    target_model_id = _resolve_model_filter_id(models, model_id)

    stmt = (
        select(ClaimTicket)
        .where(ClaimTicket.merchant_id == merchant.id)
        .order_by(ClaimTicket.created_at.desc())
    )
    if status in ("PENDING", "VERIFIED"):
        stmt = stmt.where(ClaimTicket.status == status)
    elif status == "STILL_RETURNED":
        stmt = stmt.where(ClaimTicket.outcome == "STILL_RETURNED")
    if target_model_id and target_model_id != "__NO_SUCH_MODEL__":
        stmt = stmt.where(ClaimTicket.model_id == target_model_id)

    tickets = [] if target_model_id == "__NO_SUCH_MODEL__" else list((await db.execute(stmt)).scalars().all())
    start_dt = range_start_utc(range)
    if start_dt is not None:
        tickets = [t for t in tickets if t.created_at and as_utc(t.created_at) >= start_dt]
    q_lower = (q or "").strip().lower()
    if q_lower:
        tickets = [t for t in tickets if _matches_claim_search(t, models.get(t.model_id), q_lower)]

    buf = io.StringIO()
    buf.write("\ufeff")
    writer = csv.writer(buf, lineterminator="\r\n")
    writer.writerow(
        [
            "核销口令",
            "机型编号",
            "机型名称",
            "申请配件",
            "故障追踪",
            "核销状态",
            "核销结果(拦截/仍退货)",
            "配件成本",
            "净省金额",
            "核销客服",
            "备注/物流单号",
            "现场实拍图",
            "AI视觉初审",
            "核销时间(UTC)",
            "创建时间(UTC)",
        ]
    )

    for t in tickets:
        pm = models.get(t.model_id)
        cfg = (pm.config_json if pm else {}) or {}
        name_map = cfg.get("product_name") or {}
        prod_name = str(name_map.get("zh") or name_map.get("en") or (pm.code if pm else t.model_id))
        outcome_key = t.outcome or ("INTERCEPTED_RETURN" if t.status == "VERIFIED" else "UNVERIFIED")
        outcome_label = _OUTCOME_LABELS.get(outcome_key, outcome_key)
        spare_cost = round(
            0.0 if (t.status == "VERIFIED" and t.outcome == "SELF_FIXED_NO_PART") else max(float(t.spare_part_cost or 0.0), 0.0),
            2,
        )
        net_saved = _ticket_net_saved(t, pm, merchant)
        writer.writerow(
            [
                _csv_safe(t.code),
                _csv_safe(pm.code if pm else t.model_id),
                _csv_safe(prod_name),
                _csv_safe(t.part_name),
                _csv_safe(t.fault_trace or ""),
                "已核销" if t.status == "VERIFIED" else "待核销",
                _csv_safe(outcome_label),
                f"{spare_cost:.2f}",
                f"{net_saved:.2f}",
                _csv_safe(t.verified_by or ""),
                _csv_safe(t.remark or ""),
                _csv_safe(t.photo_url),
                _csv_safe(t.ai_audit_note or ""),
                _ensure_utc_iso(t.verified_at) or "",
                _ensure_utc_iso(t.created_at) or "",
            ]
        )

    filename = f"claims-{merchant.id}-{datetime.now(timezone.utc).strftime('%Y%m%d')}.csv"
    return Response(
        content=buf.getvalue().encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )
