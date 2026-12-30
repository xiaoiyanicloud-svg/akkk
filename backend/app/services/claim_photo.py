"""补件与步骤实拍的短期访问许可。文件地址和四位口令均不能单独换取照片。"""
from __future__ import annotations

import re
from pathlib import Path

from fastapi import HTTPException, Request, Response
from itsdangerous import BadData, URLSafeTimedSerializer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings, UPLOAD_DIR
from app.models.db_models import ClaimTicket

TTL = 3600
PHOTO = re.compile(r"/uploads/([a-zA-Z0-9_-]{1,120})\.(?:jpe?g|png|webp)", re.I)


def _signer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(settings.app_secret, salt="akkk.claim-photo.v1")


def _cookie(url: str) -> str:
    return "ak_photo_" + Path(url).stem


def grant_photo(response: Response, request: Request, url: str, *, uploaded: bool = False) -> None:
    if not PHOTO.fullmatch(url):
        return
    # 从原工单回执恢复的读权限不能用于另一份申请。已有上传权限只用到原到期时刻。
    if not uploaded and owns_photo(request, url, submitting=True):
        return
    response.set_cookie(
        _cookie(url), _signer().dumps([url, "upload" if uploaded else "view"]),
        max_age=TTL, path="/", httponly=True, samesite="strict",
        secure=request.url.scheme == "https" or settings.public_base_url.startswith("https://"),
    )


def owns_photo(request: Request, url: str, *, submitting: bool = False) -> bool:
    if not PHOTO.fullmatch(url):
        return False
    value = request.cookies.get(_cookie(url))
    if not value:
        return False
    try:
        grant = _signer().loads(value, max_age=TTL)
    except BadData:
        return False
    return grant == [url, "upload"] or (not submitting and grant == [url, "view"])


def require_upload(request: Request, url: str) -> None:
    if owns_photo(request, url, submitting=True):
        path = (UPLOAD_DIR / Path(url).name).resolve()
        if path.parent == UPLOAD_DIR.resolve() and path.is_file():
            return
    raise HTTPException(400, "请在当前浏览器重新上传现场实拍照片。照片不存在或本次上传凭据已过期。")


async def ticket_visible(db: AsyncSession, merchant_id: str, url: str) -> bool:
    # 核销台沿用在职负责人和本店客服的工单读取权限。不按机型名字推断归属。
    if not PHOTO.fullmatch(url):
        return False
    return await db.scalar(select(ClaimTicket.id).where(
        ClaimTicket.merchant_id == merchant_id, ClaimTicket.photo_url == url
    ).limit(1)) is not None
