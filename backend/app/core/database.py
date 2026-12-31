from __future__ import annotations

from collections.abc import AsyncIterator
from sqlalchemy import event, inspect, text
from sqlalchemy.schema import CreateTable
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
    **({"connect_args": {"timeout": 15}} if settings.database_url.startswith("sqlite") else {}),
)

if settings.database_url.startswith("sqlite"):
    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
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
    ("product_models", "draft_revision", "INTEGER NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
    ("product_models", "row_revision", "INTEGER NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
    ("product_models", "state_event_id", "VARCHAR(64)", "VARCHAR(64)"),
    ("product_models", "read_mode", "VARCHAR(16) NOT NULL DEFAULT 'legacy'", "VARCHAR(16) NOT NULL DEFAULT 'legacy'"),
    ("merchants", "policy_epoch", "INTEGER NOT NULL DEFAULT 1", "INTEGER NOT NULL DEFAULT 1"),
    ("telemetry_events", "publication_id", "VARCHAR(64)", "VARCHAR(64)"),
    ("telemetry_events", "audience_key", "VARCHAR(128)", "VARCHAR(128)"),
    ("telemetry_events", "task_ref", "VARCHAR(64)", "VARCHAR(64)"),
    ("telemetry_events", "result_basis", "VARCHAR(64)", "VARCHAR(64)"),
    ("telemetry_events", "client_event_id", "VARCHAR(128)", "VARCHAR(128)"),
    ("claim_tickets", "outcome_at", "DATETIME", "TIMESTAMPTZ"),
    ("claim_tickets", "publication_id", "VARCHAR(64)", "VARCHAR(64)"),
    ("claim_tickets", "audience_key", "VARCHAR(128)", "VARCHAR(128)"),
    ("claim_tickets", "part_ref", "VARCHAR(64)", "VARCHAR(64)"),
    ("claim_tickets", "bundle_ref", "VARCHAR(64)", "VARCHAR(64)"),
    ("claim_tickets", "policy_ref", "VARCHAR(64)", "VARCHAR(64)"),
    ("claim_tickets", "handoff_summary", "TEXT", "TEXT"),
    ("claim_tickets", "consent_at", "DATETIME", "TIMESTAMPTZ"),
    ("claim_tickets", "financial_basis", "JSON", "JSONB"),
)

_INDEX_MIGRATIONS: tuple[str, ...] = (
    "CREATE INDEX IF NOT EXISTS idx_telemetry_merchant_device ON telemetry_events (merchant_id, device_fp_hash)",
    "CREATE INDEX IF NOT EXISTS idx_claims_merchant_device ON claim_tickets (merchant_id, device_fp_hash, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_product_entries_lookup ON product_entries (merchant_id, product_id, status)",
    "CREATE INDEX IF NOT EXISTS idx_source_versions_digest ON source_versions (merchant_id, digest, bytes)",
    "CREATE INDEX IF NOT EXISTS idx_source_versions_state ON source_versions (merchant_id, ingest_state, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_source_bindings_source ON source_bindings (merchant_id, source_id, version_no, product_id)",
    "CREATE INDEX IF NOT EXISTS idx_source_bindings_ctx ON source_bindings (merchant_id, product_id, context_key, grant_rev)",
    "CREATE UNIQUE INDEX IF NOT EXISTS uq_source_bindings_product_rev ON source_bindings (merchant_id, product_id, binding_id, grant_rev)",
    "CREATE INDEX IF NOT EXISTS idx_profile_items_kind ON profile_items (merchant_id, product_id, item_kind, archived_at)",
    "CREATE INDEX IF NOT EXISTS idx_profile_items_owner ON profile_items (merchant_id, product_id, owner_item_id)",
    "CREATE INDEX IF NOT EXISTS idx_item_revisions_draft ON item_revisions (merchant_id, product_id, draft_revision)",
    "CREATE INDEX IF NOT EXISTS idx_item_revisions_change ON item_revisions (merchant_id, product_id, change_id)",
    "CREATE INDEX IF NOT EXISTS idx_revision_refs_target ON revision_refs (merchant_id, product_id, target_id, target_rev, role)",
    "CREATE INDEX IF NOT EXISTS idx_evidence_links_target ON evidence_links (merchant_id, product_id, item_id, rev, field_code, member_key)",
    "CREATE INDEX IF NOT EXISTS idx_evidence_links_binding ON evidence_links (merchant_id, binding_id, grant_rev)",
    "CREATE INDEX IF NOT EXISTS idx_review_decisions_lookup ON review_decisions (merchant_id, product_id, item_id, rev, field_code, member_key, duty, round_no)",
    "CREATE INDEX IF NOT EXISTS idx_review_decisions_supersedes ON review_decisions (merchant_id, product_id, supersedes_id)",
    "CREATE INDEX IF NOT EXISTS idx_review_decisions_carried ON review_decisions (merchant_id, product_id, carried_from_id)",
    "CREATE INDEX IF NOT EXISTS idx_review_decisions_group ON review_decisions (merchant_id, product_id, group_id)",
    "CREATE INDEX IF NOT EXISTS idx_release_snapshots_base ON release_snapshots (merchant_id, product_id, base_event_id, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_release_members_item ON release_members (merchant_id, product_id, item_id, rev, snapshot_id)",
    "CREATE INDEX IF NOT EXISTS idx_release_members_interaction ON release_members (merchant_id, product_id, snapshot_id, audience_key, interaction_key)",
    "CREATE INDEX IF NOT EXISTS idx_release_checks_lookup ON release_checks (merchant_id, product_id, snapshot_id, audience_key, case_key, checked_at)",
    "CREATE INDEX IF NOT EXISTS idx_publications_snapshot ON publications (merchant_id, product_id, snapshot_id)",
    "CREATE INDEX IF NOT EXISTS idx_extraction_chunks_lease ON extraction_chunks (merchant_id, state, lease_until)",
    "CREATE INDEX IF NOT EXISTS idx_extraction_chunks_binding ON extraction_chunks (merchant_id, binding_id, grant_rev, run_id)",
    "CREATE INDEX IF NOT EXISTS idx_telemetry_pub ON telemetry_events (merchant_id, model_id, publication_id, created_at)",
    "CREATE UNIQUE INDEX IF NOT EXISTS uq_telemetry_client_event ON telemetry_events (merchant_id, model_id, client_event_id)",
    "CREATE INDEX IF NOT EXISTS idx_claims_merchant_verified_outcome ON claim_tickets (merchant_id, model_id, verified_at, outcome)",
)


async def _scope_product_codes(db_engine: AsyncEngine) -> None:
    # Printed entry tokens and product IDs stay byte-for-byte identical.
    async with db_engine.connect() as conn:
        if conn.dialect.name == "sqlite":
            entries = (await conn.exec_driver_sql("PRAGMA index_list(product_models)")).all()
            legacy_indexes: list[tuple[str, str]] = []
            for entry in entries:
                if not entry[2] or entry[3] == "pk":
                    continue
                index_name = str(entry[1]).replace('"', '""')
                cols = (await conn.exec_driver_sql(f'PRAGMA index_info("{index_name}")')).all()
                if [row[2] for row in cols] == ["code"]:
                    legacy_indexes.append((index_name, entry[3]))
            await conn.commit()
            inline = any(origin == "u" for _, origin in legacy_indexes)
            if inline:
                # SQLite requires rewriting the table to remove an inline UNIQUE.
                # Disable FK cascades only on this connection, then validate before committing.
                await conn.exec_driver_sql("PRAGMA foreign_keys=OFF")
                await conn.commit()
            try:
                await conn.exec_driver_sql("BEGIN IMMEDIATE")
                if inline:
                    table = Base.metadata.tables["product_models"]
                    stored = (await conn.exec_driver_sql("PRAGMA table_info(product_models)")).all()
                    if {c[1] for c in stored} != {c.name for c in table.columns}:
                        raise RuntimeError("Unexpected columns in product_models, cannot migrate automatically")
                    extras = (await conn.exec_driver_sql(
                        "SELECT name, sql FROM sqlite_master "
                        "WHERE tbl_name='product_models' AND type IN ('index','trigger') AND sql IS NOT NULL"
                    )).all()
                    excluded = {name for name, _ in legacy_indexes}
                    ddl = str(CreateTable(table).compile(dialect=conn.dialect)).replace(
                        "CREATE TABLE product_models", "CREATE TABLE product_models_scope_upgrade", 1,
                    )
                    await conn.exec_driver_sql(ddl)
                    columns = ", ".join(c.name for c in table.columns)
                    await conn.exec_driver_sql(
                        f"INSERT INTO product_models_scope_upgrade ({columns}) SELECT {columns} FROM product_models"
                    )
                    await conn.exec_driver_sql("DROP TABLE product_models")
                    await conn.exec_driver_sql("ALTER TABLE product_models_scope_upgrade RENAME TO product_models")
                    for name, sql in extras:
                        if name.replace('"', '""') not in excluded:
                            await conn.exec_driver_sql(sql)
                    if (await conn.exec_driver_sql("PRAGMA foreign_key_check")).first():
                        raise RuntimeError("Foreign key validation failed after product code migration")
                else:
                    for name, _ in legacy_indexes:
                        await conn.exec_driver_sql(f'DROP INDEX IF EXISTS "{name}"')
                await conn.exec_driver_sql(
                    "CREATE UNIQUE INDEX IF NOT EXISTS uq_product_merchant_code ON product_models (merchant_id, lower(code))"
                )
                await conn.commit()
            except BaseException:
                await conn.rollback()
                raise
            finally:
                if inline:
                    await conn.exec_driver_sql("PRAGMA foreign_keys=ON")
                    await conn.commit()
        elif conn.dialect.name == "postgresql":
            def old_unique(sync_conn):
                inspector = inspect(sync_conn)
                return (
                    [c["name"] for c in inspector.get_unique_constraints("product_models") if c["column_names"] == ["code"]],
                    [i["name"] for i in inspector.get_indexes("product_models")
                     if i["unique"] and i["column_names"] == ["code"] and not i.get("duplicates_constraint")],
                )
            constraints, indexes = await conn.run_sync(old_unique)
            quote_name = conn.dialect.identifier_preparer.quote
            for name in constraints:
                await conn.exec_driver_sql(f"ALTER TABLE product_models DROP CONSTRAINT IF EXISTS {quote_name(name)}")
            for name in indexes:
                await conn.exec_driver_sql(f"DROP INDEX IF EXISTS {quote_name(name)}")
            await conn.exec_driver_sql(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_product_merchant_code ON product_models (merchant_id, lower(code))"
            )
            await conn.commit()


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

        # Idempotent backfill: any model with a V1 pointer or publication history
        # stays in read_mode='v1' and never falls back to legacy config_json.
        await conn.execute(
            text(
                "UPDATE product_models SET read_mode = 'v1' "
                "WHERE read_mode != 'v1' AND ("
                "  state_event_id IS NOT NULL "
                "  OR EXISTS (SELECT 1 FROM publications p WHERE p.product_id = product_models.id)"
                ")"
            )
        )
    await _scope_product_codes(db_engine)
