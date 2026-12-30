"""在独立数据库副本上使用双端构建产物。只向本地浏览器提供本轮合成用户。"""
from pathlib import Path
import json, os, re, secrets, shutil, socket, sqlite3, subprocess, sys, threading, time
import uvicorn

root=Path(__file__).resolve().parent
lab=root/'lab'
trial=lab/'trial'
# 只在合成库验证四栏和适配共存签发、私有候选读写，其他补测都关闭新版签发。
extra_api=sys.argv[1:]==['extras']
mixed=sys.argv[1:]==['moremix'] or extra_api
src=trial/'backend/data/journey.db'
with_tickets=sys.argv[1:]==['moreclaims']
if with_tickets:
    src,=(lab/'regression-scale/lab/extra/backend/data').glob('http-*.db')
assert src.exists() and src.resolve().is_relative_to(lab)
site=lab/('compat-'+secrets.token_hex(5))
db=site/'backend/data/compat.db'
db.parent.mkdir(parents=True)
for line in (root/'source.sha256').read_text(encoding='utf-8-sig').splitlines():
    _,name=line.split('  ',1)
    if name.startswith('backend/app/'):
        target=site/name
        target.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(trial/name,target)
for directory in ['cdn','private-sources','uploads','guide-materials']:
    origin=src.parent/directory
    if origin.exists():
        assert origin.resolve().is_relative_to(lab)
        shutil.copytree(origin,db.parent/directory)
with sqlite3.connect(src.as_uri()+'?mode=ro',uri=True) as original, sqlite3.connect(db) as target:
    original.backup(target)
original.close()
target.close()
for name in list(os.environ):
    if re.search('API_KEY|SECRET|TOKEN|DATABASE_URL|SUPERADMIN|PYTHONPATH|HTTP_PROXY|HTTPS_PROXY|ALL_PROXY|^LLM_|^LING_|^OPS_|^EXTRACTION_PRICES|^VITE_|GUIDE_RELEASE_MODE',name,re.I):
        os.environ.pop(name)
os.chdir(site/'backend')
host='127.0.0.1'
api,admin,h5=18639,15639,15640
def url(port):return f'http://{host}:{port}'
for port in (api,admin,h5):
    with socket.socket() as s:s.bind((host,port))
os.environ.update(NO_PROXY='127.0.0.1,localhost',HTTP_PROXY='http://127.0.0.1:1',HTTPS_PROXY='http://127.0.0.1:1',
    DATABASE_URL='sqlite+aiosqlite:///'+db.as_posix(),SUPERADMIN_PASS=secrets.token_urlsafe(28),
    APP_SECRET=secrets.token_hex(32),GUIDE_RELEASE_MODE='local' if mixed else 'disabled',LLM_PROVIDER='disabled',LOAD_DEMO_DATA='false',
    AKKK_DEV_API_TARGET=url(api),PUBLIC_BASE_URL=url(h5),ADMIN_BASE_URL=url(admin),
    ENTRY_SHORT_BASE_URL=url(h5)+'/g',CORS_ORIGINS=url(h5)+','+url(admin))
sys.path.insert(0,str(site/'backend'))
from app.core.config import BACKEND_DIR,settings
if with_tickets:
    # 仅副本内重设两个演练身份，保持原角色不变。原库全程只读。
    from app.core.security import hash_password
    demo=json.loads((lab/'local.json').read_text(encoding='utf8'))
    assert db.resolve().is_relative_to(site) and db.name=='compat.db' and src!=db
    with sqlite3.connect(db) as setup:
        for role,old in [('owner','purespring_boss'),('cs','purespring_cs')]:
            r=setup.execute('update merchant_users set username=?,password_hash=? where username=? and role=?',
                (demo['prefix']+role,hash_password(demo['cs' if role=='cs' else 'seller']),old,role))
            assert r.rowcount==1
    setup.close()
    del demo
if extra_api:
    from app.core.security import hash_password
    settings.ops_environment='synthetic'
    settings.ops_accounts={'ops_review':hash_password(secrets.token_urlsafe(24))}
# 本地验证通知时，用进程内回执替代出站发送，绝不读取保存的真实地址。
mock_report=sys.argv[1:]==['morereport']
attempts=[]
if mock_report:
    from app.services import merchant_svc
    async def stub(url,*,platform,title,**data):
        assert url=='http://127.0.0.1:1/fixture-unused' and platform=='wecom'
        weekly='markdown_body' in data
        if weekly:
            assert data['action_url']==url_admin+'/dashboard' and data['markdown_body'].strip()
        else:
            assert data['model_code']=='TEST-DEMO' and data['voucher_no']=='T888'
        ok=weekly or bool(attempts)
        attempts.append(('weekly' if weekly else 'test',ok))
        return dict(ok=ok,platform=platform,http_status=200,provider_code=0 if ok else 40014,
            provider_message='进程内模拟通过' if ok else '进程内模拟失败',raw_response='synthetic')
    url_admin=url(admin)
    merchant_svc.send_webhook_notification=stub
    merchant_svc.send_markdown_webhook=stub
from app.main import app
from app.services.guide_directory import release_enabled
assert BACKEND_DIR==site/'backend' and settings.database_url.endswith(db.as_posix())
assert not (settings.gemini_api_key or settings.llm_api_key or settings.dashscope_api_key)
assert release_enabled()==mixed
server=uvicorn.Server(uvicorn.Config(app,host=host,port=api,log_level='error',access_log=False))
thread=threading.Thread(target=server.run,daemon=True)
thread.start()
children=[]
try:
    for _ in range(300):
        if server.started:break
        assert thread.is_alive()
        time.sleep(.1)
    assert server.started
    if extra_api:
        subprocess.run([sys.executable,'-B',root/'extras.py','--copy',url(api)],check=True,timeout=125)
        sys.exit(0)
    for app_name,port in [('admin',admin),('frontend',h5)]:
        folder=trial/app_name
        assert (folder/'dist/index.html').exists()
        child=subprocess.Popen(['node','node_modules/vite/bin/vite.js','preview','--host',host,'--port',str(port),'--strictPort'],cwd=folder,stdout=(site/(app_name+'.log')).open('w'),stderr=subprocess.STDOUT)
        children.append(child)
        for _ in range(100):
            if child.poll() is not None:raise RuntimeError(app_name)
            try:
                socket.create_connection((host,port),timeout=.25).close()
                break
            except OSError:time.sleep(.12)
        else:raise TimeoutError(app_name)
    assert all(re.fullmatch('[a-z]+',x) for x in sys.argv[1:])
    subprocess.run(['node',root/'compat.cjs',*sys.argv[1:]],check=True,timeout=250)
    if mock_report:
        assert attempts==[('test',False),('test',True),('weekly',True)],attempts
        print('PASS 内存回执',attempts,'外发 0')
finally:
    for child in children:
        if child.poll() is None:child.terminate()
        child.wait(12)
    server.should_exit=True
    thread.join(15)
    assert not thread.is_alive()
