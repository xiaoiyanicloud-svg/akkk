from __future__ import annotations

import os
from pathlib import Path

# Point tests strictly at an isolated disposable SQLite file before app imports bind engine
TEST_DB_PATH = Path(__file__).resolve().parent / ".test_akkk.db"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{TEST_DB_PATH.as_posix()}"
