"""只启动独立合成验收实例，禁止加载业务目录或已有数据库。"""
import os, sys, asyncio, json, secrets
from pathlib import Path

home = Path(__file__).resolve().parent
lab = home / 'lab'
base = lab / 'backend'
assert Path.cwd().resolve() == base and base.resolve() == base
assert not any(os.getenv(k) for k in ('DASHSCOPE_API_KEY','GEMINI_API_KEY','OPENAI_API_KEY'))
assert not (base/'.env').exists()
meta=json.loads((lab/'http-session.json').read_text())
run=meta['prefix']
assert meta['candidate'] and len(run)==10 and all(a in '0123456789abcdef' for a in run)
db=base/'data'/('http-'+run+'.db')
assert db.is_file() and db.resolve().parent==base/'data'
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
assert guide_directory.release_enabled()
from app.core.security import hash_password
settings.ops_environment='synthetic'
settings.ops_accounts={'ops_case':hash_password(meta['password'])}
uvicorn.run(app, host='127.0.0.1', port=18248, access_log=False, log_level='warning')
