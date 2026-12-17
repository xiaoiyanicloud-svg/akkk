"""72-hour privacy cleanup CLI for unbound consumer upload photos."""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import AsyncSessionLocal, init_db_tables
from app.services.maintenance_svc import purge_expired_unbound_uploads


async def _run(hours: int) -> None:
    await init_db_tables()
    async with AsyncSessionLocal() as db:
        summary = await purge_expired_unbound_uploads(db, retention_hours=hours)
        print(f"Purge completed: {summary}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean up expired unbound upload photos")
    parser.add_argument("--hours", type=int, default=72, help="Retention hours before un-bound photos are deleted")
    args = parser.parse_args()
    asyncio.run(_run(args.hours))


if __name__ == "__main__":
    main()
