"""E1 Private Source Inbox (T07/T08) and Permanent Product Entry Registry (T06)."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import tempfile
from typing import Any, Literal
import uuid

from fastapi import HTTPException
from sqlalchemy import func, select, tuple_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import PRIVATE_SOURCES_DIR, settings
from app.models.db_models import Merchant, ProductEntry, ProductModel, SourceBinding, SourceVersion
from app.services.guide_materials import IMAGE_FORMATS, MEDIA_TYPES, validate_material

DOC_EXTENSIONS = {".pdf", ".docx", ".txt"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm"}
ALLOWED_PURPOSE_TAGS = {"manual", "installation", "operation", "troubleshooting"}
ALLOWED_RIGHTS = {"internal_read", "ai_extract", "display_copy", "public_display"}
ALLOWED_REDACTION_STATES = {"not_applicable", "redacted", "pending"}
ALLOWED_DECISIONS = {"grant", "restrict", "revoke"}
BindingDecision = Literal["grant", "restrict", "revoke"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical_digest(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return _sha256_hex(raw)


def normalize_token(token: str) -> str:
    return (token or "").strip().lower()


def max_bytes_for_filename(filename: str) -> int:
    ext = Path(filename or "").suffix.lower()
    if ext in IMAGE_FORMATS:
        return settings.max_source_image_bytes  # 10 MiB
    if ext in VIDEO_EXTENSIONS:
        return settings.max_source_video_bytes  # 15 MiB
    if ext in DOC_EXTENSIONS:
        return settings.max_source_doc_bytes  # 30 MiB
    # Unsupported extensions handled by validate_material -> 415
    return settings.max_source_doc_bytes


def _safe_filename(filename: str) -> str:
    name = re.split(r"[/\\]", (filename or "").strip())[-1].strip()
    if not name:
        raise HTTPException(status_code=400, detail="文件名不能为空")
    if len(name) > 180 or re.search(r"[\x00-\x1f\x7f]", name):
        raise HTTPException(status_code=400, detail="请简化文件名后上传，最多 180 个字符")
    return name


def _normalize_tags(raw_tags: list[str] | None) -> list[str]:
    out: list[str] = []
    for t in raw_tags or []:
        c = str(t or "").strip().lower()
        if c in ALLOWED_PURPOSE_TAGS and c not in out:
            out.append(c)
    return out


def _normalize_rights(raw_rights: list[str] | None) -> list[str]:
    out: list[str] = []
    for r in raw_rights or []:
        c = str(r or "").strip().lower()
        if c in ALLOWED_RIGHTS and c not in out:
            out.append(c)
    return out


def _resolve_blob_path(blob_ref: str) -> Path | None:
    rel = (blob_ref or "").strip().lstrip("/\\")
    if not rel or ".." in Path(rel).parts:
        return None
    root = PRIVATE_SOURCES_DIR.resolve()
    candidate = (root / rel).resolve()
    if not candidate.is_relative_to(root):
        return None
    return candidate


# =============================================================================
# T06: Permanent Product Entries
# =============================================================================


async def ensure_product_entries(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    short_code: str | None = None,
    model_code: str | None = None,
    compliance: str | None = None,
    legacy_batch_map: dict[str, str] | None = None,
    is_published: bool = False,
) -> list[ProductEntry]:
    """Idempotently register permanent T06 entries without reassigning any existing token_key."""
    now = _now()
    status = "active" if is_published else "reserved"
    created_or_existing: list[ProductEntry] = []

    tokens: list[tuple[str, str]] = []
    if short_code and short_code.strip():
        tokens.append((normalize_token(short_code), "primary"))
    if product_id and product_id.strip():
        norm_pid = normalize_token(product_id)
        if all(t != norm_pid for t, _ in tokens):
            tokens.append((norm_pid, "legacy_alias"))
    if model_code and model_code.strip():
        norm_code = normalize_token(model_code)
        if all(t != norm_code for t, _ in tokens):
            tokens.append((norm_code, "legacy_alias"))

    # 主入口一经分配不再随资料中的短码改写。历史别名由系统同步，不能借此另设主入口。
    primary_token = await db.scalar(select(ProductEntry.token_key).where(
        ProductEntry.merchant_id == merchant_id, ProductEntry.product_id == product_id,
        ProductEntry.kind == "primary",
    ).limit(1))
    for token_key, kind in tokens:
        if not token_key or len(token_key) > 96:
            continue
        if kind == "primary" and primary_token and primary_token != token_key:
            continue
        existing = (
            await db.execute(select(ProductEntry).where(ProductEntry.token_key == token_key))
        ).scalar_one_or_none()
        if existing is not None:
            # Never steal or reassign an entry belonging to another merchant/product
            if existing.merchant_id == merchant_id and existing.product_id == product_id:
                if is_published and existing.status == "reserved" and existing.retired_at is None:
                    existing.status = "active"
                    existing.activated_at = existing.activated_at or now
                if legacy_batch_map and not existing.legacy_batch_map:
                    existing.legacy_batch_map = legacy_batch_map
                created_or_existing.append(existing)
            continue

        entry = ProductEntry(
            entry_id=f"ent_{uuid.uuid4().hex[:16]}",
            merchant_id=merchant_id,
            product_id=product_id,
            token_key=token_key,
            kind=kind,
            channel_limit=compliance if compliance in ("AMAZON_PURE_SUPPORT", "STANDARD_DIRECT") else None,
            legacy_batch_map=legacy_batch_map,
            status=status,
            activated_at=now if is_published else None,
        )
        db.add(entry)
        created_or_existing.append(entry)

    await db.flush()
    return created_or_existing


async def sync_all_legacy_product_entries(db: AsyncSession) -> int:
    """Idempotent startup helper: register all existing product_models into T06."""
    models = list((await db.execute(select(ProductModel))).scalars().all())
    registered = 0
    for pm in models:
        cfg = pm.config_json or {}
        short_code = str(cfg.get("short_code") or pm.id).strip()
        compliance = cfg.get("channel_compliance_profile")
        batches = [b for b in (cfg.get("batches") or []) if isinstance(b, dict)]
        is_pub = any(b.get("is_active") is True and bool(str(b.get("content_confirmed_at") or "").strip()) for b in batches)
        batch_map = {
            str(b.get("batch_code")).strip(): str(b.get("guide_id") or "")
            for b in batches
            if b.get("batch_code")
        }
        before = (
            await db.execute(
                select(func.count(ProductEntry.entry_id)).where(
                    ProductEntry.merchant_id == pm.merchant_id,
                    ProductEntry.product_id == pm.id,
                )
            )
        ).scalar_one() or 0
        await ensure_product_entries(
            db,
            merchant_id=pm.merchant_id,
            product_id=pm.id,
            short_code=short_code,
            model_code=pm.code if cfg.get("entry_policy") != "explicit_tokens" else None,
            compliance=compliance if compliance in ("AMAZON_PURE_SUPPORT", "STANDARD_DIRECT") else None,
            legacy_batch_map=batch_map or None,
            is_published=is_pub,
        )
        after = (
            await db.execute(
                select(func.count(ProductEntry.entry_id)).where(
                    ProductEntry.merchant_id == pm.merchant_id,
                    ProductEntry.product_id == pm.id,
                )
            )
        ).scalar_one() or 0
        registered += max(int(after) - int(before), 0)
    await db.commit()
    return registered


async def resolve_entry_to_model(
    db: AsyncSession,
    raw_token: str,
) -> tuple[ProductEntry | None, ProductModel, Merchant] | None:
    """Resolve a public short code / alias strictly via T06 first, rejecting retired entries."""
    token_key = normalize_token(raw_token)
    if not token_key:
        return None
    entry = (
        await db.execute(select(ProductEntry).where(ProductEntry.token_key == token_key))
    ).scalar_one_or_none()
    if entry is None:
        return None
    if entry.status == "retired":
        raise HTTPException(status_code=410, detail="该产品入口已停用")
    pm = (
        await db.execute(
            select(ProductModel).where(
                ProductModel.id == entry.product_id,
                ProductModel.merchant_id == entry.merchant_id,
            )
        )
    ).scalar_one_or_none()
    if pm is None:
        return None
    merchant = (
        await db.execute(select(Merchant).where(Merchant.id == entry.merchant_id))
    ).scalar_one()
    return entry, pm, merchant


async def list_merchant_entries(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str | None = None,
) -> list[dict[str, Any]]:
    stmt = select(ProductEntry).where(ProductEntry.merchant_id == merchant_id)
    if product_id:
        stmt = stmt.where(ProductEntry.product_id == product_id)
    rows = list((await db.execute(stmt.order_by(ProductEntry.created_at.asc()))).scalars().all())
    return [
        {
            "entry_id": e.entry_id,
            "product_id": e.product_id,
            "token_key": e.token_key,
            "kind": e.kind,
            "channel_limit": e.channel_limit,
            "legacy_batch_map": e.legacy_batch_map or {},
            "status": e.status,
            "activated_at": _iso(e.activated_at),
            "retired_at": _iso(e.retired_at),
            "created_at": _iso(e.created_at),
        }
        for e in rows
    ]


# =============================================================================
# T07 / T08: Private Source Inbox & Purpose Bindings
# =============================================================================


def _binding_to_dict(b: SourceBinding) -> dict[str, Any]:
    return {
        "binding_id": b.binding_id,
        "grant_rev": int(b.grant_rev),
        "source_id": b.source_id,
        "version_no": int(b.version_no),
        "product_id": b.product_id,
        "context_key": b.context_key,
        "purpose_tags": list(b.purpose_tags or []),
        "redaction_state": b.redaction_state,
        "ai_allowed": bool(b.ai_allowed),
        "rights": list(b.rights or []),
        "allowed_channels": list(b.allowed_channels or []),
        "allowed_locales": list(b.allowed_locales or []),
        "valid_from": _iso(b.valid_from),
        "valid_until": _iso(b.valid_until),
        "grantor_account": b.grantor_account,
        "decision": b.decision,
        "reason": b.reason,
        "permitted_ranges": b.permitted_ranges,
        "allowed_run_id": b.allowed_run_id,
        "created_at": _iso(b.created_at),
    }


def _latest_bindings_by_id(bindings: list[SourceBinding]) -> list[SourceBinding]:
    latest: dict[str, SourceBinding] = {}
    for b in bindings:
        cur = latest.get(b.binding_id)
        if cur is None or b.grant_rev > cur.grant_rev:
            latest[b.binding_id] = b
    return sorted(latest.values(), key=lambda x: (x.product_id or "", x.context_key, x.binding_id))


def _version_to_dict(
    sv: SourceVersion,
    *,
    bindings: list[SourceBinding],
    duplicate_candidates: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    effective_bindings = _latest_bindings_by_id(bindings)
    return {
        "source_version_id": sv.source_version_id,
        "source_id": sv.source_id,
        "version_no": int(sv.version_no),
        "parent_source_id": sv.parent_source_id,
        "parent_version_no": sv.parent_version_no,
        "digest": sv.digest,
        "bytes": int(sv.bytes),
        "mime": sv.mime,
        "original_name": sv.original_name,
        "origin": sv.origin,
        "uploaded_by": sv.uploaded_by,
        "receipt_key": sv.receipt_key,
        "ingest_state": sv.ingest_state,
        "access_epoch": int(sv.access_epoch),
        "blocked_at": _iso(sv.blocked_at),
        "created_at": _iso(sv.created_at),
        "bindings": [_binding_to_dict(b) for b in effective_bindings if not b.context_key.startswith("gi1:")],
        "duplicate_candidates": duplicate_candidates if duplicate_candidates is not None else [],
    }


async def _validate_owned_product(db: AsyncSession, merchant_id: str, product_id: str | None) -> str | None:
    if not product_id or not product_id.strip():
        return None
    pid = product_id.strip()
    pm = (
        await db.execute(
            select(ProductModel.id).where(ProductModel.id == pid, ProductModel.merchant_id == merchant_id)
        )
    ).scalar_one_or_none()
    if pm is None:
        raise HTTPException(status_code=404, detail="归属机型不存在或无权访问")
    return pid


async def ingest_private_source(
    db: AsyncSession,
    *,
    merchant_id: str,
    uploaded_by: str,
    receipt_key: str,
    filename: str,
    raw_bytes: bytes,
    origin: Literal["upload", "paste", "derived", "migration"] = "upload",
    product_id: str | None = None,
    source_id: str | None = None,
    expected_version_no: int | None = None,
    purpose_tags: list[str] | None = None,
    redaction_state: str = "not_applicable",
) -> dict[str, Any]:
    cleaned_receipt = (receipt_key or "").strip()
    if not cleaned_receipt or len(cleaned_receipt) > 128:
        raise HTTPException(status_code=400, detail="缺少有效的 receipt_key（1-128 字符）")

    safe_name = _safe_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in MEDIA_TYPES:
        raise HTTPException(status_code=415, detail="不支持的文件格式，仅允许 PDF、DOCX、TXT、JPG、PNG、WebP、MP4、MOV、WebM")

    limit_bytes = max_bytes_for_filename(safe_name)
    if len(raw_bytes) > limit_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"文件体积超出上限（当前 {len(raw_bytes) / (1024 * 1024):.1f} MB，上限 {limit_bytes // (1024 * 1024)} MB）",
        )

    mime = validate_material(safe_name, raw_bytes)
    digest = _sha256_hex(raw_bytes)
    norm_tags = _normalize_tags(purpose_tags)
    if redaction_state not in ALLOWED_REDACTION_STATES:
        raise HTTPException(422, detail="请核对原件脱敏状态")
    norm_redaction = redaction_state
    verified_pid = await _validate_owned_product(db, merchant_id, product_id)

    receipt_fields = {
        "digest": digest,
        "bytes": len(raw_bytes),
        "name": safe_name,
        "origin": origin,
        "product_id": verified_pid,
        "source_id": (source_id or "").strip() or None,
        "expected_version_no": expected_version_no,
        "purpose_tags": sorted(norm_tags),
    }
    req_digest = _canonical_digest({**receipt_fields, "redaction_state": norm_redaction})

    # Idempotency check by (merchant_id, receipt_key)
    existing_receipt = (
        await db.execute(
            select(SourceVersion).where(
                SourceVersion.merchant_id == merchant_id,
                SourceVersion.receipt_key == cleaned_receipt,
            )
        )
    ).scalar_one_or_none()
    if existing_receipt is not None:
        b_rows = list(
            (
                await db.execute(
                    select(SourceBinding).where(
                        SourceBinding.merchant_id == merchant_id,
                        SourceBinding.source_id == existing_receipt.source_id,
                        SourceBinding.version_no == existing_receipt.version_no,
                    )
                )
            )
            .scalars()
            .all()
        )
        if existing_receipt.request_digest != req_digest:
            # 老回执摘要未含脱敏状态，只能用原始许可核对，不能用后来修改过的许可推断。
            original = next((b for b in b_rows if b.grant_rev == 1
                             and b.request_key == f"init:{cleaned_receipt}"[:128]
                             and b.request_digest == existing_receipt.request_digest), None)
            if (existing_receipt.request_digest != _canonical_digest(receipt_fields)
                    or not original or original.redaction_state != norm_redaction):
                raise HTTPException(status_code=409, detail="同一 receipt_key 已用于不同文件、脱敏状态或参数，请更换请求键重试")
        return {"receipt": _version_to_dict(existing_receipt, bindings=b_rows), "idempotent_replay": True}

    # Determine source_id & version_no (optimistic check on new version of existing source family)
    if source_id and source_id.strip():
        target_source_id = source_id.strip()
        cur_max_ver = int(
            (
                await db.execute(
                    select(func.max(SourceVersion.version_no)).where(
                        SourceVersion.merchant_id == merchant_id,
                        SourceVersion.source_id == target_source_id,
                    )
                )
            ).scalar_one()
            or 0
        )
        if cur_max_ver == 0:
            raise HTTPException(status_code=404, detail="指定的原件家族不存在")
        if expected_version_no is None or expected_version_no != cur_max_ver:
            raise HTTPException(
                status_code=409,
                detail=f"原件版本冲突：当前最新版本为 v{cur_max_ver}，预期 v{expected_version_no}",
            )
        next_version_no = cur_max_ver + 1
    else:
        target_source_id = f"src_{uuid.uuid4().hex[:16]}"
        next_version_no = 1

    # Duplicate candidates strictly scoped to current merchant (never leak cross-merchant files!)
    dup_rows = list(
        (
            await db.execute(
                select(SourceVersion).where(
                    SourceVersion.merchant_id == merchant_id,
                    SourceVersion.digest == digest,
                    SourceVersion.bytes == len(raw_bytes),
                    SourceVersion.ingest_state == "ready",
                )
            )
        )
        .scalars()
        .all()
    )
    dup_candidates = [
        {
            "source_version_id": d.source_version_id,
            "source_id": d.source_id,
            "version_no": int(d.version_no),
            "original_name": d.original_name,
            "created_at": _iso(d.created_at),
        }
        for d in dup_rows[:10]
    ]

    sv_id = f"sv_{uuid.uuid4().hex[:20]}"
    merchant_dir = PRIVATE_SOURCES_DIR / merchant_id
    merchant_dir.mkdir(parents=True, exist_ok=True)
    blob_rel = f"{merchant_id}/{sv_id}.bin"
    target_path = PRIVATE_SOURCES_DIR / blob_rel

    # Stage bytes durably to disk first, verify hash & length, then commit ready rows atomically
    with tempfile.NamedTemporaryFile(dir=merchant_dir, prefix=".tmp_", delete=False) as tf:
        tmp_path = Path(tf.name)
        tf.write(raw_bytes)
        tf.flush()
    try:
        written = tmp_path.read_bytes()
        if len(written) != len(raw_bytes) or _sha256_hex(written) != digest:
            raise HTTPException(status_code=500, detail="原件写入完整性校验失败，请重试")
        tmp_path.replace(target_path)

        sv = SourceVersion(
            source_version_id=sv_id,
            merchant_id=merchant_id,
            source_id=target_source_id,
            version_no=next_version_no,
            blob_ref=blob_rel,
            digest=digest,
            bytes=len(raw_bytes),
            mime=mime,
            original_name=safe_name,
            origin=origin,
            uploaded_by=uploaded_by,
            receipt_key=cleaned_receipt,
            request_digest=req_digest,
            ingest_state="ready",
            access_epoch=1,
        )
        db.add(sv)
        await db.flush()

        # Always create initial internal-only binding (strictly private; ai_allowed=False by default)
        init_binding = SourceBinding(
            id=f"sb_{uuid.uuid4().hex[:20]}",
            merchant_id=merchant_id,
            binding_id=f"bnd_{uuid.uuid4().hex[:16]}",
            grant_rev=1,
            source_id=target_source_id,
            version_no=next_version_no,
            product_id=verified_pid,
            context_key="product_source" if verified_pid else "inbox",
            purpose_tags=norm_tags,
            redaction_state=norm_redaction,
            ai_allowed=False,
            rights=["internal_read"],
            allowed_channels=[],
            allowed_locales=[],
            grantor_account=uploaded_by,
            decision="grant",
            reason="初始私有收件",
            request_key=f"init:{cleaned_receipt}"[:128],
            request_digest=req_digest,
        )
        db.add(init_binding)
        await db.commit()
        await db.refresh(sv)
        await db.refresh(init_binding)
    except IntegrityError as exc:
        await db.rollback()
        target_path.unlink(missing_ok=True)
        tmp_path.unlink(missing_ok=True)
        raise HTTPException(status_code=409, detail="收件并发冲突，请查询原回执或刷新后重试") from exc
    except Exception:
        await db.rollback()
        target_path.unlink(missing_ok=True)
        tmp_path.unlink(missing_ok=True)
        raise

    return {
        "receipt": _version_to_dict(sv, bindings=[init_binding], duplicate_candidates=dup_candidates),
        "idempotent_replay": False,
    }


async def get_source_receipt(
    db: AsyncSession,
    *,
    merchant_id: str,
    receipt_key: str,
) -> dict[str, Any]:
    sv = (
        await db.execute(
            select(SourceVersion).where(
                SourceVersion.merchant_id == merchant_id,
                SourceVersion.receipt_key == receipt_key.strip(),
            )
        )
    ).scalar_one_or_none()
    if sv is None:
        raise HTTPException(status_code=404, detail="未找到该收件回执或无权访问")
    b_rows = list(
        (
            await db.execute(
                select(SourceBinding).where(
                    SourceBinding.merchant_id == merchant_id,
                    SourceBinding.source_id == sv.source_id,
                    SourceBinding.version_no == sv.version_no,
                )
            )
        )
        .scalars()
        .all()
    )
    return _version_to_dict(sv, bindings=b_rows)


async def list_merchant_sources(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str | None = None,
    unfiled_only: bool = False,
    purpose_tag: str | None = None,
    include_unfiled: bool = False,
    limit: int | None = None,
    before: str | None = None,
    version_ids: list[str] | None = None,
) -> list[dict[str, Any]]:
    """按稳定的创建时间与原件 ID 分页。仅取本段对应的授权，旧调用仍能读取全量。"""
    v, b = SourceVersion, SourceBinding
    base = select(v).where(v.merchant_id == merchant_id, v.ingest_state != "purged")
    if version_ids is not None:
        base = base.where(v.source_version_id.in_(version_ids))
    base = base.order_by(v.created_at.desc(), v.source_version_id.desc())
    anchor = None
    if before:
        anchor = await db.scalar(select(v).where(v.merchant_id == merchant_id, v.source_version_id == before))
        if not anchor:
            raise HTTPException(404, "收件位置不可用，请刷新后重试")
    tag_filter = (purpose_tag or "").strip().lower()
    results = []
    while True:
        stmt = base
        if anchor is not None:
            stmt = stmt.where(tuple_(v.created_at, v.source_version_id) <
                              tuple_(anchor.created_at, anchor.source_version_id))
        batch = list((await db.scalars(stmt.limit(100))).all())
        if not batch:
            return results
        pairs = [(item.source_id, item.version_no) for item in batch]
        grants = await db.scalars(select(b).where(
            b.merchant_id == merchant_id, tuple_(b.source_id, b.version_no).in_(pairs)))
        by_sv: dict[tuple[str, int], list[SourceBinding]] = {}
        for grant in grants:
            by_sv.setdefault((grant.source_id, grant.version_no), []).append(grant)
        for sv in batch:
            bindings = by_sv.get((sv.source_id, sv.version_no), [])
            latest = [g for g in _latest_bindings_by_id(bindings)
                      if not g.context_key.startswith("gi1:") and g.decision != "revoke"]
            if product_id and not any(g.product_id == product_id or (include_unfiled and g.product_id is None)
                                      for g in latest):
                continue
            if unfiled_only and any(g.product_id is not None for g in latest):
                continue
            if tag_filter and not any(tag_filter in (g.purpose_tags or []) for g in latest):
                continue
            results.append(_version_to_dict(sv, bindings=bindings))
            if limit is not None and len(results) == limit:
                return results
        if len(batch) < 100:
            return results
        anchor = batch[-1]


def _parse_optional_iso(raw: str | datetime | None) -> datetime | None:
    if raw is None:
        return None
    if isinstance(raw, datetime):
        return raw.astimezone(timezone.utc) if raw.tzinfo is not None else raw.replace(tzinfo=timezone.utc)
    s = str(raw).strip()
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        # SQLite 不保存偏移量，写入前先转为 UTC，确保重读与权限截止时刻一致。
        return dt.astimezone(timezone.utc) if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"时间格式无效: {raw}") from exc


async def create_or_update_binding(
    db: AsyncSession,
    *,
    merchant_id: str,
    grantor_account: str,
    source_id: str,
    version_no: int,
    request_key: str,
    decision: BindingDecision,
    binding_id: str | None = None,
    expected_grant_rev: int | None = None,
    product_id: str | None = None,
    context_key: str | None = None,
    purpose_tags: list[str] | None = None,
    redaction_state: str | None = None,
    ai_allowed: bool = False,
    rights: list[str] | None = None,
    allowed_channels: list[str] | None = None,
    allowed_locales: list[str] | None = None,
    permitted_ranges: dict | list | None = None,
    allowed_run_id: str | None = None,
    valid_from: str | datetime | None = None,
    valid_until: str | datetime | None = None,
    reason: str | None = None,
    guide_internal: bool = False,
    defer_commit: bool = False,
) -> dict[str, Any]:
    cleaned_req_key = (request_key or "").strip()
    if not cleaned_req_key or len(cleaned_req_key) > 128:
        raise HTTPException(status_code=400, detail="缺少有效的 request_key")
    if (cleaned_req_key.startswith("gi1:") != guide_internal
            or (context_key or "").strip().startswith("gi1:") != guide_internal):
        raise HTTPException(403, "向导内部许可只能由负责人通过整款采用入口创建")
    if decision not in ALLOWED_DECISIONS:
        raise HTTPException(status_code=400, detail="decision 仅支持 grant / restrict / revoke")

    sv = (
        await db.execute(
            select(SourceVersion).where(
                SourceVersion.merchant_id == merchant_id,
                SourceVersion.source_id == source_id,
                SourceVersion.version_no == version_no,
            ).with_for_update().execution_options(populate_existing=True)
        )
    ).scalar_one_or_none()
    if sv is None:
        raise HTTPException(status_code=404, detail="原件版本不存在或无权访问")

    verified_pid = await _validate_owned_product(db, merchant_id, product_id)
    norm_tags = _normalize_tags(purpose_tags)
    norm_rights = _normalize_rights(rights)
    if redaction_state is not None and redaction_state not in ALLOWED_REDACTION_STATES:
        raise HTTPException(422, detail="请核对原件脱敏状态")
    # 撤销、局部调整允许省略脱敏字段。按指定的历史基线复核，不能默认把待核变成无敏感信息。
    norm_redaction = redaction_state
    if norm_redaction is None:
        query = select(SourceBinding.redaction_state).where(
            SourceBinding.merchant_id == merchant_id, SourceBinding.source_id == source_id,
            SourceBinding.version_no == version_no,
        )
        if binding_id and expected_grant_rev:
            query = query.where(SourceBinding.binding_id == binding_id, SourceBinding.grant_rev == expected_grant_rev)
        else:
            query = query.where(SourceBinding.request_key == f"init:{sv.receipt_key}"[:128])
        norm_redaction = await db.scalar(query) or "not_applicable"

    # Never allow AI processing or public display when sensitive info redaction is pending
    if decision != "revoke" and norm_redaction == "pending" and (ai_allowed or "public_display" in norm_rights):
        raise HTTPException(status_code=422, detail="敏感信息尚未完成脱敏核对，禁止授权交 AI 或对外展示")
    if decision == "revoke":
        ai_allowed = False
        norm_rights = []
    elif not norm_rights:
        norm_rights = ["internal_read"]

    req_digest = _canonical_digest(
        {
            "source_id": source_id,
            "version_no": version_no,
            "binding_id": binding_id,
            "expected_grant_rev": expected_grant_rev,
            **({"allowed_channels": sorted(allowed_channels or []),
                "allowed_locales": sorted(allowed_locales or []),
                "permitted_ranges": permitted_ranges, "allowed_run_id": allowed_run_id,
                "valid_from": _iso(_parse_optional_iso(valid_from)),
                "valid_until": _iso(_parse_optional_iso(valid_until))}
               if guide_internal else {}),
            "product_id": verified_pid,
            "context_key": context_key,
            "purpose_tags": sorted(norm_tags),
            "redaction_state": norm_redaction,
            "ai_allowed": bool(ai_allowed),
            "rights": sorted(norm_rights),
            "decision": decision,
            "reason": (reason or "").strip() or None,
        }
    )

    dup = (
        await db.execute(
            select(SourceBinding).where(
                SourceBinding.merchant_id == merchant_id,
                SourceBinding.request_key == cleaned_req_key,
            )
        )
    ).scalar_one_or_none()
    if dup is not None:
        # 旧摘要缺少部分范围字段。重放时还需对照不可变授权行，兼容历史同键同内容。
        same_scope = (
            sorted(dup.allowed_channels or []) == sorted(allowed_channels or [])
            and sorted(dup.allowed_locales or []) == sorted(allowed_locales or [])
            and _canonical_digest({"ranges": dup.permitted_ranges}) == _canonical_digest({"ranges": permitted_ranges})
            and dup.allowed_run_id == allowed_run_id
            and _parse_optional_iso(dup.valid_from) == _parse_optional_iso(valid_from)
            and _parse_optional_iso(dup.valid_until) == _parse_optional_iso(valid_until)
        )
        if dup.request_digest != req_digest or not same_scope:
            raise HTTPException(status_code=409, detail="同一 request_key 已提交过不同授权内容")
        return {"binding": _binding_to_dict(dup), "idempotent_replay": True, "access_epoch": int(sv.access_epoch)}

    if binding_id and binding_id.strip():
        target_bid = binding_id.strip()
        cur_latest = (
            await db.execute(
                select(SourceBinding)
                .where(SourceBinding.merchant_id == merchant_id, SourceBinding.binding_id == target_bid)
                .order_by(SourceBinding.grant_rev.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if cur_latest is None:
            raise HTTPException(status_code=404, detail="指定的许可绑定不存在")
        if cur_latest.context_key.startswith("gi1:"):
            raise HTTPException(403, "内部派生许可不可单独变更，请修改原始授权")
        if cur_latest.source_id != source_id or int(cur_latest.version_no) != int(version_no):
            raise HTTPException(status_code=409, detail="许可绑定与指定原件版本不匹配")
        if expected_grant_rev is None or expected_grant_rev != int(cur_latest.grant_rev):
            raise HTTPException(
                status_code=409,
                detail=f"许可修订冲突：当前最新修订为 r{cur_latest.grant_rev}，预期 r{expected_grant_rev}",
            )
        # Keep product_id & context_key immutable per binding_id (per data architecture v04)
        eff_pid = cur_latest.product_id
        eff_ctx = cur_latest.context_key
        eff_tags = norm_tags if purpose_tags is not None else list(cur_latest.purpose_tags or [])
        next_rev = int(cur_latest.grant_rev) + 1
    else:
        target_bid = f"bnd_{uuid.uuid4().hex[:16]}"
        eff_pid = verified_pid
        eff_ctx = (context_key or "").strip() or ("product_source" if eff_pid else "inbox")
        eff_tags = norm_tags
        next_rev = 1

    parsed_valid_from = _parse_optional_iso(valid_from)
    parsed_valid_until = _parse_optional_iso(valid_until)
    if parsed_valid_from and parsed_valid_until and parsed_valid_from > parsed_valid_until:
        raise HTTPException(status_code=422, detail="valid_from 不能晚于 valid_until")

    if decision == "revoke":
        sv.access_epoch = int(sv.access_epoch) + 1

    row = SourceBinding(
        id=f"sb_{uuid.uuid4().hex[:20]}",
        merchant_id=merchant_id,
        binding_id=target_bid,
        grant_rev=next_rev,
        source_id=source_id,
        version_no=version_no,
        product_id=eff_pid,
        context_key=eff_ctx,
        purpose_tags=eff_tags,
        redaction_state=norm_redaction,
        ai_allowed=bool(ai_allowed),
        rights=norm_rights,
        allowed_channels=list(allowed_channels or []),
        allowed_locales=list(allowed_locales or []),
        grantor_account=grantor_account,
        decision=decision,
        reason=(reason or "").strip() or None,
        request_key=cleaned_req_key,
        request_digest=req_digest,
        permitted_ranges=permitted_ranges,
        allowed_run_id=allowed_run_id,
        valid_from=parsed_valid_from,
        valid_until=parsed_valid_until,
    )
    db.add(row)
    # Serialize concurrent publish_candidate on the affected product when revoking/restricting
    if eff_pid and decision in ("revoke", "restrict"):
        pm_row = (
            await db.execute(
                select(ProductModel).where(ProductModel.merchant_id == merchant_id, ProductModel.id == eff_pid)
            )
        ).scalar_one_or_none()
        if pm_row is not None:
            pm_row.row_revision = int(pm_row.row_revision or 0) + 1
    if guide_internal or defer_commit:
        await db.flush()
    else:
        await db.commit()
    await db.refresh(row)
    await db.refresh(sv)
    return {"binding": _binding_to_dict(row), "idempotent_replay": False, "access_epoch": int(sv.access_epoch)}


async def activate_reserved_entries(db: AsyncSession, *, merchant_id: str, product_id: str, now: datetime) -> None:
    """由签发事务统一激活本产品的预留入口。已退役的码不再激活。"""
    from sqlalchemy import update
    await db.execute(
        update(ProductEntry).where(
            ProductEntry.merchant_id == merchant_id, ProductEntry.product_id == product_id,
            ProductEntry.status == "reserved", ProductEntry.retired_at.is_(None),
        ).values(status="active", activated_at=func.coalesce(ProductEntry.activated_at, now))
    )


async def create_product_entry(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    token_key: str,
    channel_limit: str | None = None,
    kind: str = "channel_entry",
    expected_event_id: str | None = None,
) -> dict[str, Any]:
    """附加入口只能绑定到本款，不能覆盖主入口或伪造历史别名。"""
    from app.services import official_state_svc as official
    from app.services.sample_scan import lock_product

    if kind != "channel_entry":
        raise HTTPException(422, "主入口与历史别名由系统维护，只能登记附加渠道入口")
    cleaned_tok = normalize_token(token_key)
    if not cleaned_tok or len(cleaned_tok) > 96 or not re.fullmatch(r"[a-z0-9_-]+", cleaned_tok):
        raise HTTPException(status_code=422, detail="入口短码仅支持小写字母、数字、中划线和下划线（1–96 字符）")
    # 与签发、停发竞争同一行。先取锁后读状态，防止错过签发事务的激活。
    await lock_product(db, product_id, merchant_id)
    pm = await db.scalar(select(ProductModel).where(
        ProductModel.merchant_id == merchant_id, ProductModel.id == product_id
    ).execution_options(populate_existing=True))
    if pm is None:
        raise HTTPException(status_code=404, detail="机型不存在或无权访问")
    conflict = "该短码已被永久占用，请核对原入口或换一个短码"
    if await db.scalar(select(ProductEntry.entry_id).where(ProductEntry.token_key == cleaned_tok)):
        raise HTTPException(409, conflict)
    eff_limit = (channel_limit or "").strip() or None
    from app.services.merchant_svc import check_channel_ceiling
    merchant = await db.get(Merchant, merchant_id)
    if (merchant.deploy_config_json or {}).get("channel_ceiling") == "AMAZON_PURE_SUPPORT":
        eff_limit = eff_limit or "AMAZON_PURE_SUPPORT"
        check_channel_ceiling(merchant, eff_limit)
    state = await official.resolve_official_product_state(db, model_id_or_code=pm.id)
    if not state.model or state.model.id != pm.id or state.model.merchant_id != merchant_id:
        raise HTTPException(409, "机型入口归属发生变化，请重新核对")
    is_live = state.status in {"v1_published", "legacy_published"}
    if expected_event_id is not None:
        if (state.status != "v1_published" or state.snapshot is None
                or expected_event_id != pm.state_event_id):
            raise HTTPException(409, "正式版本已变化或暂停，请刷新后再登记")
        if (eff_limit not in official.VALID_CHANNELS
                or eff_limit != official._default_channel_for_model(pm, merchant)
                or not any(official.parse_audience_key(k)["channel"] == eff_limit
                           for k in state.snapshot.public_bundle)):
            raise HTTPException(409, "当前渠道与已签发范围不一致，请核对正式版本")
    now = _now()
    entry = ProductEntry(
        entry_id=f"ent_{uuid.uuid4().hex[:16]}",
        merchant_id=merchant_id,
        product_id=product_id,
        token_key=cleaned_tok,
        kind="channel_entry",
        channel_limit=eff_limit,
        status="active" if is_live else "reserved",
        activated_at=now if is_live else None,
    )
    db.add(entry)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, conflict) from exc
    await db.refresh(entry)
    return {
        "entry_id": entry.entry_id,
        "product_id": entry.product_id,
        "token_key": entry.token_key,
        "kind": entry.kind,
        "channel_limit": entry.channel_limit,
        "status": entry.status,
        "activated_at": _iso(entry.activated_at),
    }


async def read_private_source_bytes(
    db: AsyncSession,
    *,
    merchant_id: str,
    source_version_id: str,
) -> tuple[SourceVersion, bytes]:
    """Read private bytes with integrity verification; missing/corrupt files are quarantined immediately (A18)."""
    sv = (
        await db.execute(
            select(SourceVersion).where(
                SourceVersion.source_version_id == source_version_id,
                SourceVersion.merchant_id == merchant_id,
            )
        )
    ).scalar_one_or_none()
    if sv is None:
        raise HTTPException(status_code=404, detail="原件不存在或无权访问")
    if sv.ingest_state != "ready":
        raise HTTPException(status_code=409, detail=f"原件当前状态为 {sv.ingest_state}，暂不可下载")

    path = _resolve_blob_path(sv.blob_ref)
    if path is None or not path.is_file():
        sv.ingest_state = "quarantined"
        sv.blocked_at = _now()
        sv.access_epoch = int(sv.access_epoch) + 1
        await db.commit()
        raise HTTPException(status_code=409, detail="检测到原件文件缺失，已自动隔离并停止相关用途，请重新上传")

    raw = path.read_bytes()
    if len(raw) != int(sv.bytes) or _sha256_hex(raw) != sv.digest:
        sv.ingest_state = "quarantined"
        sv.blocked_at = _now()
        sv.access_epoch = int(sv.access_epoch) + 1
        await db.commit()
        raise HTTPException(status_code=409, detail="检测到原件字节摘要异常，已自动隔离并停止相关用途")

    return sv, raw
