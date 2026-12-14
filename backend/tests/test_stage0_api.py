from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timedelta, timezone
import io
from pathlib import Path
import shutil
from zipfile import ZipFile

from fastapi.testclient import TestClient
from PIL import Image
import pytest
from sqlalchemy import delete, select

from app.core.database import AsyncSessionLocal, engine, init_db_tables
from app.core.soft_limiter import soft_limiter
from app.data.seed import seed_initial_tenants_and_guides
from app.main import app
from app.models.db_models import InspectLog, Product, ProductGuide, QrChannel, TelemetryEvent, Tenant, Voucher


async def _reset_db() -> None:
    await init_db_tables()
    async with AsyncSessionLocal() as db:
        await db.execute(delete(Voucher))
        await db.execute(delete(InspectLog))
        await db.execute(delete(TelemetryEvent))
        await db.execute(delete(QrChannel))
        await db.execute(delete(ProductGuide))
        await db.execute(delete(Product))
        await db.execute(delete(Tenant))
        await db.commit()
        await seed_initial_tenants_and_guides(db)


@pytest.fixture(autouse=True)
def clean_db_per_test():
    soft_limiter.reset()
    asyncio.run(_reset_db())
    yield
    soft_limiter.reset()


@pytest.fixture(scope="session", autouse=True)
def dispose_db_engine():
    yield
    asyncio.run(engine.dispose())
    from tests.conftest import TEST_DB_PATH

    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


def _make_jpeg_bytes(width: int = 400, height: int = 300) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (width, height), "#334155")
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_global_language_fallback_forces_english_not_chinese():
    with TestClient(app) as client:
        r = client.get("/api/v1/resolve/h1heat", headers={"Accept-Language": "fr-FR,fr;q=0.9"})
        assert r.status_code == 200
        body = r.json()
        assert body["effective_lang"] == "en"
        assert body["channel_compliance_profile"] == "AMAZON_PURE_SUPPORT"
        assert all(sp["reorder_url"] is None for sp in body["spares"])
        for batch in body["batches"]:
            for st in batch["content"]["steps"]:
                assert st["consumable_reorder"] is None


def test_ro600_returns_two_batches_and_direct_consumables():
    with TestClient(app) as client:
        r = client.get("/api/v1/resolve/ro600")
        assert r.status_code == 200
        body = r.json()
        assert body["effective_lang"] == "zh"
        assert len(body["batches"]) == 2
        assert any(sp["reorder_url"] is not None for sp in body["spares"])
        assert "X-AK-DID" in r.headers


def test_hazard_keywords_trigger_zero_ms_abort_without_burning_quota():
    with TestClient(app) as client:
        res = client.get("/api/v1/resolve/ro600").json()
        token = res["session_token"]
        r = client.post(
            "/api/v1/step/ask",
            headers={"Authorization": f"Bearer {token}"},
            json={"step_id": "ro_step_1", "question": "能不能用打火机烤一下水管或者短接220V开关", "lang": "zh"},
        )
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "HAZARD_ABORT"
        assert data["source"] == "rule_hazard"
        assert data["emergency_contact"]["phone"] == "400-800-6001"


def test_vision_confidence_gate_and_soft_fallback_never_returns_429():
    with TestClient(app) as client:
        res = client.get("/api/v1/resolve/ro600").json()
        token = res["session_token"]
        jpg = _make_jpeg_bytes()

        r_unc = client.post(
            "/api/v1/step/inspect",
            headers={"Authorization": f"Bearer {token}"},
            data={"step_id": "ro_step_2", "lang": "zh", "simulate": "uncertain"},
            files={"file": ("shot.jpg", jpg, "image/jpeg")},
        )
        assert r_unc.status_code == 200
        assert r_unc.json()["verdict"] == "UNCERTAIN"

        for _ in range(4):
            ok = client.post(
                "/api/v1/step/inspect",
                headers={"Authorization": f"Bearer {token}"},
                data={"step_id": "ro_step_2", "lang": "zh", "simulate": "part_defect"},
                files={"file": ("shot.jpg", jpg, "image/jpeg")},
            )
            assert ok.status_code == 200
            assert ok.json()["degraded"] is False

        # 6th inspect degrades smoothly to MANUAL_EVIDENCE (HTTP 200, never 429)
        soft = client.post(
            "/api/v1/step/inspect",
            headers={"Authorization": f"Bearer {token}"},
            data={"step_id": "ro_step_2", "lang": "zh", "simulate": "pass"},
            files={"file": ("shot.jpg", jpg, "image/jpeg")},
        )
        assert soft.status_code == 200
        assert soft.json()["degraded"] is True
        assert soft.json()["verdict"] == "MANUAL_EVIDENCE"


def test_real_photo_without_live_vision_key_never_fakes_pass():
    with TestClient(app) as client:
        res = client.get("/api/v1/resolve/h1heat").json()
        jpg = _make_jpeg_bytes()
        r = client.post(
            "/api/v1/step/inspect",
            headers={"Authorization": f"Bearer {res['session_token']}"},
            data={"step_id": "h1_step_1", "lang": "de"},
            files={"file": ("real.jpg", jpg, "image/jpeg")},
        )
        assert r.status_code == 200
        data = r.json()
        assert data["verdict"] == "MANUAL_EVIDENCE"
        assert data["degraded"] is True
        assert "Service-Code" in data["fix_action"]


def test_voucher_4char_code_merchant_confirm_dashboard_roi_and_dup_flag():
    with TestClient(app) as client:
        res1 = client.get("/api/v1/resolve/h1heat").json()
        res2 = client.get("/api/v1/resolve/ro600").json()
        jpg = _make_jpeg_bytes()

        insp = client.post(
            "/api/v1/step/inspect",
            headers={"Authorization": f"Bearer {res1['session_token']}"},
            data={"step_id": "h1_step_1", "lang": "en", "simulate": "part_defect"},
            files={"file": ("barb.jpg", jpg, "image/jpeg")},
        ).json()

        # Cross-session tampering rejected
        tamper = client.post(
            "/api/v1/voucher/issue",
            headers={"Authorization": f"Bearer {res2['session_token']}"},
            json={"inspect_log_id": insp["inspect_log_id"], "lang": "zh"},
        )
        assert tamper.status_code == 403

        # Buyer issues 4-char voucher
        v1 = client.post(
            "/api/v1/voucher/issue",
            headers={"Authorization": f"Bearer {res1['session_token']}"},
            json={"inspect_log_id": insp["inspect_log_id"], "lang": "en"},
        )
        assert v1.status_code == 200
        vdata = v1.json()
        assert len(vdata["voucher_no"]) == 4
        assert "Amazon Orders" in vdata["return_channel_guide"]
        assert len(vdata["hmac_sig"]) == 32

        # Same buyer issues second claim -> dup_claim_count quietly increments without rejecting buyer
        v2 = client.post(
            "/api/v1/voucher/issue",
            headers={"Authorization": f"Bearer {res1['session_token']}"},
            json={"inspect_log_id": insp["inspect_log_id"], "lang": "en"},
        )
        assert v2.status_code == 200

        # Merchant logs in and confirms first voucher -> net saved ledger updates
        login = client.post(
            "/api/v1/merchant/login",
            json={"account": "demo_global", "password": "akkk2026"},
        )
        assert login.status_code == 200
        mtok = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {mtok}"}

        rows = client.get(f"/api/v1/merchant/vouchers?q={vdata['voucher_no']}", headers=headers).json()
        assert len(rows) == 1
        assert rows[0]["voucher_no"] == vdata["voucher_no"]

        conf = client.post(
            f"/api/v1/merchant/vouchers/{vdata['voucher_no']}/confirm",
            headers=headers,
            json={
                "outcome": "INTERCEPTED_RETURN",
                "confirmed_by": "Lisa-CS",
                "merchant_order_memo": "AMZ-114-998877",
            },
        )
        assert conf.status_code == 200
        cdata = conf.json()
        assert cdata["voucher"]["outcome"] == "INTERCEPTED_RETURN"
        assert cdata["voucher"]["net_saved_amount"] > 0
        assert vdata["voucher_no"] in cdata["reply_script_en"]

        # Duplicate claim check on second voucher
        v2_no = v2.json()["voucher_no"]
        dup_rows = client.get(f"/api/v1/merchant/vouchers?q={v2_no}", headers=headers).json()
        assert dup_rows[0]["dup_claim_count"] >= 1

        dash = client.get("/api/v1/merchant/dashboard", headers=headers).json()
        assert dash["confirmed_intercept_orders"] == 1
        assert dash["confirmed_net_saved"] > 0
        assert dash["pending_orders"] == 1
        assert dash["cs_leaderboard"][0]["staff"] == "Lisa-CS"


def test_merchant_content_lock_compliance_and_offline_backup_zip():
    with TestClient(app) as client:
        login = client.post(
            "/api/v1/merchant/login",
            json={"account": "demo_cn", "password": "akkk2026"},
        ).json()
        headers = {"Authorization": f"Bearer {login['access_token']}"}

        # Create a 2nd SKU within PILOT_2980 limit (sku_limit=2)
        created = client.post(
            "/api/v1/merchant/products",
            headers=headers,
            json={
                "model_code": "KF-300",
                "name_i18n": {"zh": "商用咖啡机 KF-300", "en": "Coffee KF-300"},
                "brand_name_i18n": {"zh": "极萃", "en": "JC"},
                "template_type": "water_v1",
                "currency": "CNY",
                "unit_return_loss": 350.0,
                "short_code": "kf300",
                "channel_compliance_profile": "STANDARD_DIRECT",
            },
        )
        assert created.status_code == 200
        info = created.json()

        # Before content authorization, public resolve returns 403 while ?preview=1 works
        assert client.get("/api/v1/resolve/kf300").status_code == 403
        assert client.get("/api/v1/resolve/kf300?preview=1").status_code == 200

        # Merchant authorizes content -> public resolve immediately succeeds
        auth = client.post(
            f"/api/v1/merchant/guides/{info['guide_id']}/authorize",
            headers=headers,
            json={"confirmed_by": "张总"},
        )
        assert auth.status_code == 200
        assert client.get("/api/v1/resolve/kf300").status_code == 200

        # Upload real image -> converted cleanly to /cdn/merchant/...webp
        jpg = _make_jpeg_bytes(600, 400)
        up = client.post(
            "/api/v1/merchant/media/upload",
            headers=headers,
            files={"file": ("shot.jpg", jpg, "image/jpeg")},
        )
        assert up.status_code == 200
        assert up.json()["url"].startswith("/cdn/merchant/")

        # Offline backup ZIP contains manifest, HTML manuals, JSON guides, and SVGs
        zip_res = client.get("/api/v1/merchant/backup/offline.zip", headers=headers)
        assert zip_res.status_code == 200
        with ZipFile(io.BytesIO(zip_res.content), "r") as zf:
            names = zf.namelist()
            assert "manifest.json" in names
            assert any(n.startswith("offline_html/") and n.endswith(".html") for n in names)
            assert any(n.startswith("stickers/") and n.endswith(".svg") for n in names)


def test_cross_month_quota_reset_and_5device_3subnet_pilot_activation():
    async def _prep_pilot():
        async with AsyncSessionLocal() as db:
            t_res = await db.execute(select(Tenant).where(Tenant.login_account == "demo_cn"))
            t = t_res.scalar_one()
            t.first_scanned_at = None
            t.quota_ym = "2020-01"
            t.used_ai_count = 499
            ch_res = await db.execute(select(QrChannel).where(QrChannel.short_code == "ro600"))
            ch = ch_res.scalar_one()
            ch.first_scanned_at = None
            ch.pilot_seed_devices = []
            ch.pilot_seed_subnets = []
            await db.commit()

    asyncio.run(_prep_pilot())

    with TestClient(app) as client:
        # Resolve resets lazy quota_ym from 2020-01 to current month and zeroes used_ai_count
        r = client.get("/api/v1/resolve/ro600")
        assert r.status_code == 200

        login = client.post("/api/v1/merchant/login", json={"account": "demo_cn", "password": "akkk2026"}).json()
        dash = client.get("/api/v1/merchant/dashboard", headers={"Authorization": f"Bearer {login['access_token']}"}).json()
        assert dash["used_ai_count"] == 0

        # 5 independent devices across 3 subnets reaching SCENE_SELECT activate pilot clock
        for idx, ip in enumerate(["10.1.1.2", "10.1.1.3", "10.2.1.4", "10.2.1.5", "10.3.1.6"], start=1):
            client.cookies.clear()
            sess = client.get("/api/v1/resolve/ro600", headers={"X-Forwarded-For": ip}).json()
            ev = client.post(
                "/api/v1/events/batch",
                headers={"Authorization": f"Bearer {sess['session_token']}", "X-Forwarded-For": ip},
                json={"events": [{"scene": "unboxing_install", "step_id": "ro_step_1", "event_type": "SCENE_SELECT"}]},
            )
            assert ev.status_code == 200

    async def _verify_activated():
        async with AsyncSessionLocal() as db:
            t = (await db.execute(select(Tenant).where(Tenant.login_account == "demo_cn"))).scalar_one()
            assert t.first_scanned_at is not None

    asyncio.run(_verify_activated())


def test_magic_confirm_token_flow_without_pc_login():
    from app.core.security import hash_magic_token

    async def _seed_magic_voucher() -> str:
        raw_tok = "magic_secret_demo_token_123"
        async with AsyncSessionLocal() as db:
            v = Voucher(
                id="v_magic_1",
                voucher_no="9Z8K",
                tenant_id="11111111-1111-1111-1111-111111111111",
                product_id="prod_ro600",
                guide_id="guide_ro600_v1",
                device_fp_hash="dev_abc",
                matched_spare_sku="SP-RO-CLIP-01",
                proof_image_key="demo.jpg",
                currency="CNY",
                return_loss_avoided=300.0,
                spare_part_cost=6.0,
                net_saved_amount=294.0,
                outcome="UNVERIFIED",
                hmac_sig="sig123",
                magic_token_hash=hash_magic_token(raw_tok),
                magic_expires_at=datetime.now(timezone.utc) + timedelta(days=3),
            )
            db.add(v)
            await db.commit()
        return raw_tok

    tok = asyncio.run(_seed_magic_voucher())
    with TestClient(app) as client:
        g = client.get(f"/api/v1/magic/vouchers/{tok}")
        assert g.status_code == 200
        assert g.json()["voucher_no"] == "9Z8K"

        c = client.post(
            f"/api/v1/magic/vouchers/{tok}/confirm",
            json={"outcome": "SELF_FIXED_NO_PART", "confirmed_by": "老板手机一键", "merchant_order_memo": "TB-888"},
        )
        assert c.status_code == 200
        assert c.json()["voucher"]["net_saved_amount"] == 300.0


def test_sqladmin_and_demo_catalog_endpoints():
    with TestClient(app) as client:
        cat = client.get("/api/v1/demo/catalog")
        assert cat.status_code == 200
        codes = {i["short_code"] for i in cat.json()["items"]}
        assert {"ro600", "h1heat"}.issubset(codes)

        adm = client.get("/sys-admin/login")
        assert adm.status_code == 200
        assert "SQLAdmin" in adm.text or "Username" in adm.text or "username" in adm.text

        r = client.get("/api/v1/sticker/ro600.svg?size=50x30&lang=zh")
        assert r.status_code == 200
        assert "RO-600G 专用" in r.text
        assert "<rect " in r.text

        r_cdn = client.get("/cdn/ro_s2_pass.webp")
        assert r_cdn.status_code == 200
        assert r_cdn.headers.get("access-control-allow-origin") == "*"


def test_stage05_rapid_boss_demo_pack_live_resolves():
    from tools.build_boss_demo import _remove_bundle_from_db, generate_pack

    args = argparse.Namespace(
        short_code="testcoffee",
        model_code="KF-999",
        brand="TestCoffeeLab",
        product="Coffee Machine KF-999",
        template="water_v1",
        region="cn",
        return_loss=320.0,
        reviews="蒸汽不出奶泡|手柄胶圈漏水|报错E02怎么复位",
        shop_name="测试旗舰店",
        support_contact="400-111-2222",
        pass_photo="",
        fail_photo="",
        diagram_photo="",
    )
    guide_path, outreach_dir = generate_pack(args)
    try:
        assert guide_path.exists()
        assert (outreach_dir / "sticker_testcoffee_50x30.svg").exists()
        pitch_text = (outreach_dir / "boss_outreach_kit.md").read_text(encoding="utf-8")
        assert "蒸汽不出奶泡" in pitch_text

        with TestClient(app) as client:
            res = client.get("/api/v1/resolve/testcoffee")
            assert res.status_code == 200
            data = res.json()
            assert data["model_code"] == "KF-999"
            assert data["batches"][0]["content"]["fault_cards"][0]["symptom_title"]["zh"] == "蒸汽不出奶泡"
    finally:
        asyncio.run(_remove_bundle_from_db("testcoffee"))
        if Path(guide_path).exists():
            Path(guide_path).unlink()
        if Path(outreach_dir).exists():
            shutil.rmtree(outreach_dir)


def test_72h_photo_purge_deletes_only_unbound_expired_records():
    from app.core.config import UPLOAD_DIR
    from app.services.maintenance_svc import purge_expired_inspect_images

    unbound_file = UPLOAD_DIR / "test_expired_unbound.jpg"
    bound_file = UPLOAD_DIR / "test_expired_bound.jpg"
    unbound_file.write_bytes(_make_jpeg_bytes())
    bound_file.write_bytes(_make_jpeg_bytes())

    async def _seed_and_purge():
        past = datetime.now(timezone.utc) - timedelta(hours=80)
        async with AsyncSessionLocal() as db:
            db.add(
                InspectLog(
                    id="insp_old_unbound",
                    tenant_id="11111111-1111-1111-1111-111111111111",
                    guide_id="guide_ro_2026_clip",
                    session_id="sess_old_1",
                    device_fp_hash="dev_old_1",
                    step_id="ro_step_2",
                    raw_image_key=unbound_file.name,
                    verdict="PASS",
                    confidence=0.9,
                    bound_to_voucher=False,
                    raw_purged=False,
                    purge_after=past,
                )
            )
            db.add(
                InspectLog(
                    id="insp_old_bound",
                    tenant_id="11111111-1111-1111-1111-111111111111",
                    guide_id="guide_ro_2026_clip",
                    session_id="sess_old_2",
                    device_fp_hash="dev_old_2",
                    step_id="ro_step_2",
                    raw_image_key=bound_file.name,
                    verdict="PART_DEFECT",
                    confidence=0.9,
                    bound_to_voucher=True,
                    raw_purged=False,
                    purge_after=past,
                )
            )
            await db.commit()
            return await purge_expired_inspect_images(db)

    try:
        res = asyncio.run(_seed_and_purge())
        assert res["purged_records"] == 1
        assert res["deleted_files"] == 1
        assert not unbound_file.exists()
        assert bound_file.exists()
    finally:
        unbound_file.unlink(missing_ok=True)
        bound_file.unlink(missing_ok=True)


def test_merchant_settings_update_and_webhook_ping():
    with TestClient(app) as client:
        login = client.post("/api/v1/merchant/login", json={"account": "demo_cn", "password": "akkk2026"}).json()
        headers = {"Authorization": f"Bearer {login['access_token']}"}

        bad = client.put(
            "/api/v1/merchant/settings",
            headers=headers,
            json={"notify_webhook_url": "ftp://invalid.local", "contact_wechat": "wx_boss"},
        )
        assert bad.status_code == 400

        ok = client.put(
            "/api/v1/merchant/settings",
            headers=headers,
            json={"notify_webhook_url": "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=demo", "contact_wechat": "wx_boss"},
        )
        assert ok.status_code == 200
        assert ok.json()["contact_wechat"] == "wx_boss"

        ws = client.get("/api/v1/merchant/workspace", headers=headers).json()
        assert ws["tenant"]["contact_wechat"] == "wx_boss"

        ping = client.post("/api/v1/merchant/webhook/test", headers=headers)
        assert ping.status_code == 200
        assert ping.json()["delivered"] is True

        upd = client.put(
            "/api/v1/merchant/products/prod_ro600",
            headers=headers,
            json={
                "unit_return_loss": 360.0,
                "loss_confirmed_by": "王厂长核定",
                "spares": [
                    {
                        "sku": "SP-CLIP-06",
                        "name_i18n": {"zh": "3分蓝色防漏卡扣", "en": "Blue C-Clip"},
                        "part_cost": 5.0,
                        "reorder_url": "https://example.com/shop/clip-06",
                    }
                ],
                "emergency_contact": {"label": "售后专线", "phone": "400-800-6001"},
            },
        )
        assert upd.status_code == 200
        assert upd.json()["unit_return_loss"] == 360.0
        dash = client.get("/api/v1/merchant/dashboard", headers=headers).json()
        assert dash["unit_return_loss_benchmark"] == 360.0
        assert "live_ai_configured" in dash
