"""两个进程轮换访问同一全新本地库，只在本轮验收目录使用。"""
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
import httpx

home = Path(__file__).resolve().parent
base = home / "lab/workers/backend"
assert Path.cwd() == base and not (base/".env").exists()
assert not any(os.getenv(k) for k in ("DASHSCOPE_API_KEY","GEMINI_API_KEY","OPENAI_API_KEY"))
db = base / "data" / ("worker-" + secrets.token_hex(6) + ".db")
assert not db.exists()
os.environ.update(LOAD_DEMO_DATA="false", SHARED_RATE_LIMITS="true", OPS_ENVIRONMENT="synthetic",
                  DATABASE_URL="sqlite+aiosqlite:///" + db.as_posix(),
                  APP_SECRET=secrets.token_urlsafe(40), SUPERADMIN_PASS=secrets.token_urlsafe(28))
sys.path.insert(0,str(base))
from app.core.security import hash_password
from app.core.config import settings
secret = secrets.token_urlsafe(20)
os.environ["OPS_ACCOUNTS"]=json.dumps({"test_operator":hash_password(secret)})
assert not settings.load_demo_data
children=[]
def start(port):
    addr=f"http://127.0.0.1:{port}"
    with socket.socket() as s:s.bind(("127.0.0.1",port))
    p=subprocess.Popen([sys.executable,"-m","uvicorn","app.main:app","--host","127.0.0.1",
        "--port",str(port),"--no-access-log","--log-level","warning"],cwd=base)
    children.append(p)
    for _ in range(160):
        if p.poll() is not None: raise RuntimeError("worker stopped")
        try:
            if httpx.get(addr+"/healthz",trust_env=False,timeout=1).status_code==200:
                assert db.exists()
                return addr
        except httpx.HTTPError: pass
        time.sleep(.2)
    raise RuntimeError("worker not ready")

def stop():
    for p in children:
        if p.poll() is None:p.terminate()
        p.wait(timeout=12)
try:
    a,b=start(18368),start(18369)
    with httpx.Client(trust_env=False,timeout=10) as c:
        user={"username":"test_operator","password":secret}
        def post(addr, action, body, status=200):
            h={"Origin":addr,"X-Ops-CSRF":csrf}
            resp=c.post(addr+"/internal/api/"+action,headers=h,json=body)
            assert resp.status_code==status,(action,resp.status_code)
            return resp.json()
        def queue(addr):
            return c.get(addr+"/internal/api/queue")
        csrf=""
        csrf=post(a,"login",user)["csrf"]
        assert queue(b).json()["items"]==[]
        print("PASS no demo users or workspace, login A read B")
        form=dict(request_key=secrets.token_hex(12), reference="SYNTHETIC-343", name="合成演练",
                  username="local_owner",password=secrets.token_urlsafe(20),channel="AMAZON_PURE_SUPPORT",
                  identity=True,brand=True,contact=True,owner=True)
        post(b,"onboarding",form)
        assert len(queue(a).json()["items"])==1
        post(b,"logout",{})
        assert queue(a).status_code==401
        print("PASS B onboarding -> A queue, logout B invalidates A")
        stop()
        b=start(18370)
        assert queue(b).status_code==401
        csrf=post(b,"login",user)["csrf"]
        assert post(b,"onboarding",form)["replayed"]
        assert len(queue(b).json()["items"])==1
        post(b,"onboarding",dict(form,name="合成另名"),409)
        post(b,"logout",{})
        print("PASS restarted, one stored workspace, identical receipt, changed payload 409")
    files=list((base/"data/private-ops/synthetic/audit").glob("*.json"))
    assert files and all(form["password"] not in f.read_text() and secret not in f.read_text() for f in files)
    print("PASS audit persists, no plaintext credentials")
finally:
    stop()
