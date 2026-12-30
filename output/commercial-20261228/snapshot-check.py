"""复制本次合成版本，仅在独立数据库检查冻结目录异常。"""
from pathlib import Path
import json, sqlite3, os, sys, secrets, re
home=Path(__file__).resolve().parent
base=home/"lab/workers/backend"
assert Path.cwd()==base and not (base/".env").exists()
key=json.loads((home/"lab/http-session.json").read_text())["prefix"]
assert re.fullmatch("[a-f0-9]{10}",key)
fixture=json.loads((home/f"lab/views-{key}.json").read_text())["T8"]
src=home/f"lab/backend/data/http-{key}.db"
dest=base/"data"/("copy-"+secrets.token_hex(8)+".db")
assert src.is_file() and not dest.exists()
with sqlite3.connect(src.as_uri()+"?mode=ro",uri=True) as a, sqlite3.connect(dest) as b:
    a.backup(b)
os.environ.update(DATABASE_URL="sqlite+aiosqlite:///"+dest.as_posix(), LOAD_DEMO_DATA="false",
                  GUIDE_RELEASE_MODE="disabled", APP_SECRET=secrets.token_urlsafe(40))
sys.path.insert(0,str(base))
from app.main import app
from app.services.guide_directory import release_enabled
from fastapi.testclient import TestClient
assert not release_enabled()
with TestClient(app) as c, sqlite3.connect(dest) as sql:
    def read():
        return c.get("/api/h5/models/"+fixture["pid"]+"/published",params=dict(entry=fixture["entry"]))
    response=read()
    assert response.status_code==200 and "打开杯盖" in response.text, response.status_code
    print("PASS signed T8 read after disabling new writes")
    sid,=sql.execute("select snapshot_id from publications where event_id=?",(fixture["event"],)).fetchone()
    for column in ("permit_manifest","scope_plan","public_bundle"):
        original,=sql.execute(f"select {column} from release_snapshots where snapshot_id=?",(sid,)).fetchone()
        value=json.loads(original)
        if column=="permit_manifest":value["guide_protocol"]["version"]=999
        if column=="scope_plan":value["required_trials"]=[]
        if column=="public_bundle":next(iter(value.values()))["guide_targets"]=[]
        def save(data):
            sql.execute(f"update release_snapshots set {column}=? where snapshot_id=?",(data,sid))
            sql.commit()
        save(json.dumps(value))
        denied=read()
        assert denied.status_code==409 and "打开杯盖" not in denied.text,denied.status_code
        print("PASS",column,"409 no guide output")
        save(original)
        assert read().status_code==200
    print("PASS original restored")
