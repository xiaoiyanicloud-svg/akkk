from __future__ import annotations

from collections.abc import AsyncIterator
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


class Base(DeclarativeBase):
    pass


engine: AsyncEngine = create_async_engine(
    settings.database_url,
    echo=False,
    future=True,
    pool_pre_ping=True,
)

if settings.database_url.startswith("sqlite"):
    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncIterator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        yield session


_COLUMN_MIGRATIONS: tuple[tuple[str, str, str, str], ...] = (
    ("merchants", "notify_webhook_url", "VARCHAR(512)", "VARCHAR(512)"),
    ("merchants", "contact_wechat", "VARCHAR(64)", "VARCHAR(64)"),
    ("merchants", "deploy_config_json", "JSON", "JSONB"),
    ("merchant_users", "is_active", "BOOLEAN NOT NULL DEFAULT 1", "BOOLEAN NOT NULL DEFAULT TRUE"),
    ("claim_tickets", "verified_by", "VARCHAR(64)", "VARCHAR(64)"),
    ("claim_tickets", "ai_audit_note", "TEXT", "TEXT"),
    ("claim_tickets", "device_fp_hash", "VARCHAR(64)", "VARCHAR(64)"),
    ("claim_tickets", "spare_part_cost", "FLOAT NOT NULL DEFAULT 0.0", "DOUBLE PRECISION NOT NULL DEFAULT 0.0"),
    ("claim_tickets", "return_loss_avoided", "FLOAT NOT NULL DEFAULT 0.0", "DOUBLE PRECISION NOT NULL DEFAULT 0.0"),
    (
        "claim_tickets",
        "outcome",
        "VARCHAR(32) NOT NULL DEFAULT 'UNVERIFIED'",
        "VARCHAR(32) NOT NULL DEFAULT 'UNVERIFIED'",
    ),
    ("telemetry_events", "device_fp_hash", "VARCHAR(64)", "VARCHAR(64)"),
)

_INDEX_MIGRATIONS: tuple[str, ...] = (
    "CREATE INDEX IF NOT EXISTS idx_telemetry_merchant_device ON telemetry_events (merchant_id, device_fp_hash)",
    "CREATE INDEX IF NOT EXISTS idx_claims_merchant_device ON claim_tickets (merchant_id, device_fp_hash, created_at)",
)


async def init_db_tables(target_engine: AsyncEngine | None = None) -> None:
    import app.models.db_models  # noqa: F401

    db_engine = target_engine or engine
    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        dialect = conn.dialect.name
        if dialect == "sqlite":
            cols_by_table: dict[str, set[str]] = {}
            for table, col, sqlite_def, _pg_def in _COLUMN_MIGRATIONS:
                if table not in cols_by_table:
                    res = await conn.execute(text(f"PRAGMA table_info({table})"))
                    cols_by_table[table] = {row[1] for row in res.fetchall()}
                if col not in cols_by_table[table]:
                    await conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {sqlite_def}"))
                    cols_by_table[table].add(col)
        elif dialect == "postgresql":
            for table, col, _sqlite_def, pg_def in _COLUMN_MIGRATIONS:
                await conn.execute(text(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {col} {pg_def}"))

        for idx_sql in _INDEX_MIGRATIONS:
            await conn.execute(text(idx_sql))
