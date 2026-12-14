"""72-hour privacy cleanup CLI for unbound consumer inspection photos."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import AsyncSessionLocal
from app.services.maintenance_svc import purge_expired_inspect_images


async def _run() -> None:
    async with AsyncSessionLocal() as db:
        summary = await purge_expired_inspect_images(db)
        print(f"Purge completed: {summary}")


if __name__ == "__main__":
    asyncio.run(_run())
