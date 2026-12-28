"""具名运营入口。与商家令牌和 SQLAdmin 会话分开，同一主机的工作进程共享会话。"""
from __future__ import annotations

import re
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import FileResponse
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core import local_state
from app.core.database import get_db
from app.core.security import verify_password
from app.services import ops_delivery as delivery

router = APIRouter(prefix="/internal", include_in_schema=False)
ASSETS = Path(__file__).resolve().parents[1] / "ops"
COOKIE = "ak_ops_id"
HEADERS = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
           "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
           "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self'"}


def enabled():
    if not settings.ops_accounts or settings.ops_environment not in {"synthetic", "field"}:
        raise HTTPException(404, "尚未配置具名运营账号")


@router.get("/")
async def home():
    enabled()
    return FileResponse(ASSETS / "index.html", headers=HEADERS)


@router.get("/assets/{asset}")
async def asset(asset: str):
    enabled()
    if asset not in {"app.js", "app.css", "inspection.js", "quality.js", "inspection.css", "quality.css"}:
        raise HTTPException(404)
    return FileResponse(ASSETS / asset, headers=HEADERS, media_type="text/javascript" if asset.endswith(".js") else "text/css")


def same_site(request):
    if request.headers.get("origin") != str(request.base_url).rstrip("/") or not request.headers.get(
            "content-type", "").startswith("application/json"):
        raise HTTPException(403, "请从运营工作台重新提交")


def session_store(sid, *, save=None, remove=False):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{43}", sid):
        return None
    try:
        with local_state.records(delivery.PRIVATE / "runtime", "ops-"+settings.ops_environment, sid) as (rows, token, now):
            if remove:
                rows.pop(token, None)
                return None
            if save is not None:
                rows[token] = {**save, "expires": now + 1800}
            user = rows.get(token)
            if user:
                configured = settings.ops_accounts.get(user["name"])
                if (not configured or user["env"] != settings.ops_environment
                        or user["credential"] != local_state.identity(configured)):
                    rows.pop(token, None)
                    return None
                return user
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise HTTPException(503, "运营会话不可用，请联系管理员核对存储") from None


def require_transport(request):
    if settings.ops_environment == "field":
        if (request.url.scheme != "https" or len(settings.app_secret.strip()) < 32
                or settings.app_secret == type(settings).model_fields["app_secret"].default):
            raise HTTPException(403, "现场运营需要 HTTPS 和独立服务密钥")


def operator(request: Request, response: Response):
    enabled()
    response.headers.update(HEADERS)
    sid = request.cookies.get(COOKIE, "")
    require_transport(request)
    user = session_store(sid)
    if not user:
        raise HTTPException(401, "请重新登录运营工作台")
    request.state.ops_profile = profile(user)
    if request.method != "GET":
        same_site(request)
        if user["csrf"] != request.headers.get("x-ops-csrf"):
            raise HTTPException(403, "页面已失效，请刷新重试")
    return user["name"]


def profile(user):
    return dict(actor=user["name"], csrf=user["csrf"], environment=user["env"])


@router.post("/api/login")
async def login(request: Request, response: Response, body: dict):
    enabled()
    same_site(request)
    name, password = body.get("username"), body.get("password")
    require_transport(request)
    ip = request.client.host if request.client else "unknown"
    if not local_state.allow("login-"+settings.ops_environment, ip, 10, 300, root=delivery.PRIVATE/"runtime"):
        raise HTTPException(429, "请求过多或会话存储不可用，请稍后再试")
    if (not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9_.-]{3,48}", name)
            or not isinstance(password, str) or not 10 <= len(password) <= 128
            or not verify_password(password, settings.ops_accounts.get(name, ""))):
        raise HTTPException(401, "运营账号或密码错误")
    session_store(request.cookies.get(COOKIE,""), remove=True)
    sid = secrets.token_urlsafe(32)
    user = session_store(sid, save=dict(name=name, csrf=secrets.token_urlsafe(), env=settings.ops_environment,
                                       credential=local_state.identity(settings.ops_accounts[name])))
    response.headers.update(HEADERS)
    response.set_cookie(COOKIE, sid, path="/internal", max_age=1800, httponly=True, samesite="strict",
                        secure=request.url.scheme == "https" or settings.ops_environment == "field")
    return profile(user)


@router.get("/api/session")
async def session(request: Request, actor=Depends(operator)):
    return request.state.ops_profile


@router.post("/api/logout")
async def logout(request: Request, response: Response, actor=Depends(operator)):
    session_store(request.cookies[COOKIE], remove=True)
    response.delete_cookie(COOKIE, path="/internal")
    return {"ok": True}


@router.get("/api/queue")
async def listing(db=Depends(get_db), actor=Depends(operator)):
    return {"items": await delivery.queue(db), "updated": delivery.now()}


@router.get("/api/{area}/{pid}")
async def details(area: str, pid: str, db=Depends(get_db), actor=Depends(operator)):
    if area == "inspection":
        from app.services.ops_inspection import inspection
        return await inspection(db, pid)
    if area == "quality":
        from app.services.ops_quality import quality
        return await quality(db, pid)
    if area == "pilot":
        return await delivery.review_pilot(db, pid)
    raise HTTPException(404)


@router.post("/api/onboarding")
@router.post("/api/{area}/{pid}")
async def action(request: Request, body: dict, area: str = "", pid: str = "",
                 db=Depends(get_db), actor=Depends(operator)):
    # 开通路径不能使用查询参数指定目标。
    if request.url.path.endswith("/api/onboarding"):
        area, pid = "onboarding", ""
    elif area not in {"inspection", "quality", "pilot"}:
        raise HTTPException(404)
    try:
        key = delivery.Contract(request_key=body.get("request_key")).request_key
        if area == "onboarding":
            opening = delivery.Opening.model_validate(body)
            pid = delivery.company_id(opening)
        if area == "pilot":
            review = delivery.Pilot.model_validate(body)
    except ValidationError:
        raise HTTPException(422, "请核对必填项、编号格式和数值范围") from None
    reason = {"onboarding": "verify_first_owner", "pilot": "review_pilot", "quality": "check_official",
              "inspection": "sample_review"}[area]
    if area == "inspection" and isinstance(body.get("reason"), str) and body.get("reason") in {"verified","version","layout","entry","batch","mismatch"}:
        reason = body["reason"]
    def log(result):
        try:
            delivery.audit(actor, area, pid, key, result, reason, previous)
        except OSError:
            raise HTTPException(503, "操作留痕不可用，请刷新核实状态") from None
    previous = None
    try:
        if area == "onboarding":
            previous = "existing" if opening.existing_id else "new"
            fingerprint = delivery.digest(opening.model_dump(exclude={"password"}))
            anchor = delivery.PRIVATE / settings.ops_environment / "open" / (delivery.digest(actor, key) + ".json")
            try:
                delivery.save_once(anchor, {"fingerprint": fingerprint})
            except FileExistsError:
                import json
                if json.loads(anchor.read_text(encoding="utf-8"))["fingerprint"] != fingerprint:
                    raise HTTPException(409, "开通请求已变，请重新核对")
        elif area == "inspection":
            from app.services.ops_inspection import decide, summary
            from app.services.sample_scan import lock_product
            await lock_product(db, pid)
            previous = (await summary(db, pid))["status"]
        log("requested")
        if area == "onboarding":
            value = await delivery.provision(db, opening, actor)
        elif area == "inspection":
            value = await decide(db, pid, body, actor)
        elif area == "quality":
            from app.services.ops_quality import check
            value = await check(db, pid, body)
        else:
            value = await delivery.review_pilot(db, pid, review, actor)
        await db.commit()
    except (HTTPException, IntegrityError, OSError, ValidationError) as exc:
        await db.rollback()
        status = exc.status_code if isinstance(exc, HTTPException) else (
            503 if isinstance(exc, OSError) else 422 if isinstance(exc, ValidationError) else 409)
        log("rejected_" + str(status))
        if isinstance(exc, HTTPException):
            raise
        raise HTTPException(status, "记录无法写入，请核对当前状态后重试") from None
    log("completed")
    return value
