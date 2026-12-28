from __future__ import annotations

import asyncio

from sqlalchemy import text

from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine, init_db_tables
from app.data.generate_demo_assets import ensure_demo_assets
from app.services.seed_svc import seed_default_merchants_if_empty

_BOOTSTRAP_LOCK_ID = 88421000


async def run_bootstrap() -> None:
    """Run one-time asset generation, schema migration, and seed initialization safely before workers start."""
    if settings.load_demo_data and settings.ops_environment != "field":
        ensure_demo_assets()
    is_pg = engine.dialect.name == "postgresql"
    if is_pg:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT pg_advisory_lock(:lock_id)"), {"lock_id": _BOOTSTRAP_LOCK_ID})
            try:
                await init_db_tables()
                async with AsyncSessionLocal() as db:
                    if settings.load_demo_data and settings.ops_environment != "field":
                        await seed_default_merchants_if_empty(db)
            finally:
                await conn.execute(text("SELECT pg_advisory_unlock(:lock_id)"), {"lock_id": _BOOTSTRAP_LOCK_ID})
    else:
        await init_db_tables()
        async with AsyncSessionLocal() as db:
            if settings.load_demo_data and settings.ops_environment != "field":
                await seed_default_merchants_if_empty(db)
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(run_bootstrap())
