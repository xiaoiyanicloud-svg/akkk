"""仅在本地验收容器的合成库内运行。所有新增样本使用独立事务和显式负事件号，最后回滚。"""
import asyncio
from time import perf_counter
from uuid import uuid4

from sqlalchemy import event, func, select, text
from app.core.database import engine, AsyncSessionLocal
from app.models.db_models import Merchant, ProductModel, TelemetryEvent
from app.services.merchant_svc import list_merchant_workspace
from app.services.official_state_svc import resolve_official_product_state


async def check():
    assert (engine.url.host, engine.url.database) in {
        ("pgcheck", "akkk_acceptance"), ("pgcheck", "akkk_restored"),
    }
    async with AsyncSessionLocal() as session:
        checked = live = 0
        for account in (await session.scalars(select(Merchant))).all():
            view = await list_merchant_workspace(session, merchant=account)
            for row in view["products"]:
                state = await resolve_official_product_state(session, model_id_or_code=row["id"])
                label = state.status if state.status in ("v1_published", "v1_corrupted", "v1_suspended", "legacy_published") else "draft"
                assert row["official_status"] == label and row["read_mode"] == state.read_mode
                assert row["release_no"] == (state.publication.release_no if state.publication else None)
                assert state.model.merchant_id == account.id
                checked += 1
                live += int(label == "v1_published")
        assert checked and live
        print("PASS 合成环境逐款对照", checked, "当前可读新版", live)
        assert not await session.scalar(select(func.count()).select_from(TelemetryEvent).where(TelemetryEvent.id < 0))
        shop = Merchant(name="临时规模验证")
        session.add(shop)
        await session.flush()
        mid = shop.id
        assert (await list_merchant_workspace(session, merchant=shop))["products"] == []
        prefix = "series-" + uuid4().hex
        models = [ProductModel(id=prefix + str(i), code=str(i), merchant_id=mid, config_json={}) for i in range(26)]
        session.add_all(models)
        await session.flush()
        # 每十次扫码中四次设备号为空，已知设备 3 个固定值和 1 个变动值。
        await session.execute(text("""
            insert into telemetry_events(id,merchant_id,model_id,event_type,device_fp_hash,created_at)
            select -g,:shop,:pid,'SCAN',
              case mod(g,10) when 0 then null when 1 then '' when 2 then chr(12288)
              when 3 then chr(9)||chr(10) when 4 then ' A'||chr(160) when 5 then 'A'
              when 6 then 'a' when 7 then 'b' when 8 then chr(5760)||'b'||chr(8233)
              else 'x'||g end, now()
            from generate_series(1,100000) as seq(g)
        """), {"shop": mid, "pid": models[0].id})
        await session.execute(text("""
            insert into telemetry_events(id,merchant_id,model_id,event_type,device_fp_hash,created_at)
            values (-100001,:shop,:first,'INSTALL_DONE','x',now()),
                   (-100002,:shop,:last,'SCAN','b',now())
        """), {"shop": mid, "first": models[0].id, "last": models[-1].id})
        recorded = []
        def watch(*_):
            recorded.append(True)
        event.listen(engine.sync_engine, "before_cursor_execute", watch)
        try:
            start = perf_counter()
            view = await list_merchant_workspace(session, merchant=shop)
            ms = round(1000 * (perf_counter() - start), 1)
        finally:
            event.remove(engine.sync_engine, "before_cursor_execute", watch)
        products = {p["id"]: p["channels"][0] for p in view["products"]}
        assert len(products) == 26 and len(recorded) <= 6
        for i, pm in enumerate(models):
            stats = products[pm.id]
            assert (stats["real_scan_count"], stats["unique_device_count"]) == (
                (100000, 50003) if i == 0 else (1, 1) if i == 25 else (0, 0)
            )
        print("PASS 空店、26 款跨批、10 万次扫码及 50003 台次，末款 1 次，查询", len(recorded), "次，耗时", ms, "ms")
        await session.rollback()
    async with AsyncSessionLocal() as verify:
        assert not await verify.get(Merchant, mid)
        assert not await verify.scalar(select(func.count()).select_from(TelemetryEvent).where(TelemetryEvent.id < 0))
        print("PASS 已回滚临时店、机型和 100002 条测试事件，未使用业务自增序列")
    await engine.dispose()


asyncio.run(check())
