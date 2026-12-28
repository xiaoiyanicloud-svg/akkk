"""商用前的本机多进程和私有存储回归。全部使用临时目录。"""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from app.core import local_state
from tools.private_snapshot import transfer


def test_shared_limit_processes_and_failure(tmp_path, monkeypatch):
    worker = """from app.core import local_state
from app.core.soft_limiter import soft_limiter
from app.core.config import settings
from pathlib import Path
import sys
settings.shared_rate_limits=True
local_state.RUNTIME=Path(sys.argv[1])
print(sum(soft_limiter.allow_ai_live("synthetic-example") for _ in range(16)))
"""
    workers = [subprocess.Popen([sys.executable, "-c", worker, str(tmp_path)],
               cwd=Path(__file__).parents[1], stdout=subprocess.PIPE, text=True,
               env={**os.environ, "APP_SECRET":"local-test-" + "a"*32}) for _ in range(3)]
    counts = [int(w.communicate(timeout=60)[0].strip()) for w in workers]
    assert all(w.returncode == 0 for w in workers) and sum(counts) == 20
    files = list(tmp_path.glob("ai/*.json"))
    assert len(files) == 1 and "synthetic-example" not in files[0].read_text()
    assert local_state.allow("test","a",1,60,root=tmp_path)
    assert not local_state.allow("test","a",1,60,root=tmp_path)
    next(tmp_path.glob("test/*.json")).write_text("broken")
    assert not local_state.allow("test","a",1,60,root=tmp_path)


def test_private_restore_excludes_sessions_and_detects_loss(tmp_path):
    current, saved, copy = (tmp_path / k for k in ("current","saved","recovered"))
    for item in ("private-sources/original", "private-ops/follow/one.json",
                 "private-ops/synthetic/pilot/version.json", "private-ops/runtime/session/x", ".env"):
        file = current / item
        file.parent.mkdir(parents=True,exist_ok=True)
        file.write_text("synthetic")
    assert transfer(current, saved) == transfer(saved, copy, True) == 3
    assert not (copy/"private-ops/runtime").exists() and not (copy/".env").exists()
    with pytest.raises(FileExistsError):
        transfer(saved, copy, True)
    (saved/"private-sources/original").write_text("changed")
    with pytest.raises(ValueError):
        transfer(saved, tmp_path/"broken", True)
    assert not (tmp_path/"broken").exists()
