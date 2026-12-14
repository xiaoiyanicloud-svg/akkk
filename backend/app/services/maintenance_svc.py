from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import UPLOAD_DIR
from app.models.db_models import InspectLog


async def purge_expired_inspect_images(db: AsyncSession, *, now: datetime | None = None) -> dict[str, int]:
    """Delete un-bound inspect photos past 72h retention while preserving any photo bound to a Voucher."""
    cutoff = now or datetime.now(timezone.utc)
    stmt = select(InspectLog).where(
        InspectLog.raw_purged.is_(False),
        InspectLog.bound_to_voucher.is_(False),
        InspectLog.purge_after <= cutoff,
    )
    res = await db.execute(stmt)
    rows = list(res.scalars().all())

    deleted_files = 0
    for rec in rows:
        img_path = UPLOAD_DIR / rec.raw_image_key
        if img_path.is_file():
            img_path.unlink(missing_ok=True)
            deleted_files += 1
        rec.raw_purged = True

    if rows:
        await db.commit()

    return {"purged_records": len(rows), "deleted_files": deleted_files}
