"""旧版展示副本。只从签发时会公开的媒体字段判断用途，不能用字符串命中草稿授权。"""
from __future__ import annotations

from pathlib import PurePosixPath
from collections.abc import Iterator
from urllib.parse import unquote, urlsplit

from fastapi import HTTPException
from sqlalchemy import String, cast, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import GENERATED_CDN_DIR
from app.models.db_models import ProductEntry, ProductModel
from app.services.official_state_svc import _is_batch_published, resolve_official_product_state

PREFIX = "/cdn/merchant/"


def media_slots(config: dict, batches: list) -> Iterator[tuple[dict, str]]:
    for part in config.get("spares") or []:
        if isinstance(part, dict):
            yield part, "image_url"
    for batch in batches:
        yield batch, "batch_thumb_url"
        content = batch.get("content") or {}
        for item in content.get("unboxing_items") or []:
            yield item, "thumb_url"
        for step in content.get("steps") or []:
            yield step, "poster_url"
            yield step, "video_url"
            photo = step.get("photo_check") or {}
            if photo.get("enabled"):
                yield photo, "pass_ref_img_url"
                yield photo, "fail_ref_img_url"
            voice = step.get("voice_url") or {}
            if isinstance(voice, dict):
                for lang in ("zh", "en", "de"):
                    yield voice, lang


def check_media(config: dict, batches: list, merchant_id: str, restricted: bool, *, strict: bool) -> None:
    """核准时定位问题，读取历史内容时剔除不可展示的路径。"""
    for container, key in media_slots(config, batches):
        raw = container.get(key)
        if not raw:
            continue
        value = str(raw).strip()
        try:
            url = urlsplit(value)
            path = unquote(url.path).replace("\\", "/")
        except ValueError:
            path, url = "", None
        invalid = not url or ".." in path.split("/") or path.startswith("/uploads/")
        if url and restricted:
            invalid |= bool(url.netloc or url.scheme or not value.startswith("/cdn/"))
        if path.lower().startswith(PREFIX):
            file = PurePosixPath(path)
            invalid |= (
                str(file) != value or file.parent != PurePosixPath(PREFIX) / merchant_id
                or not value.startswith(PREFIX) or file.suffix.lower() not in {".webp", ".mp4", ".jpg", ".jpeg", ".png"}
            )
            if strict and not invalid:
                invalid = not (GENERATED_CDN_DIR / "merchant" / merchant_id / file.name).is_file()
        if invalid:
            if strict:
                raise HTTPException(422, f"请核对媒体 {key}，需要本店有效展示副本，受限渠道不能引用站外资源")
            container[key] = ""


async def published_media(db: AsyncSession, merchant_id: str, url: str) -> bool:
    # 先按本店、旧协议和路径缩小候选。草稿、备注和未启用的批次都可能命中文字。
    stmt = (select(ProductModel.id, ProductEntry.token_key)
            .join(ProductEntry, ProductEntry.product_id == ProductModel.id)
            .where(ProductModel.merchant_id == merchant_id, ProductModel.read_mode == "legacy",
                   ProductModel.state_event_id.is_(None), ProductEntry.merchant_id == merchant_id,
                   ProductEntry.kind == "primary", ProductEntry.status == "active",
                   cast(ProductModel.config_json, String).contains(url, autoescape=True)))
    for product_id, token in (await db.execute(stmt)).all():
        state = await resolve_official_product_state(db, model_id_or_code=product_id, entry_code=token)
        if state.status != "legacy_published" or not state.model or state.model.id != product_id:
            continue
        config = state.model.config_json or {}
        batches = [b for b in config.get("batches") or [] if isinstance(b, dict) and _is_batch_published(b)]
        if batches and any(record.get(key) == url for record, key in media_slots(config, batches)):
            return True
    return False
