from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

DB_FILE = HERE / "e2e_verify.db"
if not (len(sys.argv) > 1 and sys.argv[1] == "dump"):
    if DB_FILE.exists():
        DB_FILE.unlink()
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{DB_FILE.as_posix()}"

from app.core.database import AsyncSessionLocal, init_db_tables  # noqa: E402
from app.services.seed_svc import seed_default_merchants_if_empty  # noqa: E402
from app.services import source_inbox_svc  # noqa: E402


async def seed_e2e() -> None:
    await init_db_tables()
    async with AsyncSessionLocal() as db:
        await seed_default_merchants_if_empty(db)
        await source_inbox_svc.sync_all_legacy_product_entries(db)


def dump_db_summary() -> None:
    conn = sqlite3.connect(DB_FILE)
    models = conn.execute("SELECT id, code, read_mode, state_event_id, row_revision FROM product_models ORDER BY id").fetchall()
    pubs = conn.execute("SELECT event_id, product_id, action, release_no, authorized_name FROM publications ORDER BY occurred_at").fetchall()
    chks = conn.execute("SELECT check_id, snapshot_id, audience_key, case_key, executor_kind, result FROM release_checks ORDER BY checked_at").fetchall()
    evts = conn.execute("SELECT id, model_id, event_type, publication_id, task_ref, result_basis FROM telemetry_events ORDER BY id").fetchall()
    conn.close()
    out = {
        "product_models": [dict(zip(["id", "code", "read_mode", "state_event_id", "row_revision"], r)) for r in models],
        "publications": [dict(zip(["event_id", "product_id", "action", "release_no", "authorized_name"], r)) for r in pubs],
        "release_checks": [dict(zip(["check_id", "snapshot_id", "audience_key", "case_key", "executor_kind", "result"], r)) for r in chks],
        "telemetry_events": [dict(zip(["id", "model_id", "event_type", "publication_id", "task_ref", "result_basis"], r)) for r in evts],
    }
    (HERE / "db_verification.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "dump":
        dump_db_summary()
    else:
        asyncio.run(seed_e2e())
        print("SEEDED", DB_FILE)
