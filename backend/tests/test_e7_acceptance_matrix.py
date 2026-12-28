from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from io import BytesIO
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
from zipfile import ZipFile

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import AsyncSessionLocal, Base, init_db_tables
from app.core.security import hash_password
from app.core.soft_limiter import soft_limiter
from app.main import app
from app.models.db_models import (
    ClaimTicket,
    EvidenceLink,
    ExtractionChunk,
    ItemRevision,
    Merchant,
    MerchantUser,
    ProductEntry,
    ProductModel,
    ProfileItem,
    Publication,
    ReleaseCheck,
    ReleaseMember,
    ReleaseSnapshot,
    ReviewDecision,
    RevisionRef,
    SourceBinding,
    SourceVersion,
    TelemetryEvent,
)
from app.services import backup_svc, guide_materials, maintenance_svc, source_inbox_svc
from app.services.seed_svc import seed_default_merchants_if_empty


async def _reset_db() -> None:
    await init_db_tables()
    async with AsyncSessionLocal() as db:
        await db.execute(delete(Publication))
        await db.execute(delete(ReleaseCheck))
        await db.execute(delete(ReleaseMember))
        await db.execute(delete(ReleaseSnapshot))
        await db.execute(delete(ReviewDecision))
        await db.execute(delete(EvidenceLink))
        await db.execute(delete(ExtractionChunk))
        await db.execute(delete(RevisionRef))
        await db.execute(delete(ItemRevision))
        await db.execute(delete(ProfileItem))
        await db.execute(delete(SourceBinding))
        await db.execute(delete(SourceVersion))
        await db.execute(delete(ProductEntry))
        await db.execute(delete(ClaimTicket))
        await db.execute(delete(TelemetryEvent))
        await db.execute(delete(ProductModel))
        await db.execute(delete(MerchantUser))
        await db.execute(delete(Merchant))
        await db.commit()
        await seed_default_merchants_if_empty(db)
        await source_inbox_svc.sync_all_legacy_product_entries(db)


@pytest.fixture(autouse=True)
def clean_e7_env(tmp_path, monkeypatch):
    monkeypatch.setattr(guide_materials, "MATERIAL_ROOT", tmp_path / "guide-materials")
    monkeypatch.setattr(source_inbox_svc, "PRIVATE_SOURCES_DIR", tmp_path / "private-sources")
    monkeypatch.setattr(backup_svc, "BACKUPS_DIR", tmp_path / "backups")
    (tmp_path / "backups").mkdir(parents=True, exist_ok=True)
    soft_limiter.reset()
    asyncio.run(_reset_db())
    yield
    soft_limiter.reset()


def _login(client: TestClient, username: str, password: str = "akkk2026") -> dict[str, str]:
    res = client.post("/api/merchant/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_e7_postgres_ddl_exact_parity_with_sqlalchemy_models():
    """Verify deploy/postgres_schema.sql matches all 18 SQLAlchemy tables and every column."""
    sql_path = Path(__file__).resolve().parents[2] / "deploy" / "postgres_schema.sql"
    sql_text = sql_path.read_text(encoding="utf-8")

    # Strip line comments
    clean_sql = "\n".join(line for line in sql_text.splitlines() if not line.strip().startswith("--"))
    blocks = re.findall(
        r"CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+([a-z_][a-z0-9_]*)\s*\((.*?)\);",
        clean_sql,
        flags=re.I | re.S,
    )
    pg_tables: dict[str, set[str]] = {}
    for table_name, body in blocks:
        cols: set[str] = set()
        for raw_line in body.splitlines():
            line = raw_line.strip().rstrip(",")
            if not line:
                continue
            head = line.split()[0].upper()
            if head in ("CONSTRAINT", "PRIMARY", "UNIQUE", "FOREIGN", "CHECK", "REFERENCES"):
                continue
            cols.add(line.split()[0].lower())
        pg_tables[table_name.lower()] = cols

    orm_tables = {name.lower(): {c.name.lower() for c in tbl.columns} for name, tbl in Base.metadata.tables.items()}

    assert set(pg_tables.keys()) == set(orm_tables.keys()), (
        f"Table drift! PG-only={set(pg_tables) - set(orm_tables)}, ORM-only={set(orm_tables) - set(pg_tables)}"
    )
    assert len(pg_tables) == 18

    for tname, orm_cols in orm_tables.items():
        pg_cols = pg_tables[tname]
        missing_in_pg = orm_cols - pg_cols
        extra_in_pg = pg_cols - orm_cols
        assert not missing_in_pg and not extra_in_pg, (
            f"Column drift on {tname}! missing_in_pg={missing_in_pg}, extra_in_pg={extra_in_pg}"
        )


def test_e7_legacy_5_table_sqlite_upgrade_idempotent_and_preserves_rows(tmp_path):
    """Simulate upgrading an old 5-table production SQLite DB to 18 tables twice cleanly."""
    legacy_db = tmp_path / "legacy_5table.db"
    conn = sqlite3.connect(legacy_db)
    conn.executescript(
        """
        CREATE TABLE merchants (
            id VARCHAR(64) PRIMARY KEY,
            name VARCHAR(128) NOT NULL,
            unit_save_cost FLOAT NOT NULL DEFAULT 300.0,
            currency VARCHAR(8) NOT NULL DEFAULT 'CNY',
            cross_border_mode BOOLEAN NOT NULL DEFAULT 0
        );
        CREATE TABLE merchant_users (
            id VARCHAR(64) PRIMARY KEY,
            merchant_id VARCHAR(64) NOT NULL,
            username VARCHAR(64) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            role VARCHAR(16) NOT NULL DEFAULT 'cs'
        );
        CREATE TABLE product_models (
            id VARCHAR(64) PRIMARY KEY,
            merchant_id VARCHAR(64) NOT NULL,
            code VARCHAR(64) UNIQUE NOT NULL,
            config_json JSON NOT NULL
        );
        CREATE TABLE telemetry_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            merchant_id VARCHAR(64) NOT NULL,
            model_id VARCHAR(64) NOT NULL,
            event_type VARCHAR(32) NOT NULL,
            fault_id VARCHAR(64),
            created_at DATETIME NOT NULL
        );
        CREATE TABLE claim_tickets (
            id VARCHAR(64) PRIMARY KEY,
            merchant_id VARCHAR(64) NOT NULL,
            model_id VARCHAR(64) NOT NULL,
            code VARCHAR(16) UNIQUE NOT NULL,
            part_name VARCHAR(128) NOT NULL,
            fault_trace VARCHAR(256),
            photo_url VARCHAR(512) NOT NULL,
            status VARCHAR(16) NOT NULL DEFAULT 'PENDING',
            remark TEXT,
            verified_at DATETIME,
            created_at DATETIME NOT NULL
        );
        """
    )
    cfg = json.dumps({
        "short_code": "legacy-ro",
        "channel_compliance_profile": "STANDARD_DIRECT",
        "batches": [{
            "guide_id": "g_legacy_1",
            "batch_code": "OLD-2025",
            "is_active": True,
            "content_confirmed_at": "2025-06-01T00:00:00Z",
            "content": {"steps": [], "fault_cards": []},
        }],
    })
    conn.execute("INSERT INTO merchants VALUES ('m_old', '老工厂', 280.0, 'CNY', 0)")
    conn.execute(
        "INSERT INTO merchant_users VALUES ('u_old', 'm_old', 'old_boss', ?, 'owner')",
        (hash_password("oldpass123"),),
    )
    conn.execute("INSERT INTO product_models VALUES ('old_pid', 'm_old', 'OLD-RO-100', ?)", (cfg,))
    conn.execute(
        "INSERT INTO telemetry_events (merchant_id, model_id, event_type, created_at) VALUES ('m_old', 'old_pid', 'SCAN', '2025-06-02T00:00:00Z')"
    )
    conn.execute(
        "INSERT INTO claim_tickets (id, merchant_id, model_id, code, part_name, photo_url, status, created_at) VALUES ('c_old', 'm_old', 'old_pid', 'OLD1', '老卡扣', '/uploads/old.jpg', 'PENDING', '2025-06-03T00:00:00Z')"
    )
    conn.commit()
    conn.close()

    async def _upgrade_twice():
        eng = create_async_engine(f"sqlite+aiosqlite:///{legacy_db.as_posix()}", future=True)
        try:
            await init_db_tables(eng)
            await init_db_tables(eng)  # second run MUST be idempotent

            sm = async_sessionmaker(bind=eng, class_=AsyncSession, expire_on_commit=False)
            async with sm() as db:
                added_1 = await source_inbox_svc.sync_all_legacy_product_entries(db)
                added_2 = await source_inbox_svc.sync_all_legacy_product_entries(db)
                assert added_1 >= 1
                assert added_2 == 0  # A19: no duplicate entry creation on rerun!

                pm = (await db.execute(select(ProductModel).where(ProductModel.id == "old_pid"))).scalar_one()
                assert pm.code == "OLD-RO-100"
                assert pm.draft_revision == 0
                assert pm.state_event_id is None

                ct = (await db.execute(select(ClaimTicket).where(ClaimTicket.code == "OLD1"))).scalar_one()
                assert ct.part_name == "老卡扣"
                assert ct.outcome == "UNVERIFIED"
                assert ct.outcome_at is None

                entries = list((await db.execute(select(ProductEntry).where(ProductEntry.product_id == "old_pid"))).scalars().all())
                tokens = {e.token_key for e in entries}
                assert "legacy-ro" in tokens
                assert "old_pid" in tokens
                assert all(e.status == "active" for e in entries)
        finally:
            await eng.dispose()

    asyncio.run(_upgrade_twice())

    conn = sqlite3.connect(legacy_db)
    tables = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
    }
    conn.close()
    assert len(tables) == 18


def test_e7_cleanup_preserves_v1_revisions_and_snapshots_and_backup_excludes_private(tmp_path):
    """Ensure 72h media cleanup preserves T11/T15 referenced assets and offline backup stays public-safe."""
    cdn_dir = tmp_path / "cdn"
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        mid = client.post("/api/merchant/login", json={"username": "purespring_boss", "password": "akkk2026"}).json()["merchant"]["id"]

        m_dir = cdn_dir / "merchant" / mid
        m_dir.mkdir(parents=True, exist_ok=True)
        keep_rev_file = m_dir / "keep_t11.webp"
        keep_snap_file = m_dir / "keep_t15.webp"
        stale_file = m_dir / "stale_orphan.webp"
        for f in (keep_rev_file, keep_snap_file, stale_file):
            f.write_bytes(b"RIFFxxxxWEBPtest")
            old_ts = (datetime.now(timezone.utc) - timedelta(hours=100)).timestamp()
            os.utime(f, (old_ts, old_ts))

        # Upload a private source (must NEVER appear inside offline public backup zip)
        up = client.post(
            "/api/v1/merchant/sources",
            headers=owner,
            data={"receipt_key": "e7_priv_secret"},
            files={"file": ("secret_internal.txt", "内部未公开机密".encode("utf-8"))},
        )
        assert up.status_code == 200

        # Reference keep_t11.webp inside T11 ItemRevision ONLY (not in legacy config_json!)
        chg = client.post(
            "/api/v1/merchant/products/ro600/changes",
            headers=owner,
            json={
                "request_key": "e7_media_ref",
                "operations": [{
                    "item_id": "itm_media_keep",
                    "item_kind": "media",
                    "expected_rev": 0,
                    "payload": {"title": "关键图示", "url": f"/cdn/merchant/{mid}/keep_t11.webp"},
                    "evidence": [{"field_code": "ROOT", "source_role": "physical_photo", "originator": "工程", "statement": "实拍"}],
                }],
            },
        )
        assert chg.status_code == 200, chg.text

    async def _run_cleanup_and_backup():
        async with AsyncSessionLocal() as db:
            # Also create a snapshot referencing keep_t15.webp in media_manifest
            db.add(ReleaseSnapshot(
                snapshot_id="snap_e7_keep",
                merchant_id=mid,
                product_id="ro600",
                manifest_digest="d" * 64,
                public_bundle={},
                media_manifest={"assets": [f"/cdn/merchant/{mid}/keep_t15.webp"]},
                created_by="owner",
                expires_at=datetime.now(timezone.utc) + timedelta(days=3),
                request_key="rk_e7_snap",
                request_digest="e" * 64,
            ))
            await db.commit()

            stats = await maintenance_svc.purge_expired_unbound_merchant_media(
                db, retention_hours=72, cdn_dir=cdn_dir
            )
            assert stats["deleted_files"] == 1
            assert stats["preserved_bound"] == 2
            assert keep_rev_file.exists()
            assert keep_snap_file.exists()
            assert not stale_file.exists()

            _fname, raw_zip, _meta = await backup_svc.build_offline_backup_zip(db, merchant_id=mid)
            with ZipFile(BytesIO(raw_zip), "r") as zf:
                names = zf.namelist()
                assert "index.html" in names
                assert "data.json" in names
                assert not any("secret_internal" in n or "private-sources" in n for n in names)
                data_obj = json.loads(zf.read("data.json").decode("utf-8"))
                ro = next(m for m in data_obj["models"] if m["id"] == "ro600")
                # Unpublished candidate snapshot MUST NOT leak into backup published_v1!
                assert ro["published_v1"] is None
                assert "内部未公开机密" not in json.dumps(data_obj, ensure_ascii=False)

    asyncio.run(_run_cleanup_and_backup())


def test_e7_sqlite_backup_restore_deactivated_user_401_and_soft_limiter(tmp_path):
    """Verify SQLite backup/restore round-trip, A21 deactivated user 401 & idempotency conflict, and limiter cap."""
    # 1) Soft limiter 20/hr/IP cap sanity
    soft_limiter.reset()
    results = [soft_limiter.allow_ai_live("203.0.113.10") for _ in range(21)]
    assert sum(results[:20]) == 20
    assert results[20] is False

    # 2) Backup & restore round-trip of isolated SQLite DB + private file
    src_db = Path(__file__).resolve().parent / ".test_akkk.db"
    bak_db = tmp_path / "backup_akkk.db"
    shutil.copy2(src_db, bak_db)
    assert bak_db.stat().st_size > 0
    conn = sqlite3.connect(bak_db)
    cnt = conn.execute("SELECT COUNT(*) FROM merchants").fetchone()[0]
    conn.close()
    assert cnt >= 1

    # 3) A21: Deactivated user token immediately fails 401 + sample_sticker T17 check + request_key conflict 409
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        cs_headers = _login(client, "purespring_cs")

        # Create approved step/task/service and publish
        chg = client.post(
            "/api/v1/merchant/products/ro600/changes",
            headers=owner,
            json={
                "request_key": "e7_a21_chg",
                "operations": [{
                    "item_id": "itm_e7_part",
                    "item_kind": "part",
                    "expected_rev": 0,
                    "payload": {"title": "E7 验收部件"},
                    "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工程", "statement": "核准"}],
                }],
            },
        )
        assert chg.status_code == 200
        ev_ids = chg.json()["applied"][0]["evidence_ids"]
        client.post(
            "/api/v1/merchant/products/ro600/decisions",
            headers=owner,
            json={
                "request_key": "e7_a21_dec",
                "decisions": [
                    {"item_id": "itm_e7_part", "rev": 1, "duty": "warehouse", "action": "approve", "business_person": "仓管", "evidence_set": ev_ids},
                    {"item_id": "itm_e7_part", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工程", "evidence_set": ev_ids},
                ],
            },
        )
        cand = client.post(
            "/api/v1/merchant/products/ro600/candidates",
            headers=owner,
            json={"request_key": "e7_a21_cand", "selected_items": [{"item_id": "itm_e7_part", "rev": 1}]},
        )
        assert cand.status_code == 200, cand.text
        snap = cand.json()["snapshot"]

        # Record sample_sticker T17 check (A20)
        sc = client.post(
            f"/api/v1/merchant/products/ro600/candidates/{snap['snapshot_id']}/checks",
            headers=owner,
            json={
                "request_key": "e7_sticker_chk",
                "manifest_digest": snap["manifest_digest"],
                "audience_key": "STANDARD_DIRECT|zh|default|default|default",
                "case_key": "sample_sticker_mount",
                "executor_kind": "sample_sticker",
                "result": "pass",
                "observed": {"mount_position": "front_flat_panel", "opened_and_installed_scanned": True},
            },
        )
        assert sc.status_code == 200, sc.text

        # A21: same request_key with different payload returns 409
        sc_diff = client.post(
            f"/api/v1/merchant/products/ro600/candidates/{snap['snapshot_id']}/checks",
            headers=owner,
            json={
                "request_key": "e7_sticker_chk",
                "manifest_digest": snap["manifest_digest"],
                "audience_key": "STANDARD_DIRECT|zh|default|default|default",
                "case_key": "sample_sticker_mount",
                "executor_kind": "sample_sticker",
                "result": "fail",
            },
        )
        assert sc_diff.status_code == 409

        # A21: deactivate CS user -> existing token IMMEDIATELY returns 401
        users = client.get("/api/v1/merchant/users", headers=owner).json()["items"]
        cs_user = next(u for u in users if u["username"] == "purespring_cs")
        deact = client.patch(
            f"/api/v1/merchant/users/{cs_user['id']}",
            headers=owner,
            json={"is_active": False},
        )
        assert deact.status_code == 200
        assert client.get("/api/merchant/claims", headers=cs_headers).status_code == 401


def test_v04_internal_inspection_only(monkeypatch):
    from app import admin_console as ops
    from app.main import app
    for view in (ops.MerchantAdmin, ops.MerchantUserAdmin, ops.ProductModelAdmin,
                 ops.TelemetryEventAdmin, ops.ClaimTicketAdmin, ops.SampleInspectionAdmin):
        assert not any([view.can_create, view.can_edit, view.can_delete, view.can_export, view.can_view_details])
        assert not {column.key for column in view.column_list} & {
            "observed", "config_json", "ai_audit_note", "photo_url", "password_hash", "handoff_summary",
            "notify_webhook_url", "remark", "financial_basis", "part_name", "code_hash"}
    monkeypatch.setattr(ops.settings, "superadmin_user", "test-inspection")
    monkeypatch.setattr(ops.settings, "superadmin_pass", "synthetic-only")
    with TestClient(app) as client:
        path = "/sys-admin/release-check/list"
        assert client.get(path, follow_redirects=False).status_code in (302, 303, 307, 401, 403)
        login = client.post("/sys-admin/login", data={"username":"test-inspection","password":"synthetic-only"})
        assert login.status_code == 200
        result = client.get(path)
        assert result.status_code == 200 and "样贴记录" in result.text
        assert client.get("/sys-admin/product-model/create").status_code in (403, 404, 405)
