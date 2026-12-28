"""同一主机、同一私有卷的短期状态。锁与数据分离，写完才替换。"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile

from app.core.config import DATA_DIR, settings

RUNTIME = DATA_DIR / "private-ops" / "runtime"


def identity(key: str) -> str:
    return hmac.new(settings.app_secret.encode(), key.encode(), hashlib.sha256).hexdigest()


@contextmanager
def records(root: Path, area: str, key: str):
    """分桶限制文件数量。外部传入的标识只作为摘要输入。"""
    token = identity(key)
    folder = root / area
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = folder / (token[:2] + ".json")
    with path.with_suffix(".lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            content = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            content = "{}"
        now = time.time()
        rows = {k:v for k,v in json.loads(content).items() if v["expires"] > now}
        yield rows, token, now
        updated = json.dumps(rows, sort_keys=True, allow_nan=False)
        if updated != content:
            with NamedTemporaryFile(dir=folder, mode="w", encoding="utf-8", delete=False) as tmp:
                tmp.write(updated)
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(tmp.name, path)


def allow(area, key, limit, seconds, *, root=None):
    try:
        with records(root or RUNTIME, area, key) as (rows, token, now):
            hits = [t for t in rows.get(token, {}).get("hits", []) if t > now-seconds]
            if len(hits) >= limit:
                return False
            rows[token] = {"expires": now+seconds, "hits": hits+[now]}
            return True
    except (OSError, ValueError, KeyError, AttributeError, TypeError):
        return False
