"""只启动独立合成验收实例，禁止加载业务目录或已有数据库。"""
import os, sys, asyncio, json, secrets
from pathlib import Path

home = Path(__file__).resolve().parent
lab = home / 'lab'
base = lab / 'backend'
assert Path.cwd().resolve() == base and base.resolve() == base
assert not any(os.getenv(k) for k in ('DASHSCOPE_API_KEY','GEMINI_API_KEY','OPENAI_API_KEY'))
assert not (base/'.env').exists()
run = secrets.token_hex(5)
db = base / 'data' / ('http-'+run+'.db')
assert not db.exists() and db.parent.resolve() == db.parent
os.environ['DATABASE_URL']='sqlite+aiosqlite:///'+db.as_posix()
sys.path.insert(0, str(base))
from app.core.config import settings, BACKEND_DIR
from app.core.database import AsyncSessionLocal, init_db_tables
from app.services.seed_svc import upsert_merchant_seed
from app.services.seed_svc import seed_default_merchants_if_empty
from app.services import guide_directory
from app.main import app
import uvicorn
assert Path(BACKEND_DIR).resolve() == base and settings.database_url == os.environ['DATABASE_URL']
assert not settings.gemini_api_key and not settings.dashscope_api_key
password = secrets.token_urlsafe(18)
async def seed():
    await init_db_tables()
    async with AsyncSessionLocal() as s:
        await seed_default_merchants_if_empty(s)
        for shop, members in [('a',['owner','cs']), ('b',['other','othercs'])]:
            await upsert_merchant_seed(s, {
                'merchant': {'id': 'test_'+run+shop,'name':'合成同名店'},
                'users':[{'username':run+u,'password':password,'role':'cs' if u.endswith('cs') else 'owner'} for u in members],
                'models':[]})
        await s.commit()
asyncio.run(seed())
assert db.is_file() and db.name=='http-'+run+'.db' and db.resolve().parent==base/'data'
from tests.test_lookup_release import Store,TestClient
from tests.test_v1_closed_loop import _make_image_bytes
import sqlite3
old=home.parent/'platform-q-20261228-0149'/'lab'
with TestClient(app) as c,sqlite3.connect(db) as check:
    assert not check.execute("select id from merchants where notify_webhook_url <> ''").fetchall()
    studio=Store(c,'studymerchant',images=[(old/(n+'.png')).read_bytes() for n in ('panel0','panel1','device')])
    studio.release(studio.prepare(0))
    check.execute("""INSERT INTO merchant_users(id, merchant_id, username, password_hash, role, is_active)
         SELECT 'cs2', merchant_id, 'qa_cs2', password_hash, 'cs', 1 FROM merchant_users WHERE username='purespring_cs'""")
    check.commit()
    for tag in ('A309','B725','C731','D732','E733'):
        photo=c.post('/api/h5/upload',files={'file':('sample.png',_make_image_bytes('PNG'),'image/png')}).json()
        r=c.post('/api/h5/claims',json={'consent':True,'model_id':'ro600','part_name':'蓝色C型卡扣','photo_url':photo['photo_url']})
        assert r.is_success,r.status_code
        assert check.execute("UPDATE claim_tickets SET code=? WHERE code=?",(tag,r.json()['code'])).rowcount==1
        check.commit()
    print('PASS initial isolated references and five pending claims',flush=True)
candidate = guide_directory.release_enabled()
assert candidate and not sys.argv[1:]
print("R01 service mode", settings.guide_release_mode, "protocol", guide_directory.PROTOCOL_VERSION,flush=True)
(lab/'http-session.json').write_text(json.dumps(dict(prefix=run,password=password,candidate=candidate)), encoding='utf8')
print('synthetic HTTP',run,'protocol',guide_directory.release_enabled(),flush=True)
from app.core.security import hash_password
settings.ops_environment='synthetic'
settings.ops_accounts={'ops_case':hash_password(password)}
uvicorn.run(app, host='127.0.0.1', port=18248, access_log=False, log_level='warning')
