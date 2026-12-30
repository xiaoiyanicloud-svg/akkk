"""只读总后台的两份独立合成快照。运行时凭据经子进程标准输入传递，不保留浏览器状态。"""
from pathlib import Path
import asyncio, json, os, re, secrets, shutil, socket, sqlite3, subprocess, sys, threading, time
import uvicorn
root=Path(__file__).resolve().parent
lab=root/'lab'
if __name__=='__main__' and len(sys.argv)==1:
    for row in ('journey','commerce'):
        env={k:v for k,v in os.environ.items() if not re.search('API_KEY|SECRET|TOKEN|DATABASE_URL|SUPERADMIN|PYTHONPATH|HTTP_PROXY|HTTPS_PROXY|ALL_PROXY|^LLM_|^LING_|^OPS_|^EXTRACTION_PRICES|GUIDE_RELEASE_MODE',k,re.I)}
        env.update(NO_PROXY='127.0.0.1,localhost',HTTP_PROXY='http://127.0.0.1:1',HTTPS_PROXY='http://127.0.0.1:1',PYTHONUTF8='1')
        subprocess.run([sys.executable,'-B',__file__,row],env=env,check=True)
    sys.exit(0)

tag=sys.argv[1]
assert tag in ('journey','commerce')
if tag=='journey':
    src=lab/'trial/backend/data/journey.db'
else:
    src,=(lab/'verified-scale/lab/backend/data').glob('http-*.db')
assert src.is_file() and src.resolve().is_relative_to(lab)
folder=lab/('inspection-'+secrets.token_hex(4))
backend=folder/'backend'
db=backend/'data/inspection.db'
db.parent.mkdir(parents=True)
for line in (root/'source.sha256').read_text(encoding='utf-8-sig').splitlines():
    _,name=line.split('  ',1)
    if name.startswith('backend/app/'):
        target=folder/name
        target.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(lab/'trial'/name,target)
tables=['merchants','merchant_users','product_models','telemetry_events','claim_tickets',
        "release_checks where executor_kind='sample_sticker' and case_key like 'sticker:%'"]
with sqlite3.connect(src.as_uri()+'?mode=ro',uri=True) as original,sqlite3.connect(db) as dest:
    original.backup(dest)
    counts=[dest.execute('select count(*) from '+t).fetchone()[0] for t in tables]
    search=[]
    for col,tbl in zip(['id','merchant_id','id',None,'merchant_id','product_id'],tables):
        if not col:
            search.append(None)
            continue
        hit=dest.execute(f'select {col} from {tbl} limit 1').fetchone()
        search.append(hit[0] if hit else 'absent')
original.close()
dest.close()
port=19629
host='127.0.0.1'
with socket.socket() as s:
    s.bind((host,port))
admin='qa_'+secrets.token_hex(5)
temp=secrets.token_urlsafe(30)
os.chdir(backend)
os.environ.update(DATABASE_URL='sqlite+aiosqlite:///'+db.as_posix(),SUPERADMIN_USER=admin,SUPERADMIN_PASS=temp,
                  APP_SECRET=secrets.token_hex(30),GUIDE_RELEASE_MODE='disabled',LLM_PROVIDER='disabled',LOAD_DEMO_DATA='false')
sys.path.insert(0,str(backend))
from app.core.config import BACKEND_DIR,settings
from app.main import app
assert BACKEND_DIR==backend and settings.superadmin_user==admin and settings.database_url.endswith(db.as_posix())
assert not (settings.dashscope_api_key or settings.gemini_api_key or settings.llm_api_key)
server=uvicorn.Server(uvicorn.Config(app,host=host,port=port,log_level='error',access_log=False,timeout_keep_alive=1))
# 在 Windows，快速关闭多个静态资源连接时，Proactor 可能在 socket.shutdown 抛出 10054，
# 造成 uvicorn 连接计数未归零。仅本测试子线程用 Selector，并显式验证关闭后连接数和端口。
def serve():
    loop=asyncio.SelectorEventLoop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(server.serve())
        loop.run_until_complete(loop.shutdown_asyncgens())
        loop.run_until_complete(loop.shutdown_default_executor())
    finally:
        asyncio.set_event_loop(None)
        loop.close()
thread=threading.Thread(target=serve,daemon=True)
thread.start()
try:
    for _ in range(300):
        if server.started:break
        assert thread.is_alive()
        time.sleep(.1)
    assert server.started
    payload=dict(counts=counts,admin=admin,pwd=temp,tag=tag,search=search)
    subprocess.run(['node',root/'console.cjs'],input=json.dumps(payload).encode(),timeout=130,check=True)
finally:
    server.should_exit=True
    thread.join(30)
    assert not thread.is_alive()
    assert not server.server_state.connections
    with socket.socket() as probe:
        assert probe.connect_ex((host,port))!=0
    print('PASS',tag,'站点已停止，独立验收端口已关闭')
