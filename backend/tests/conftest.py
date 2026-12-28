from __future__ import annotations

import os
import secrets
from pathlib import Path

# Point tests strictly at an isolated disposable SQLite file before app imports bind engine
TEST_DB_PATH = Path(__file__).resolve().parent / ".test_akkk.db"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{TEST_DB_PATH.as_posix()}"
# 合成签发和接待证明只在本轮测试进程内有效，禁止复用开发或业务密钥。
os.environ["APP_SECRET"] = secrets.token_urlsafe(32)
