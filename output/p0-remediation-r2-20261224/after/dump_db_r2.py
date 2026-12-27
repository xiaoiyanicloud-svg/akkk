import json
import sqlite3
from pathlib import Path

out_dir = Path(__file__).resolve().parent
conn = sqlite3.connect(out_dir / "e2e_r2.db")
conn.row_factory = sqlite3.Row
tables = [
    r[0]
    for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )
]
out = {
    "table_count": len(tables),
    "tables": tables,
    "product_models": [
        dict(r)
        for r in conn.execute(
            "SELECT id, code, read_mode, state_event_id, row_revision FROM product_models ORDER BY id"
        )
    ],
    "publications": [
        dict(r)
        for r in conn.execute(
            "SELECT event_id, product_id, action, release_no, snapshot_id, reason FROM publications ORDER BY occurred_at"
        )
    ],
    "release_checks_by_kind": [
        dict(r)
        for r in conn.execute(
            "SELECT executor_kind, result, COUNT(*) AS cnt FROM release_checks GROUP BY executor_kind, result"
        )
    ],
    "telemetry_events": [
        dict(r)
        for r in conn.execute(
            "SELECT model_id, event_type, publication_id, audience_key, task_ref, result_basis, client_event_id FROM telemetry_events ORDER BY id"
        )
    ],
    "claim_tickets_count": conn.execute("SELECT COUNT(*) FROM claim_tickets").fetchone()[0],
}
(out_dir / "db_verification_r2.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(
    "DB DUMP OK:",
    "tables=", len(tables),
    "publications=", len(out["publications"]),
    "telemetry_events=", len(out["telemetry_events"]),
    "claim_tickets=", out["claim_tickets_count"],
)
