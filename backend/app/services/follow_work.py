"""同一部署内的客服交接清单。只写脱敏标记，不保存会话、回复或个人资料。"""
from __future__ import annotations

import hashlib
import json
import os
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from tempfile import NamedTemporaryFile
from uuid import uuid4

from fastapi import HTTPException

from app.core.config import DATA_DIR


FOLLOW_DIR = DATA_DIR / "private-ops" / "follow"


@contextmanager
def _ledger(merchant_id: str):
    """锁独立于数据文件。避免并发换班覆盖和进程中断留下半份清单。"""
    key = hashlib.sha256(merchant_id.encode()).hexdigest()
    path = FOLLOW_DIR / f"{key}.json"
    try:
        FOLLOW_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.with_suffix(".lock").open("a+b") as lock:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            data = json.loads(path.read_text(encoding="utf8")) if path.exists() else {}
            before = data.copy()
            now = datetime.now(timezone.utc)
            for k, row in before.items():
                if row.get("closed") and datetime.fromisoformat(row["closed"]) < now - timedelta(days=7):
                    del data[k]
            yield data
            if before == data:
                return
            with NamedTemporaryFile("w", dir=FOLLOW_DIR, delete=False, encoding="utf8") as tmp:
                json.dump(data, tmp, ensure_ascii=False)
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(tmp.name, path)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as err:
        raise HTTPException(503, "跟进清单暂不可用，请稍后刷新核实") from err


def register(merchant_id: str, user_id: str, key: str, fields: dict) -> dict:
    identity = hashlib.sha256(json.dumps([user_id, key]).encode()).hexdigest()
    with _ledger(merchant_id) as rows:
        if previous := rows.get(identity):
            if previous.get("closed") or any(previous[k] != v for k, v in fields.items()):
                raise HTTPException(409, "本次接待已有跟进记录，请先查看待跟进")
            return previous
        uid = uuid4().hex
        while any(r.get("id", "")[:8] == uid[:8] for r in rows.values()):
            uid = uuid4().hex
        rows[identity] = {**fields, "id": uid, "created": datetime.now(timezone.utc).isoformat(),
                          "created_by": user_id}
        return rows[identity]


def pending(merchant_id: str) -> list[dict]:
    with _ledger(merchant_id) as rows:
        return [row for row in reversed(list(rows.values())) if not row.get("closed")]


def find(merchant_id: str, uid: str) -> dict:
    for row in pending(merchant_id):
        if row["id"] == uid:
            return row
    raise HTTPException(404, "本店无此待跟进记录，请刷新清单")


def close(merchant_id: str, uid: str):
    with _ledger(merchant_id) as rows:
        for key, row in rows.items():
            if row.get("id") == uid:
                # 结束即移除上下文，仅保留七天幂等标记，过期后下次访问清理。
                rows[key] = {"closed": datetime.now(timezone.utc).isoformat()}
                return
        raise HTTPException(409, "其他同事已处理，请刷新清单")
