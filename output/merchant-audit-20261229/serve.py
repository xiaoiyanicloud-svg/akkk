"""本机封闭演练。用独立数据库、浏览器和随机凭据，停服保留合成回执供对账。"""
from pathlib import Path
import os, secrets, sys, json, subprocess, socket, time
home=Path(__file__).resolve().parent
lab=home/'lab'
root=lab/'trial'
base=root/'backend'
addr='127.0.0.1'
api,admin,h5=18629,15629,15630
def url(port):return f'http://{addr}:{port}'
db=base/'data'/'journey.db'
state=lab/'local.json'
if __name__=='__main__' and len(sys.argv)==1:
    for port in (api,admin,h5):
        with socket.socket() as sock: sock.bind((addr,port))
    if not state.exists():
        assert not db.exists()
        state.write_text(json.dumps(dict(key=secrets.token_hex(32),pwd=secrets.token_urlsafe(20),
            seller=secrets.token_urlsafe(20),cs=secrets.token_urlsafe(20),prefix='aud'+secrets.token_hex(4),
            api=url(api),admin=url(admin),h5=url(h5))),encoding='utf-8')
    assert not (base/'.env').exists() and base.resolve()==base
    children=[]
    try:
        os.environ.update(AKKK_DEV_API_TARGET=url(api))
        for app,port in [('admin',admin),('frontend',h5)]:
            children.append(subprocess.Popen(['node','node_modules/vite/bin/vite.js','--host',addr,'--port',str(port),'--strictPort'],
                cwd=root/app,stdout=(lab/(app+'.log')).open('w'),stderr=subprocess.STDOUT))
        mode=''
        print('Local test',url(api),url(admin),url(h5),flush=True)
        while not (lab/'stop').exists():
            new=(lab/'mode').read_text(encoding='utf-8-sig').strip() if (lab/'mode').exists() else 'disabled'
            assert new in ('local','disabled')
            if mode!=new:
                if mode: children.pop().terminate();server.wait(10)
                mode=new
                server=subprocess.Popen([sys.executable,'-u',__file__,mode],cwd=base,stdout=(lab/'api.log').open('a'),stderr=subprocess.STDOUT)
                children.append(server)
                print('演练进程',mode,flush=True)
            if any(c.poll() is not None for c in children):raise RuntimeError('服务退出，请核对 lab 日志')
            time.sleep(.3)
    finally:
        for c in children:
            if c.poll() is None:c.terminate();c.wait(10)
else:
    import uvicorn
    assert Path.cwd()==base and not (base/'.env').exists()
    config=json.loads(state.read_text())
    os.environ.update(DATABASE_URL='sqlite+aiosqlite:///'+db.as_posix(),APP_SECRET=config['key'],
        SUPERADMIN_PASS=secrets.token_urlsafe(24),GUIDE_RELEASE_MODE=sys.argv[1],OPS_ENVIRONMENT='synthetic',
        LOAD_DEMO_DATA='false',LLM_PROVIDER='disabled',PUBLIC_BASE_URL=url(h5),ADMIN_BASE_URL=url(admin),
        ENTRY_SHORT_BASE_URL=url(h5)+'/g',CORS_ORIGINS=url(h5)+','+url(admin))
    sys.path.insert(0,str(base))
    from app.core.config import settings,BACKEND_DIR
    from app.core.security import hash_password
    settings.ops_accounts={'ops_review':hash_password(config['pwd'])}
    from app.main import app
    from app.services.guide_directory import release_enabled
    assert BACKEND_DIR==base and settings.database_url.endswith(db.as_posix()) and not settings.load_demo_data
    assert not (settings.dashscope_api_key or settings.gemini_api_key or settings.llm_api_key)
    assert release_enabled()==(sys.argv[1]=='local')
    uvicorn.run(app,host=addr,port=api,access_log=False)
