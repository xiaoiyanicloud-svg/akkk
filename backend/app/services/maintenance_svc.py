from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import GENERATED_CDN_DIR, UPLOAD_DIR
from app.models.db_models import ClaimTicket, ItemRevision, Merchant, ProductModel, ReleaseSnapshot
from app.services import guide_materials
from app.services.merchant_svc import BEIJING_TZ, push_merchant_weekly_report


async def purge_expired_unbound_uploads(
    db: AsyncSession,
    *,
    retention_hours: int = 72,
    now: datetime | None = None,
    upload_dir: Path | None = None,
) -> dict[str, int]:
    """Delete un-bound upload photos older than `retention_hours` while preserving claim-bound evidence."""
    target_dir = upload_dir or UPLOAD_DIR
    if not target_dir.exists():
        return {"scanned_files": 0, "preserved_bound": 0, "deleted_files": 0, "freed_bytes": 0}

    rows = (await db.execute(select(ClaimTicket.photo_url))).all()
    bound_names = {
        Path(str(row[0]).strip()).name
        for row in rows
        if row[0] and str(row[0]).strip().startswith("/uploads/")
    }

    current_dt = now or datetime.now(timezone.utc)
    if current_dt.tzinfo is None:
        current_dt = current_dt.replace(tzinfo=timezone.utc)
    cutoff_ts = (current_dt - timedelta(hours=retention_hours)).timestamp()

    scanned_files = 0
    preserved_bound = 0
    deleted_files = 0
    freed_bytes = 0

    for item in target_dir.iterdir():
        if not item.is_file():
            continue
        scanned_files += 1
        if item.name in bound_names:
            preserved_bound += 1
            continue
        try:
            stat = item.stat()
            if stat.st_mtime <= cutoff_ts:
                size = stat.st_size
                item.unlink(missing_ok=True)
                deleted_files += 1
                freed_bytes += size
        except OSError:
            continue

    return {
        "scanned_files": scanned_files,
        "preserved_bound": preserved_bound,
        "deleted_files": deleted_files,
        "freed_bytes": freed_bytes,
    }


def _collect_cdn_merchant_refs(value: Any, refs: set[str]) -> None:
    if isinstance(value, dict):
        for v in value.values():
            _collect_cdn_merchant_refs(v, refs)
    elif isinstance(value, list):
        for item in value:
            _collect_cdn_merchant_refs(item, refs)
    elif isinstance(value, str):
        raw = value.strip()
        if raw.startswith("/cdn/merchant/"):
            rel = raw.removeprefix("/cdn/merchant/").split("?", 1)[0].split("#", 1)[0]
            if rel and ".." not in Path(rel).parts:
                refs.add(rel.replace("\\", "/"))


async def purge_expired_unbound_merchant_media(
    db: AsyncSession,
    *,
    retention_hours: int = 72,
    now: datetime | None = None,
    cdn_dir: Path | None = None,
) -> dict[str, int]:
    """Delete unreferenced /cdn/merchant/ files older than `retention_hours`."""
    import shutil

    merchant_root = (cdn_dir or GENERATED_CDN_DIR) / "merchant"
    if not merchant_root.exists():
        return {"scanned_files": 0, "preserved_bound": 0, "deleted_files": 0, "freed_bytes": 0, "removed_trash_dirs": 0}

    rows = (await db.execute(select(ProductModel.config_json))).all()
    bound_refs: set[str] = set()
    for (cfg,) in rows:
        if cfg:
            _collect_cdn_merchant_refs(cfg, bound_refs)

    # E7 hardening: also preserve media referenced by V1.0 T11 revisions & T15 snapshots
    ir_rows = (await db.execute(select(ItemRevision.payload))).all()
    for (payload,) in ir_rows:
        if payload:
            _collect_cdn_merchant_refs(payload, bound_refs)

    snap_rows = (await db.execute(select(ReleaseSnapshot.public_bundle, ReleaseSnapshot.media_manifest))).all()
    for pub_bundle, media_manifest in snap_rows:
        if pub_bundle:
            _collect_cdn_merchant_refs(pub_bundle, bound_refs)
        if media_manifest:
            _collect_cdn_merchant_refs(media_manifest, bound_refs)

    current_dt = now or datetime.now(timezone.utc)
    if current_dt.tzinfo is None:
        current_dt = current_dt.replace(tzinfo=timezone.utc)
    cutoff_ts = (current_dt - timedelta(hours=retention_hours)).timestamp()

    scanned_files = 0
    preserved_bound = 0
    deleted_files = 0
    freed_bytes = 0

    for item in merchant_root.rglob("*"):
        if not item.is_file():
            continue
        scanned_files += 1
        rel_posix = item.relative_to(merchant_root).as_posix()
        if rel_posix in bound_refs:
            preserved_bound += 1
            continue
        try:
            stat = item.stat()
            if stat.st_mtime <= cutoff_ts:
                size = stat.st_size
                item.unlink(missing_ok=True)
                deleted_files += 1
                freed_bytes += size
        except OSError:
            continue

    # Also sweep any stale .removed-* trash directories left by interrupted guide material deletions.
    removed_trash_dirs = 0
    if guide_materials.MATERIAL_ROOT.exists():
        for entry in guide_materials.MATERIAL_ROOT.glob(".removed-*"):
            try:
                if entry.is_dir() and entry.stat().st_mtime <= cutoff_ts:
                    shutil.rmtree(entry)
                    removed_trash_dirs += 1
            except OSError:
                continue

    return {
        "scanned_files": scanned_files,
        "preserved_bound": preserved_bound,
        "deleted_files": deleted_files,
        "freed_bytes": freed_bytes,
        "removed_trash_dirs": removed_trash_dirs,
    }


async def run_scheduled_weekly_reports(
    db: AsyncSession,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Send Monday >=09:00 (Asia/Shanghai) weekly savings reports idempotently."""
    cur_utc = now or datetime.now(timezone.utc)
    if cur_utc.tzinfo is None:
        cur_utc = cur_utc.replace(tzinfo=timezone.utc)
    bj_now = cur_utc.astimezone(BEIJING_TZ)

    # Monday = 0, push once on or after 09:00 Beijing time
    if bj_now.weekday() != 0 or bj_now.hour < 9:
        return {"ran": False, "reason": "not_monday_window", "sent": 0, "skipped": 0}

    is_pg = db.bind is not None and db.bind.dialect.name == "postgresql"
    locked = False
    if is_pg:
        lock_res = await db.execute(text("SELECT pg_try_advisory_lock(88421001)"))
        locked = bool(lock_res.scalar())
        if not locked:
            return {"ran": False, "reason": "worker_lock_busy", "sent": 0, "skipped": 0}

    merchants = list(
        (
            await db.execute(
                select(Merchant).where(
                    Merchant.notify_webhook_url.is_not(None),
                    Merchant.notify_webhook_url != "",
                )
            )
        )
        .scalars()
        .all()
    )

    sent = 0
    skipped = 0
    errors = 0
    try:
        for merchant in merchants:
            try:
                res = await push_merchant_weekly_report(db, merchant=merchant, force=False, now=cur_utc)
                if res.get("skipped"):
                    skipped += 1
                elif res.get("ok"):
                    sent += 1
                else:
                    errors += 1
            except Exception:
                await db.rollback()
                errors += 1
    finally:
        if is_pg and locked:
            await db.execute(text("SELECT pg_advisory_unlock(88421001)"))

    return {"ran": True, "sent": sent, "skipped": skipped, "errors": errors}
