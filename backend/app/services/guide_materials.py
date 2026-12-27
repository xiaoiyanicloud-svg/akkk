"""Private source files, scoped to one merchant, model and hardware batch."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
from io import BytesIO
import json
import logging
from pathlib import Path
import re
import shutil
import tempfile
from typing import Literal
from uuid import uuid4
from zipfile import BadZipFile, ZipFile

from fastapi import HTTPException
from PIL import Image
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import DATA_DIR
from app.models.db_models import ProductModel


MATERIAL_ROOT = DATA_DIR / "guide-materials"
Category = Literal["manual", "installation", "operation", "troubleshooting"]
IMAGE_FORMATS = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}
MEDIA_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".txt": "text/plain",
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".mp4": "video/mp4",
    ".mov": "video/quicktime",
    ".webm": "video/webm",
}


def batch_directory(merchant_id: str, product_id: str, guide_id: str) -> Path:
    scope = json.dumps([merchant_id, product_id, guide_id]).encode()
    return MATERIAL_ROOT / hashlib.sha256(scope).hexdigest()[:32]


async def owned_batch_directory(
    db: AsyncSession, merchant_id: str, product_id: str, guide_id: str
) -> Path:
    cfg = await db.scalar(
        select(ProductModel.config_json).where(
            ProductModel.merchant_id == merchant_id, ProductModel.id == product_id
        )
    )
    for batch in (cfg or {}).get("batches", []):
        key = batch.get("guide_id") or f"guide_{product_id}_{batch.get('batch_code', 'std')}"
        if key == guide_id:
            return batch_directory(merchant_id, product_id, guide_id)
    raise HTTPException(404, "机型或批次不存在，请刷新后重试")


def has_valid_video_header(ext: str, raw_bytes: bytes) -> bool:
    if len(raw_bytes) < 12:
        return False
    if ext in (".mp4", ".mov"):
        if raw_bytes[4:8] == b"ftyp":
            return True
        # QuickTime / classic container fallback: require valid big-endian 4-byte atom size + known container tag at offset 4..8
        box_size = int.from_bytes(raw_bytes[:4], "big")
        if 8 <= box_size <= len(raw_bytes) and raw_bytes[4:8] in (b"moov", b"mdat", b"wide", b"free", b"skip"):
            return True
        return False
    if ext == ".webm":
        return raw_bytes.startswith(b"\x1a\x45\xdf\xa3")
    return False


def validate_material(name: str, raw: bytes) -> str:
    ext = Path(name).suffix.lower()
    if ext not in MEDIA_TYPES:
        raise HTTPException(400, "格式不支持，请选择说明书、图片、文本或短视频")
    if not raw:
        raise HTTPException(400, "文件为空，请重新选择")
    if ext in IMAGE_FORMATS:
        try:
            with Image.open(BytesIO(raw), formats=[IMAGE_FORMATS[ext]]) as image:
                if image.width * image.height > 40_000_000:
                    raise HTTPException(400, "图片超过 4000 万像素，请缩小后上传")
                image.load()
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
            raise HTTPException(400, "图片无法读取，请检查格式或重新导出") from exc
    elif ext == ".pdf":
        if not raw.startswith(b"%PDF-") or b"%%EOF" not in raw[-1024:]:
            raise HTTPException(400, "PDF 格式不正确或文件不完整")
    elif ext == ".docx":
        try:
            with ZipFile(BytesIO(raw)) as document:
                names = set(document.namelist())
                if not {"[Content_Types].xml", "word/document.xml"} <= names:
                    raise BadZipFile
                if "word/vbaProject.bin" in names or document.getinfo("word/document.xml").flag_bits & 1:
                    raise HTTPException(400, "请提供无宏、未加密的 DOCX 文件")
        except BadZipFile as exc:
            raise HTTPException(400, "无法识别 Word 文档，请另存为 DOCX") from exc
    elif ext == ".txt":
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise HTTPException(400, "请将文本另存为 UTF-8 编码") from exc
        if not text.strip() or "\x00" in text:
            raise HTTPException(400, "请提供有效的文本内容")
    elif not has_valid_video_header(ext, raw):
        raise HTTPException(400, "视频格式不正确，请重新导出")
    return MEDIA_TYPES[ext]


def list_materials(root: Path) -> list[dict]:
    items = []
    for path in root.glob("*/*/info.json"):
        if not re.fullmatch(r"[0-9a-f]{64}", path.parent.name):
            continue
        try:
            items.append(json.loads(path.read_text(encoding="utf-8")))
        except FileNotFoundError:
            continue  # Concurrent removal.
    return sorted(items, key=lambda item: item["created_at"], reverse=True)


def save_material(root: Path, category: Category, filename: str, raw: bytes) -> dict:
    name = re.split(r"[/\\]", filename)[-1].strip()
    if len(name) > 180 or re.search(r"[\x00-\x1f\x7f]", name):
        raise HTTPException(400, "请简化文件名后上传，最多 180 个字符")
    mime = validate_material(name, raw)
    digest = hashlib.sha256(raw).hexdigest()
    info = {
        "id": digest, "category": category, "name": name, "media_type": mime,
        "size": len(raw), "created_at": datetime.now(timezone.utc).isoformat(),
    }
    folder = root / category
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / digest
    # Publish the metadata and bytes together. Only one concurrent retry can win.
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        staging = Path(temp)
        (staging / "source").write_bytes(raw)
        (staging / "info.json").write_text(json.dumps(info), encoding="utf-8")
        try:
            staging.rename(target)
        except OSError:
            if not target.is_dir():
                raise
            existing = json.loads((target / "info.json").read_text(encoding="utf-8"))
            return {"item": existing, "duplicate": True}
    return {"item": info, "duplicate": False}


def read_material(directory: Path) -> tuple[dict, bytes]:
    try:
        info = json.loads((directory / "info.json").read_text(encoding="utf-8"))
        return info, (directory / "source").read_bytes()
    except FileNotFoundError as exc:
        raise HTTPException(404, "资料已移除，请刷新列表") from exc


def remove_materials(directory: Path) -> None:
    # Detach first so a concurrent list or retry never sees a half-deleted upload.
    trash = MATERIAL_ROOT / f".removed-{uuid4().hex}"
    try:
        directory.rename(trash)
    except FileNotFoundError:
        return
    shutil.rmtree(trash)


def cleanup_deleted_batch(directory: Path) -> None:
    # The database deletion has already committed and the batch ID will never be reused.
    try:
        remove_materials(directory)
    except OSError:
        logging.getLogger(__name__).exception("Could not remove files for deleted batch %s", directory)
