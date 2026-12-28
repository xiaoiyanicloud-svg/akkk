"""合成 PostgreSQL 旧五表演进检查，独立新库，无删除和覆盖。"""
import asyncio
import asyncpg
import os
import secrets
from sqlalchemy import inspect
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine
from app.core.database import init_db_tables, Base, AsyncSessionLocal
from app.services.source_inbox_svc import sync_all_legacy_product_entries

DDL = """
CREATE TABLE merchants(id VARCHAR(64) PRIMARY KEY,name VARCHAR(128) NOT NULL,unit_save_cost FLOAT NOT NULL DEFAULT 300.0,currency VARCHAR(8) NOT NULL DEFAULT 'CNY',cross_border_mode BOOLEAN NOT NULL DEFAULT FALSE);
CREATE TABLE merchant_users(id VARCHAR(64) PRIMARY KEY,merchant_id VARCHAR(64) NOT NULL,username VARCHAR(64) UNIQUE NOT NULL,password_hash VARCHAR(255) NOT NULL,role VARCHAR(16) NOT NULL DEFAULT 'cs');
CREATE TABLE product_models(id VARCHAR(64) PRIMARY KEY,merchant_id VARCHAR(64) NOT NULL,code VARCHAR(64) UNIQUE NOT NULL,config_json JSONB NOT NULL);
CREATE TABLE telemetry_events(id BIGSERIAL PRIMARY KEY,merchant_id VARCHAR(64) NOT NULL,model_id VARCHAR(64) NOT NULL,event_type VARCHAR(32) NOT NULL,fault_id VARCHAR(64),created_at TIMESTAMPTZ NOT NULL);
CREATE TABLE claim_tickets(id VARCHAR(64) PRIMARY KEY,merchant_id VARCHAR(64) NOT NULL,model_id VARCHAR(64) NOT NULL,code VARCHAR(16) UNIQUE NOT NULL,part_name VARCHAR(128) NOT NULL,fault_trace VARCHAR(256),photo_url VARCHAR(512) NOT NULL,status VARCHAR(16) NOT NULL DEFAULT 'PENDING',remark TEXT,verified_at TIMESTAMPTZ,created_at TIMESTAMPTZ NOT NULL);
INSERT INTO merchants(id,name) VALUES ('prior','合成旧店');
INSERT INTO merchant_users VALUES ('u1','prior','prior_owner','disabled','owner');
INSERT INTO product_models VALUES ('prior-prod','prior','OLD-001','{"short_code":"prior-prod","channel_compliance_profile":"STANDARD_DIRECT"}');
INSERT INTO telemetry_events(merchant_id,model_id,event_type,created_at) VALUES ('prior','prior-prod','SCAN',now());
INSERT INTO claim_tickets(id,merchant_id,model_id,code,part_name,photo_url,created_at) VALUES ('prior-claim','prior','prior-prod','XX27','合成示例','/uploads/test.jpg',now());
"""
def parity(conn):
    db=inspect(conn)
    assert len(db.get_table_names())==len(Base.metadata.tables)==18
    for name,table in Base.metadata.tables.items():
        cols={c['name'] for c in db.get_columns(name)}
        assert cols==set(table.columns.keys()),(name,cols^set(table.columns.keys()))
async def main():
    url=make_url(os.environ["DATABASE_URL"])
    assert os.environ["OPS_ENVIRONMENT"]=="synthetic" and url.host=="pgcheck" and url.database=="akkk_restored"
    name="akkk_legacy_"+secrets.token_hex(4)
    admin=await asyncpg.connect(user=url.username,password=url.password,host=url.host,database=url.database)
    await admin.execute("CREATE DATABASE "+name)
    await admin.close()
    conn=await asyncpg.connect(user=url.username,password=url.password,host=url.host,database=name)
    await conn.execute(DDL)
    test=create_async_engine(url.set(database=name))
    first=None
    for _ in range(2):
        await init_db_tables(test)
        async with AsyncSessionLocal(bind=test) as session:
            await sync_all_legacy_product_entries(session)
            await session.commit()
        async with test.connect() as db:
            await db.run_sync(parity)
        entries=await conn.fetch("select entry_id,kind,token_key from product_entries where product_id='prior-prod' order by entry_id")
        assert sorted((r["kind"],r["token_key"]) for r in entries)==[("legacy_alias","old-001"),("primary","prior-prod")]
        if first is None:
            first=entries
        else:
            assert entries==first
    assert await conn.fetchval("select count(*) from claim_tickets where code='XX27'")==1
    assert await conn.fetchval("select count(*) from telemetry_events where event_type='SCAN'")==1
    await conn.execute("insert into merchants(id,name) values('second','合成另一店')")
    await conn.execute("insert into product_models(id,merchant_id,code,config_json) values('other','second','OLD-001','{}')")
    try:
        await conn.execute("insert into product_models(id,merchant_id,code,config_json) values('dup','second','old-001','{}')")
    except asyncpg.UniqueViolationError:
        pass
    else:
        raise AssertionError("同店大小写重复未阻止")
    await conn.close()
    await test.dispose()
    print("PASS",name,"5->18 twice, column parity, retained scan, ticket, one primary and one historical alias, scoped uniqueness")
asyncio.run(main())
