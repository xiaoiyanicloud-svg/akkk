"""在独立 SQLite 副本上量测同一个工作台，比较完整响应，私有行和凭据不落报告。"""
import asyncio
import gc
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import statistics
import sys
import time
import tracemalloc

root = Path(__file__).resolve().parent
lab = root / "lab"
stage, = sys.argv[1:]
assert stage in ("before", "after")
site = lab / ("cost-" + stage + "-" + secrets.token_hex(5))
db = site / "backend/data/cost.db"
db.parent.mkdir(parents=True)
manifest = root / "source.sha256"
if stage == "before":
    assert manifest.read_bytes() == (root / "entries-source.sha256").read_bytes()
for line in manifest.read_text(encoding="utf-8-sig").splitlines():
    digest, name = line.split("  ", 1)
    if name.startswith("backend/app/"):
        src = lab / "trial" / name
        assert hashlib.sha256(src.read_bytes()).hexdigest() == digest.lower()
        dest = site / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src, dest)

original = lab / "trial/backend/data/journey.db"
assert original.is_file() and original.resolve().is_relative_to(lab)
with sqlite3.connect(original.as_uri() + "?mode=ro", uri=True) as template, sqlite3.connect(db) as target:
    template.backup(target)
    operator = json.loads((lab / "local.json").read_text(encoding="utf8"))["prefix"] + "owner"
    owner, = target.execute("select merchant_id from merchant_users where username=? and role='owner'", (operator,)).fetchone()
    [(primary,)] = target.execute("select id from product_models where merchant_id=?", (owner,)).fetchall()
    foreign, = target.execute("select id from merchants where id<>? order by id limit 1", (owner,)).fetchone()
    stores = [r[0] for r in target.execute("select id from merchants order by id")]
    # 统一范围，首轮统计从零条开始。其他业务资料保持原样。
    target.execute("delete from telemetry_events where merchant_id=?", (owner,))
template.close()
target.close()
for key in list(os.environ):
    if re.search("API_KEY|SECRET|TOKEN|DATABASE_URL|SUPERADMIN|PYTHONPATH|HTTP_PROXY|HTTPS_PROXY|ALL_PROXY|^LLM_|^LING_|^OPS_|^EXTRACTION_PRICES|^VITE_|GUIDE_RELEASE_MODE", key, re.I):
        os.environ.pop(key)
os.chdir(site / "backend")
os.environ.update(
    NO_PROXY="127.0.0.1,localhost", HTTP_PROXY="http://127.0.0.1:1", HTTPS_PROXY="http://127.0.0.1:1",
    DATABASE_URL="sqlite+aiosqlite:///" + db.as_posix(), SUPERADMIN_PASS=secrets.token_urlsafe(28),
    APP_SECRET=secrets.token_hex(32), GUIDE_RELEASE_MODE="disabled", LLM_PROVIDER="disabled", LOAD_DEMO_DATA="false",
    PUBLIC_BASE_URL="http://127.0.0.1:15640", ADMIN_BASE_URL="http://127.0.0.1:15639",
    ENTRY_SHORT_BASE_URL="http://127.0.0.1:15640/g", CORS_ORIGINS="http://127.0.0.1:15640,http://127.0.0.1:15639",
)
sys.path.insert(0, str(site / "backend"))
from sqlalchemy import event
from app.core.config import BACKEND_DIR
from app.core.database import AsyncSessionLocal, engine
from app.models.db_models import Merchant, ProductModel, ProductEntry
from app.services.merchant_svc import list_merchant_workspace

assert Path(engine.url.database).resolve() == db and BACKEND_DIR.resolve() == site / "backend"
queries = 0
@event.listens_for(engine.sync_engine, "before_cursor_execute")
def record(*args):
    global queries
    queries += 1

def fingerprint(data):
    raw = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

async def read(store, trace=False):
    global queries
    async with AsyncSessionLocal() as session:
        merchant = await session.get(Merchant, store)
        if trace:
            gc.collect()
            tracemalloc.start()
        queries = 0
        start = time.perf_counter()
        reply = await list_merchant_workspace(session, merchant=merchant)
        elapsed = round(1000 * (time.perf_counter() - start), 2)
        count = queries
        peak = 0
        if trace:
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
    return reply, count, elapsed, peak

async def add_models(start, stop):
    async with AsyncSessionLocal() as session:
        for n in range(start, stop):
            pid = f"fixture-{n:02d}"
            live = n % 2 == 0
            model = ProductModel(
                id=pid, merchant_id=owner, code=pid.upper(),
                config_json={"short_code": pid, "batches": [{
                    "guide_id": "guide-" + pid, "batch_code": "OLD", "is_active": live,
                    "content_confirmed_at": "2026-12-28T00:00:00Z" if live else None,
                }]}, read_mode="v1" if n in (5, 6) else "legacy", state_event_id="missing" if n == 5 else None,
            )
            session.add(model)
            await session.flush()
            if n not in (7, 8):
                session.add(ProductEntry(merchant_id=owner, product_id=pid, token_key=pid,
                                         status="retired" if n == 9 else "active" if live else "reserved"))
        await session.commit()

def add_scans():
    # 同款重扫、跨款同设备、有前后空白的设备号、大小写差异、匿名设备、非扫码和异店事件。
    models = [primary, "fixture-01", "fixture-02", "fixture-03", "fixture-04"]
    values = [None, "", " \t\n", "\u3000", "\u00a0same\t", "same", "Same", "\x1eother\x1f", "other"]
    known, anonymous = [set() for _ in models], [0] * len(models)
    def rows():
        for n in range(100000):
            i = n % len(models)
            v = (n // len(models)) % 19
            fp = values[v] if v < len(values) else hashlib.sha256(str(n // len(models)).encode()).hexdigest()
            clean = (fp or "").strip()
            if clean:
                known[i].add(clean)
            else:
                anonymous[i] += 1
            yield owner, models[i], "SCAN", fp
        yield foreign, primary, "SCAN", "elsewhere"
        yield owner, primary, "INSTALL_DONE", "completed"
    with sqlite3.connect(db) as target:
        target.executemany("insert into telemetry_events(merchant_id,model_id,event_type,device_fp_hash,created_at) values(?,?,?,?,'2026-12-29 00:00:00')", rows())
    target.close()
    return {mid: (20000, len(known[i]) + anonymous[i]) for i, mid in enumerate(models)}

async def measure(size, expected):
    result, _, _, _ = await read(owner)
    assert len(result["products"]) == size
    for p in result["products"]:
        c = p["channels"][0]
        assert (c["real_scan_count"], c["unique_device_count"]) == expected.get(p["id"], (0, 0))
    samples = [await read(owner) for _ in range(3)]
    traced, count, _, peak = await read(owner, True)
    assert all(r == traced == result and q == count for r, q, _, _ in samples)
    row = dict(models=size, scans=sum(v[0] for v in expected.values()), queries=count,
               peak_bytes=peak, median_ms=statistics.median(item[2] for item in samples), response=fingerprint(result))
    print(size, row["scans"], count, peak, row["median_ms"], row["response"]["bytes"])
    return row

async def run():
    try:
        responses = [fingerprint((await read(store))[0]) for store in stores]
        print("stores", len(responses), "models scans queries peak_bytes median_ms response_bytes")
        readings = [await measure(1, {})]
        for start, stop in ((1, 5), (5, 20)):
            await add_models(start, stop)
            readings.append(await measure(stop, {}))
        readings.append(await measure(20, add_scans()))
        results = dict(source=hashlib.sha256(manifest.read_bytes()).hexdigest(), stores=responses, measurements=readings)
        if stage == "after":
            old = json.loads((root / "workspace-before.json").read_text(encoding="utf8"))
            assert old["stores"] == responses
            assert [item["response"] for item in old["measurements"]] == [item["response"] for item in readings]
            assert max(item["queries"] for item in readings) <= 5
            assert readings[-1]["peak_bytes"] * 5 < old["measurements"][-1]["peak_bytes"]
            print("PASS 完整响应摘要一致，查询上限与十万扫码内存门槛通过")
        (root / f"workspace-{stage}.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf8")
    finally:
        await engine.dispose()

asyncio.run(run())
