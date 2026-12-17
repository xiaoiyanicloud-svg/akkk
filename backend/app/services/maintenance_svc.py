from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import UPLOAD_DIR
from app.models.db_models import ClaimTicket, Merchant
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
