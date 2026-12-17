from __future__ import annotations

import asyncio
import csv
import io
from pathlib import Path
from datetime import datetime, timedelta, timezone
import os
import sqlite3
import subprocess
import sys
import zipfile
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
import pytest
from sqlalchemy import delete

from app.core.config import GENERATED_CDN_DIR, UPLOAD_DIR
from app.core.database import AsyncSessionLocal, engine, init_db_tables
from app.core.security import SAFE_CODE_ALPHABET
from app.core.soft_limiter import soft_limiter
from app.main import app
from app.models.db_models import ClaimTicket, Merchant, MerchantUser, ProductModel, TelemetryEvent
from app.services.maintenance_svc import purge_expired_unbound_uploads
from app.services.seed_svc import seed_default_merchants_if_empty


async def _reset_db() -> None:
    await init_db_tables()
    async with AsyncSessionLocal() as db:
        await db.execute(delete(ClaimTicket))
        await db.execute(delete(TelemetryEvent))
        await db.execute(delete(ProductModel))
        await db.execute(delete(MerchantUser))
        await db.execute(delete(Merchant))
        await db.commit()
        await seed_default_merchants_if_empty(db)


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


def _make_image_bytes(
    fmt: str = "JPEG",
    width: int = 320,
    height: int = 240,
    *,
    variant: str = "clear_hardware",
) -> bytes:
    buf = io.BytesIO()
    if variant == "black":
        img = Image.new("RGB", (width, height), "#050505")
    elif variant == "blank_flat":
        img = Image.new("RGB", (width, height), "#cbd5e1")
    else:
        img = Image.new("RGB", (width, height), "#e2e8f0")
        draw = ImageDraw.Draw(img)
        draw.rectangle([40, 70, 170, 170], fill="#1e293b", outline="#0f172a", width=3)
        draw.rectangle([170, 95, 280, 145], fill="#2563eb", outline="#1d4ed8", width=3)
        draw.ellipse([155, 85, 190, 155], fill="#f8fafc", outline="#111827", width=3)
    img.save(buf, format=fmt)
    return buf.getvalue()


def test_strict_5_table_schema_and_sqladmin_mount():
    with TestClient(app) as client:
        # SQLAdmin is mounted at /sys-admin/ and redirects unauthenticated requests to /sys-admin/login
        r_admin = client.get("/sys-admin/", follow_redirects=False)
        assert r_admin.status_code in (302, 303, 307)
        assert "/sys-admin/login" in r_admin.headers.get("location", "")
        r_login = client.get("/sys-admin/login")
        assert r_login.status_code == 200

    db_file = Path(__file__).resolve().parent / ".test_akkk.db"
    conn = sqlite3.connect(db_file)
    tables = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    }
    conn.close()
    assert tables == {
        "merchants",
        "merchant_users",
        "product_models",
        "telemetry_events",
        "claim_tickets",
    }


def test_h5_models_cross_border_isolation_and_events():
    with TestClient(app) as client:
        cat = client.get("/api/h5/models")
        assert cat.status_code == 200
        ids = {item["id"] for item in cat.json()["items"]}
        assert ids == {"ro600", "h1heat"}

        # Domestic model preserves reorder URLs and defaults to zh
        r_ro = client.get("/api/h5/models/ro600")
        assert r_ro.status_code == 200
        ro_data = r_ro.json()
        assert ro_data["effective_lang"] == "zh"
        assert ro_data["cross_border_mode"] is False
        assert any(sp["reorder_url"] is not None for sp in ro_data["config"]["spares"])

        # Cross-border model falls back to en on unknown Accept-Language and strips reorder links
        r_h1 = client.get("/api/h5/models/h1heat", headers={"Accept-Language": "fr-FR,fr;q=0.9"})
        assert r_h1.status_code == 200
        h1_data = r_h1.json()
        assert h1_data["effective_lang"] == "en"
        assert h1_data["cross_border_mode"] is True
        assert all(sp["reorder_url"] is None for sp in h1_data["config"]["spares"])
        for batch in h1_data["config"]["batches"]:
            for st in batch["content"]["steps"]:
                assert st.get("consumable_reorder") is None

        # Telemetry events persistence
        for ev_type, fid in [
            ("SCAN", None),
            ("INSTALL_DONE", None),
            ("FAULT_SOLVED", "ro_fault_leak"),
            ("REORDER_CLICK", None),
        ]:
            ev_res = client.post(
                "/api/h5/events",
                json={"model_id": "ro600", "event_type": ev_type, "fault_id": fid},
            )
            assert ev_res.status_code == 201
            assert ev_res.json()["event_type"] == ev_type

        bad_ev = client.post(
            "/api/h5/events",
            json={"model_id": "ro600", "event_type": "UNKNOWN_EVENT"},
        )
        assert bad_ev.status_code == 422


def test_h5_upload_validation_and_claim_lifecycle():
    with TestClient(app) as client:
        # Reject empty/missing photo_url on claim creation
        no_photo = client.post(
            "/api/h5/claims",
            json={"model_id": "ro600", "part_name": "蓝色卡扣", "fault_trace": "ro_fault_leak", "photo_url": ""},
        )
        assert no_photo.status_code == 400

        # Reject invalid non-image upload
        bad_file = client.post(
            "/api/h5/upload",
            files={"file": ("evil.txt", b"not-an-image", "text/plain")},
        )
        assert bad_file.status_code == 400

        # Reject > 2MB upload
        huge = b"\xff\xd8\xff" + b"0" * (2 * 1024 * 1024 + 10)
        too_big = client.post(
            "/api/h5/upload",
            files={"file": ("huge.jpg", huge, "image/jpeg")},
        )
        assert too_big.status_code == 413

        # Valid JPEG upload
        jpg = _make_image_bytes("JPEG")
        up = client.post(
            "/api/h5/upload",
            files={"file": ("proof.jpg", jpg, "image/jpeg")},
        )
        assert up.status_code == 200
        photo_url = up.json()["photo_url"]
        assert photo_url.startswith("/uploads/")

        # Uploaded file is accessible with CORS header
        fetched_img = client.get(photo_url)
        assert fetched_img.status_code == 200
        assert fetched_img.headers.get("access-control-allow-origin") == "*"

        # Create claim with valid photo_url
        claim_res = client.post(
            "/api/h5/claims",
            json={
                "model_id": "ro600",
                "part_name": "3分蓝色C型防漏卡扣",
                "fault_trace": "ro_fault_leak",
                "photo_url": photo_url,
            },
        )
        assert claim_res.status_code == 201
        claim = claim_res.json()
        code = claim["code"]
        assert len(code) == 4
        assert code == code.upper()
        assert all(ch in SAFE_CODE_ALPHABET for ch in code)
        assert not any(bad in code for bad in ("0", "O", "1", "I"))
        assert claim["status"] == "PENDING"

        # H5 status lookup reflects PENDING initially
        status_res = client.get(f"/api/h5/claims/{code.lower()}")
        assert status_res.status_code == 200
        assert status_res.json()["status"] == "PENDING"

        # Clean up uploaded file
        (UPLOAD_DIR / Path(photo_url).name).unlink(missing_ok=True)


def test_h5_ai_assist_rule_fallback_and_hazard_abort():
    with TestClient(app) as client:
        # Fault code match from config_json
        r_e08 = client.post(
            "/api/h5/ai-assist",
            json={"model_id": "h1heat", "question": "Machine shows E08 error, what to check?", "lang": "en"},
        )
        assert r_e08.status_code == 200
        d_e08 = r_e08.json()
        assert d_e08["status"] == "ANSWERED"
        assert d_e08["source"] == "rule_fallback"
        assert "E08" in d_e08["answer"]
        assert d_e08["matched_fault_id"] == "h1_fault_e08"

        # Hazard keywords abort immediately
        r_haz = client.post(
            "/api/h5/ai-assist",
            json={"model_id": "ro600", "question": "能不能用打火机烤管子或短接220V开关？", "lang": "zh"},
        )
        assert r_haz.status_code == 200
        d_haz = r_haz.json()
        assert d_haz["status"] == "HAZARD_ABORT"
        assert d_haz["source"] == "rule_hazard"
        assert d_haz["emergency_contact"]["phone"] == "400-800-6001"


def test_merchant_tenant_isolation_verify_409_dashboard_settings_and_csv_bom():
    with TestClient(app) as client:
        # Upload real photo & create 1 claim for PureSpring (ro600) and 1 claim for NordHeat (h1heat)
        jpg = _make_image_bytes("PNG")
        up_ps = client.post("/api/h5/upload", files={"file": ("ps.png", jpg, "image/png")}).json()
        up_nh = client.post("/api/h5/upload", files={"file": ("nh.png", jpg, "image/png")}).json()

        c_ps = client.post(
            "/api/h5/claims",
            json={
                "model_id": "ro600",
                "part_name": "蓝色C型卡扣",
                "fault_trace": "ro_fault_leak",
                "photo_url": up_ps["photo_url"],
            },
        ).json()
        c_nh = client.post(
            "/api/h5/claims",
            json={
                "model_id": "h1heat",
                "part_name": "Fuel Line Clamp",
                "fault_trace": "h1_fault_e08",
                "photo_url": up_nh["photo_url"],
            },
        ).json()

        # Record telemetry for PureSpring only
        client.post("/api/h5/events", json={"model_id": "ro600", "event_type": "SCAN"})
        client.post("/api/h5/events", json={"model_id": "ro600", "event_type": "INSTALL_DONE"})
        client.post("/api/h5/events", json={"model_id": "ro600", "event_type": "FAULT_SOLVED", "fault_id": "ro_fault_leak"})

        # Login as PureSpring CS, PureSpring Owner, and NordHeat Owner
        login_ps_cs = client.post("/api/merchant/login", json={"username": "purespring_cs", "password": "akkk2026"})
        assert login_ps_cs.status_code == 200
        ps_cs_headers = {"Authorization": f"Bearer {login_ps_cs.json()['access_token']}"}

        login_ps_owner = client.post("/api/merchant/login", json={"username": "purespring_boss", "password": "akkk2026"})
        assert login_ps_owner.status_code == 200
        ps_owner_headers = {"Authorization": f"Bearer {login_ps_owner.json()['access_token']}"}

        login_nh_owner = client.post("/api/merchant/login", json={"username": "nordheat_boss", "password": "akkk2026"})
        assert login_nh_owner.status_code == 200
        nh_owner_headers = {"Authorization": f"Bearer {login_nh_owner.json()['access_token']}"}

        # Lookup auto trims whitespace & uppercases
        look_ok = client.get(
            f"/api/merchant/claims/lookup?code=  {c_ps['code'].lower()}  ",
            headers=ps_cs_headers,
        )
        assert look_ok.status_code == 200
        assert look_ok.json()["code"] == c_ps["code"]

        # Recent claims list enforces strict tenant isolation
        ps_list = client.get("/api/merchant/claims?limit=10", headers=ps_cs_headers)
        assert ps_list.status_code == 200
        ps_codes = {item["code"] for item in ps_list.json()}
        assert c_ps["code"] in ps_codes
        assert c_nh["code"] not in ps_codes

        nh_list = client.get("/api/merchant/claims?limit=10", headers=nh_owner_headers)
        assert nh_list.status_code == 200
        nh_codes = {item["code"] for item in nh_list.json()}
        assert c_nh["code"] in nh_codes
        assert c_ps["code"] not in nh_codes

        # Cross-tenant isolation: NordHeat cannot lookup or verify PureSpring's code
        assert (
            client.get(f"/api/merchant/claims/lookup?code={c_ps['code']}", headers=nh_owner_headers).status_code == 404
        )
        assert (
            client.post(f"/api/merchant/claims/{c_ps['code']}/verify", headers=nh_owner_headers, json={"remark": "x"}).status_code
            == 404
        )

        # Verify once -> 200 VERIFIED with verified_by recorded
        ver1 = client.post(
            f"/api/merchant/claims/{c_ps['code'].lower()}/verify",
            headers=ps_cs_headers,
            json={"remark": "SF-12345678"},
        )
        assert ver1.status_code == 200
        vdata = ver1.json()
        assert vdata["status"] == "VERIFIED"
        assert vdata["remark"] == "SF-12345678"
        assert vdata["verified_by"] == "purespring_cs"
        assert vdata["verified_at"] is not None

        # Verify twice -> 409 Conflict with original verified_at
        ver2 = client.post(
            f"/api/merchant/claims/{c_ps['code']}/verify",
            headers=ps_cs_headers,
            json={"remark": "DUPLICATE"},
        )
        assert ver2.status_code == 409
        assert ver2.json()["verified_at"] == vdata["verified_at"]

        # Post-verify remark/tracking update works without unlocking VERIFIED
        patch_rem = client.patch(
            f"/api/merchant/claims/{c_ps['code']}/remark",
            headers=ps_cs_headers,
            json={"remark": "SF-99998888"},
        )
        assert patch_rem.status_code == 200
        assert patch_rem.json()["status"] == "VERIFIED"
        assert patch_rem.json()["remark"] == "SF-99998888"

        # Status filter on /api/merchant/claims
        pending_only = client.get("/api/merchant/claims?limit=10&status=PENDING", headers=ps_cs_headers).json()
        assert all(row["status"] == "PENDING" for row in pending_only)
        verified_only = client.get("/api/merchant/claims?limit=10&status=VERIFIED", headers=ps_cs_headers).json()
        assert any(row["code"] == c_ps["code"] for row in verified_only)

        # H5 GET /api/h5/claims/:code immediately syncs VERIFIED status + remark
        h5_sync = client.get(f"/api/h5/claims/{c_ps['code']}")
        assert h5_sync.status_code == 200
        assert h5_sync.json()["status"] == "VERIFIED"
        assert h5_sync.json()["remark"] == "SF-99998888"

        # Dashboard metrics, CS leaderboard & Top 5 faults
        dash = client.get("/api/merchant/dashboard", headers=ps_owner_headers).json()
        assert dash["scan_count"] == 1
        assert dash["install_done_count"] == 1
        assert dash["fault_solved_count"] == 1
        assert dash["verified_claims_count"] == 1
        assert dash["unit_save_cost"] == 300.0
        # 1 verified claim + 1 fault solved = 2 * 300 = 600
        assert dash["estimated_saved_cost"] == 600.0
        assert dash["top_faults"][0]["fault_id"] == "ro_fault_leak"
        assert dash["top_faults"][0]["count"] == 2
        assert dash["cs_leaderboard"][0]["username"] == "purespring_cs"
        assert dash["cs_leaderboard"][0]["verified_count"] == 1
        assert dash["cs_leaderboard"][0]["saved_amount"] == 300.0

        # CS role forbidden to change unit_save_cost; owner can update it
        cs_patch = client.patch("/api/merchant/settings", headers=ps_cs_headers, json={"unit_save_cost": 450.0})
        assert cs_patch.status_code == 403

        owner_patch = client.patch("/api/merchant/settings", headers=ps_owner_headers, json={"unit_save_cost": 450.0})
        assert owner_patch.status_code == 200
        assert owner_patch.json()["unit_save_cost"] == 450.0

        dash2 = client.get("/api/merchant/dashboard", headers=ps_owner_headers).json()
        assert dash2["estimated_saved_cost"] == 900.0

        # Export CSV has UTF-8 BOM, includes 核销客服 column, and contains only PureSpring's claim
        exp = client.get("/api/merchant/claims/export", headers=ps_owner_headers)
        assert exp.status_code == 200
        assert exp.content.startswith(b"\xef\xbb\xbf")
        csv_text = exp.content.decode("utf-8-sig")
        rows = list(csv.reader(io.StringIO(csv_text)))
        assert rows[0][0] == "核销口令"
        assert "核销客服" in rows[0]
        codes_in_csv = {r[0] for r in rows[1:]}
        assert c_ps["code"] in codes_in_csv
        assert c_nh["code"] not in codes_in_csv

        (UPLOAD_DIR / Path(up_ps["photo_url"]).name).unlink(missing_ok=True)
        (UPLOAD_DIR / Path(up_nh["photo_url"]).name).unlink(missing_ok=True)


def test_cli_scripts_seed_and_gen_qr(tmp_path: Path):
    root_dir = Path(__file__).resolve().parents[2]
    seed_script = root_dir / "scripts" / "seed-merchant.py"
    qr_script = root_dir / "scripts" / "gen-qr.ts"

    # seed-merchant.py idempotent execution
    res_seed = subprocess.run(
        [sys.executable, str(seed_script), "--all"],
        cwd=str(root_dir),
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_seed.returncode == 0, res_seed.stderr
    assert "merchant_purespring" in res_seed.stdout
    assert "merchant_nordheat" in res_seed.stdout

    # gen-qr.ts batch SVG output
    qr_out = tmp_path / "qr_out"
    res_qr = subprocess.run(
        [
            "node",
            str(qr_script),
            "--modelId",
            "ro600",
            "--baseUrl",
            "https://scan.akkk.cn",
            "--batches",
            "B2026A,B2026B",
            "--outDir",
            str(qr_out),
        ],
        cwd=str(root_dir),
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_qr.returncode == 0, res_qr.stderr
    svg_a = qr_out / "ro600" / "sticker_ro600_B2026A_50x30.svg"
    svg_b = qr_out / "ro600" / "sticker_ro600_B2026B_50x30.svg"
    assert svg_a.exists() and svg_b.exists()
    text_a = svg_a.read_text(encoding="utf-8")
    assert "<svg" in text_a and "<rect " in text_a and "B2026A" in text_a


def test_restored_v1_authoring_compliance_sticker_webhook_and_backup():
    with TestClient(app) as client:
        owner_login = client.post("/api/v1/merchant/login", json={"username": "purespring_boss", "password": "akkk2026"})
        assert owner_login.status_code == 200
        owner_headers = {"Authorization": f"Bearer {owner_login.json()['access_token']}"}

        cs_login = client.post("/api/merchant/login", json={"username": "purespring_cs", "password": "akkk2026"})
        assert cs_login.status_code == 200
        cs_headers = {"Authorization": f"Bearer {cs_login.json()['access_token']}"}

        # CS role cannot access owner authoring/workspace APIs
        assert client.get("/api/v1/merchant/workspace", headers=cs_headers).status_code == 403

        # Owner loads workspace
        ws = client.get("/api/v1/merchant/workspace", headers=owner_headers)
        assert ws.status_code == 200
        ws_data = ws.json()
        assert ws_data["tenant"]["id"] == "merchant_purespring"
        assert any(p["id"] == "ro600" for p in ws_data["products"])

        # Create a new mech_v1 SKU with USD + verify template-specific defaults & preview
        create_res = client.post(
            "/api/v1/merchant/products",
            headers=owner_headers,
            json={
                "model_code": "KF-300",
                "short_code": "kf300",
                "name_i18n": {"zh": "半自动商用咖啡机", "en": "KF-300 Espresso Machine"},
                "brand_name_i18n": {"zh": "净泉", "en": "PureSpring"},
                "template_type": "mech_v1",
                "currency": "USD",
                "unit_return_loss": 350.0,
                "channel_compliance_profile": "STANDARD_DIRECT",
            },
        )
        assert create_res.status_code == 200
        created = create_res.json()
        assert created["short_code"] == "kf300"

        # Newly created SKU is blocked (403) on live scan until authorized, while ?preview=1 works with mech_v1 defaults
        assert client.get("/api/h5/models/kf300").status_code == 403

        # Save draft edit on the guide (including unboxing_items & photo_check); live H5 stays 403 until authorized, ?preview=1 shows draft
        ws2 = client.get("/api/v1/merchant/workspace", headers=owner_headers).json()
        kf_prod = next(p for p in ws2["products"] if p["id"] == "kf300")
        assert kf_prod["currency"] == "USD"
        kf_guide = kf_prod["guides"][0]
        assert kf_guide["batch_thumb_url"] == "/cdn/h1_batch_std.webp"
        assert kf_guide["content"]["steps"][0]["poster_url"] == "/cdn/h1_s1_diagram.webp"
        assert len(kf_guide["content"]["unboxing_items"]) >= 2

        draft_content = dict(kf_guide["content"])
        draft_content["steps"][0]["title"]["zh"] = "第1步：草稿测试新标题"
        draft_content["steps"][0]["photo_check"] = {
            "enabled": True,
            "svg_mask_type": "tube_connector_horizontal",
            "pass_ref_img_url": "/cdn/h1_s1_pass.webp",
            "fail_ref_img_url": "/cdn/h1_s1_fail.webp",
            "difference_highlight": {"zh": "卡箍完全盖住接头", "en": "Clamp fully seated"},
            "min_confidence": 0.8,
            "physical_verify_tip": {"zh": "试机10秒", "en": "Test 10s"},
            "check_prompt": "Check clamp",
        }
        draft_content["unboxing_items"].append(
            {
                "id": "ub_extra",
                "name": {"zh": "备用密封圈 ×1", "en": "Backup Seal ×1"},
                "thumb_url": "/cdn/part_clamp.webp",
                "spare_sku": "SP-KF300-PART",
            }
        )

        # Update commercial loss benchmark & emergency_contact; confirm kf300 uses independent benchmark without overwriting merchant default
        prod_upd = client.put(
            "/api/v1/merchant/products/kf300",
            headers=owner_headers,
            json={
                "unit_return_loss": 420.0,
                "loss_confirmed_by": "张总",
                "spares": kf_prod["spares"],
                "emergency_contact": {"label": "技术专线", "phone": "400-123-4567", "email": "cs@kf300.com"},
            },
        )
        assert prod_upd.status_code == 200
        dash_all = client.get("/api/merchant/dashboard", headers=owner_headers).json()
        assert dash_all["unit_save_cost"] == 300.0
        dash_kf = client.get("/api/merchant/dashboard?model_id=kf300", headers=owner_headers).json()
        assert dash_kf["unit_save_cost"] == 420.0

        save_res = client.put(
            f"/api/v1/merchant/guides/{kf_guide['id']}",
            headers=owner_headers,
            json={
                "product_id": "kf300",
                "batch_code": kf_guide["batch_code"],
                "batch_label_i18n": kf_guide["batch_label_i18n"],
                "batch_thumb_url": kf_guide["batch_thumb_url"],
                "content": draft_content,
            },
        )
        assert save_res.status_code == 200
        assert save_res.json()["requires_authorization"] is True

        assert client.get("/api/h5/models/kf300").status_code == 403

        h5_preview = client.get("/api/h5/models/kf300?preview=1").json()
        assert h5_preview["config"]["batches"][0]["content"]["steps"][0]["title"]["zh"] == "第1步：草稿测试新标题"

        # Authorize guide -> live H5 immediately returns 200 with authorized content
        auth_res = client.post(
            f"/api/v1/merchant/guides/{kf_guide['id']}/authorize",
            headers=owner_headers,
            json={"confirmed_by": "张总"},
        )
        assert auth_res.status_code == 200
        assert auth_res.json()["content_confirmed_by"] == "张总"

        h5_live_after = client.get("/api/h5/models/kf300").json()
        assert h5_live_after["config"]["batches"][0]["content"]["steps"][0]["title"]["zh"] == "第1步：草稿测试新标题"
        assert h5_live_after["config"]["batches"][0]["content"]["steps"][0]["photo_check"]["enabled"] is True
        assert any(u["id"] == "ub_extra" for u in h5_live_after["config"]["batches"][0]["content"]["unboxing_items"])
        assert h5_live_after["config"]["emergency_contact"]["phone"] == "400-123-4567"

        # Saving a 2nd draft keeps previously authorized content live (200) while ?preview=1 shows the 2nd draft
        draft_content2 = dict(draft_content)
        draft_content2["steps"][0]["title"]["zh"] = "第1步：二次草稿未发布"
        client.put(
            f"/api/v1/merchant/guides/{kf_guide['id']}",
            headers=owner_headers,
            json={
                "product_id": "kf300",
                "batch_code": kf_guide["batch_code"],
                "batch_label_i18n": kf_guide["batch_label_i18n"],
                "batch_thumb_url": kf_guide["batch_thumb_url"],
                "content": draft_content2,
            },
        )
        assert client.get("/api/h5/models/kf300").json()["config"]["batches"][0]["content"]["steps"][0]["title"]["zh"] == "第1步：草稿测试新标题"
        assert client.get("/api/h5/models/kf300?preview=1").json()["config"]["batches"][0]["content"]["steps"][0]["title"]["zh"] == "第1步：二次草稿未发布"

        # Channel compliance toggle & sticker SVG preview/download
        bad_amz = client.put(
            "/api/v1/merchant/channels/ro600",
            headers=owner_headers,
            json={
                "channel_compliance_profile": "AMAZON_PURE_SUPPORT",
                "sticker_config_json": {"title": {"zh": "五星好评返现"}},
            },
        )
        assert bad_amz.status_code == 400

        ok_amz = client.put(
            "/api/v1/merchant/channels/ro600",
            headers=owner_headers,
            json={
                "channel_compliance_profile": "AMAZON_PURE_SUPPORT",
                "sticker_config_json": {
                    "anti_mix_tag": "RO-600G-AMZ",
                    "title": {"zh": "扫码看安装与排障指南", "en": "Scan for Setup & Support"},
                },
            },
        )
        assert ok_amz.status_code == 200

        ro_amz = client.get("/api/h5/models/ro600").json()
        assert ro_amz["cross_border_mode"] is True
        assert all(sp["reorder_url"] is None for sp in ro_amz["config"]["spares"])

        svg_res = client.get("/api/v1/sticker/ro600.svg?size=60x40&batch=RO-2026-CLIP&show_batch=1&tagline=SetupHelp")
        assert svg_res.status_code == 200
        assert svg_res.headers["content-type"].startswith("image/svg+xml")
        assert "60mm" in svg_res.text and "RO-2026-CLIP" in svg_res.text and "SetupHelp" in svg_res.text

        # Merchant compliance policy syncs immediately with H5
        comp_res = client.put(
            "/api/v1/merchant/compliance",
            headers=owner_headers,
            json={
                "mode": "STANDARD_DIRECT",
                "hide_external_links": False,
                "force_multilang": True,
                "show_no_return_notice": True,
            },
        )
        assert comp_res.status_code == 200
        ro_std = client.get("/api/h5/models/ro600").json()
        assert ro_std["cross_border_mode"] is False
        assert "de" in ro_std["config"]["batches"][0]["content"]["supported_langs"]
        assert "no_return_notice" in ro_std["config"]["emergency_contact"]
        assert ro_std["config"]["compliance_options"]["show_no_return_notice"] is True

        # Toggling show_no_return_notice=False & hide_external_links=True reflects directly in H5 payload
        comp_res2 = client.put(
            "/api/v1/merchant/compliance",
            headers=owner_headers,
            json={
                "mode": "STANDARD_DIRECT",
                "hide_external_links": True,
                "force_multilang": False,
                "show_no_return_notice": False,
            },
        )
        assert comp_res2.status_code == 200
        ro_restricted = client.get("/api/h5/models/ro600").json()
        assert ro_restricted["config"]["compliance_options"]["show_no_return_notice"] is False
        assert ro_restricted["config"]["compliance_options"]["hide_external_links"] is True
        assert "no_return_notice" not in ro_restricted["config"]["emergency_contact"]
        assert all(sp["reorder_url"] is None for sp in ro_restricted["config"]["spares"])

        # Webhook settings & real failure reporting (unreachable local port -> ok=False with real error)
        set_res = client.put(
            "/api/v1/merchant/settings",
            headers=owner_headers,
            json={
                "notify_webhook_url": "http://127.0.0.1:59999/dead-webhook",
                "contact_wechat": "zhang_ops",
                "webhook_platform": "feishu",
                "webhook_triggers": {"claim_created": True, "high_risk_fault": True},
            },
        )
        assert set_res.status_code == 200
        assert set_res.json()["contact_wechat"] == "zhang_ops"
        assert set_res.json()["deploy_config"]["webhook_platform"] == "feishu"

        hook_test = client.post("/api/v1/merchant/webhook/test", headers=owner_headers)
        assert hook_test.status_code == 200
        hook_data = hook_test.json()
        assert hook_data["ok"] is False
        assert hook_data["delivered"] is False
        assert hook_data["provider_code"] is not None

        # Clearing webhook URL persists None
        clr_res = client.put(
            "/api/v1/merchant/settings",
            headers=owner_headers,
            json={"notify_webhook_url": None, "contact_wechat": None},
        )
        assert clr_res.status_code == 200
        assert clr_res.json()["notify_webhook_url"] is None

        # True offline backup ZIP (index.html + data.json + assets/ + stickers/) + backup status metadata
        zip_res = client.get("/api/v1/merchant/backup/offline.zip", headers=owner_headers)
        assert zip_res.status_code == 200
        assert zip_res.headers["content-type"] == "application/zip"
        with zipfile.ZipFile(io.BytesIO(zip_res.content), "r") as zf:
            names = zf.namelist()
            assert "index.html" in names
            assert "data.json" in names
            assert "manifest.json" in names
            assert any(n.startswith("assets/") for n in names)
            assert any(n.startswith("stickers/sticker-ro600-") for n in names)
            html_text = zf.read("index.html").decode("utf-8")
            assert "__AKKK_OFFLINE_DATA__" in html_text
            assert "./assets/" in html_text

        status_res = client.get("/api/v1/merchant/backup/status", headers=owner_headers)
        assert status_res.status_code == 200
        st_data = status_res.json()
        assert st_data["models_count"] >= 2
        assert st_data["last_backup"]["size_bytes"] == len(zip_res.content)


def test_soft_limiter_ai_budget_lock_and_72h_photo_cleanup(tmp_path: Path):
    with TestClient(app) as client:
        # 25 consecutive AI assist hits from the same IP never return 429; after 20th hit allow_live degrades cleanly
        for i in range(25):
            r = client.post(
                "/api/h5/ai-assist",
                json={"model_id": "ro600", "question": "滤芯怎么复位？", "lang": "zh"},
                headers={"X-Forwarded-For": "203.0.113.55"},
            )
            assert r.status_code == 200
            body = r.json()
            assert body["status"] == "ANSWERED"
            assert body["source"] == "rule_fallback"

        # 72h orphan upload cleanup deletes >72h unbound files while keeping claim-bound & fresh files
        bound_file = tmp_path / "claim_bound.jpg"
        old_orphan = tmp_path / "orphan_old.jpg"
        fresh_orphan = tmp_path / "orphan_fresh.jpg"
        bound_file.write_bytes(b"bound")
        old_orphan.write_bytes(b"old")
        fresh_orphan.write_bytes(b"fresh")

        now_dt = datetime.now(timezone.utc)
        old_ts = (now_dt - timedelta(hours=80)).timestamp()
        fresh_ts = (now_dt - timedelta(hours=5)).timestamp()
        os.utime(bound_file, (old_ts, old_ts))
        os.utime(old_orphan, (old_ts, old_ts))
        os.utime(fresh_orphan, (fresh_ts, fresh_ts))

        async def _seed_claim_and_purge():
            async with AsyncSessionLocal() as db:
                db.add(
                    ClaimTicket(
                        id="clm_purge_test",
                        merchant_id="merchant_purespring",
                        model_id="ro600",
                        code="P9K2",
                        part_name="蓝色卡扣",
                        photo_url="/uploads/claim_bound.jpg",
                        status="PENDING",
                    )
                )
                await db.commit()
                return await purge_expired_unbound_uploads(
                    db,
                    retention_hours=72,
                    now=now_dt,
                    upload_dir=tmp_path,
                )

        summary = asyncio.run(_seed_claim_and_purge())
        assert summary["deleted_files"] == 1
        assert summary["preserved_bound"] == 1
        assert bound_file.exists()
        assert fresh_orphan.exists()
        assert not old_orphan.exists()


def test_build_boss_demo_cli_creates_authorized_model_and_kit():
    backend_dir = Path(__file__).resolve().parents[1]
    root_dir = backend_dir.parent
    script_path = backend_dir / "tools" / "build_boss_demo.py"
    short_code = "t9demo"
    guide_file = backend_dir / "app" / "data" / "guides" / f"{short_code}.json"
    outreach_dir = root_dir / "outreach" / short_code

    try:
        res = subprocess.run(
            [
                sys.executable,
                str(script_path),
                "--short-code",
                short_code,
                "--model-code",
                "T9-200A",
                "--brand",
                "极萃测试品牌",
                "--product",
                "半自动咖啡机",
                "--template",
                "water_v1",
                "--region",
                "cn",
                "--return-loss",
                "320",
                "--reviews",
                "蒸汽管不出水|手柄漏水|报错E02",
            ],
            cwd=str(backend_dir),
            env={**os.environ},
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, res.stderr
        svg_path = outreach_dir / f"sticker_{short_code}_50x30.svg"
        kit_path = outreach_dir / "boss_outreach_kit.md"
        assert guide_file.is_file()
        assert svg_path.is_file() and "<svg" in svg_path.read_text(encoding="utf-8")
        assert kit_path.is_file() and "T9-200A" in kit_path.read_text(encoding="utf-8")

        with TestClient(app) as client:
            h5_res = client.get(f"/api/h5/models/{short_code}")
            assert h5_res.status_code == 200
            assert h5_res.json()["code"] == "T9-200A"
    finally:
        guide_file.unlink(missing_ok=True)
        if outreach_dir.exists():
            for p in outreach_dir.iterdir():
                p.unlink(missing_ok=True)
            outreach_dir.rmdir()


def test_ai_engine_1_manual_parse_and_cli_integration():
    with TestClient(app) as client:
        owner_login = client.post("/api/v1/merchant/login", json={"username": "purespring_boss", "password": "akkk2026"})
        owner_headers = {"Authorization": f"Bearer {owner_login.json()['access_token']}"}
        cs_login = client.post("/api/merchant/login", json={"username": "purespring_cs", "password": "akkk2026"})
        cs_headers = {"Authorization": f"Bearer {cs_login.json()['access_token']}"}

        # CS forbidden, empty payload rejected
        assert (
            client.post(
                "/api/v1/merchant/ai/parse-manual",
                headers=cs_headers,
                json={"model_code": "RO-700", "manual_text": "test"},
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/api/v1/merchant/ai/parse-manual",
                headers=owner_headers,
                json={"model_code": "RO-700", "manual_text": "", "bad_reviews_text": ""},
            ).status_code
            == 400
        )

        res = client.post(
            "/api/v1/merchant/ai/parse-manual",
            headers=owner_headers,
            json={
                "model_code": "RO-700",
                "product_name": "RO-700G 净水器",
                "template_type": "water_v1",
                "region_profile": "cn",
                "manual_text": (
                    "1. 关闭冷水角阀，三通球阀缠12圈生料带拧紧。\n"
                    "2. 白色PE水管插到底18mm并卡入蓝色卡扣。\n"
                    "3. 通水冲洗3分钟排尽空气。\n"
                    "4. 半年更换PPC滤芯后长按复位键3秒清零红灯。"
                ),
                "bad_reviews_text": (
                    "通水后嗡嗡响不出水报错 AIR-01\n"
                    "接头漏水，原来没装蓝色卡扣\n"
                    "换完滤芯红灯不灭"
                ),
            },
        )
        assert res.status_code == 200
        data = res.json()
        steps = data["content"]["steps"]
        install_steps = [s for s in steps if s["scene"] == "unboxing_install"]
        ops_steps = [s for s in steps if s["scene"] == "daily_operation"]
        assert 3 <= len(install_steps) <= 4
        assert len(ops_steps) >= 1
        assert 1 <= len(data["content"]["fault_cards"]) <= 5
        assert len(data["spares"]) >= 1
        assert all(s["title"].get("zh") and s["title"].get("en") for s in steps)
        assert "spec_desc" in data["spares"][0] and "allow_free_claim" in data["spares"][0]

        # Also verifies contact extraction (phone & email) from raw manual text
        res_contact = client.post(
            "/api/v1/merchant/ai/parse-manual",
            headers=owner_headers,
            json={
                "model_code": "RO-701",
                "manual_text": "1. 关闭冷水角阀。\n售后专线：400-888-9900，邮箱 support@purespring.example.com",
            },
        )
        assert res_contact.status_code == 200
        ec = res_contact.json()["emergency_contact"]
        assert ec["phone"] == "400-888-9900"
        assert ec["email"] == "support@purespring.example.com"


def test_service_tab_full_closed_loop_persistence_and_h5_sync():
    with TestClient(app) as client:
        owner_login = client.post("/api/v1/merchant/login", json={"username": "purespring_boss", "password": "akkk2026"})
        owner_headers = {"Authorization": f"Bearer {owner_login.json()['access_token']}"}

        upd = client.put(
            "/api/v1/merchant/products/ro600",
            headers=owner_headers,
            json={
                "unit_return_loss": 330.0,
                "loss_confirmed_by": "王总",
                "spares": [
                    {
                        "sku": "SP-CLIP-06",
                        "name_i18n": {"zh": "3分蓝色C型防漏卡扣", "en": "Blue C-Clip"},
                        "part_cost": 4.5,
                        "reorder_url": "https://example.com/clip",
                        "image_url": "/cdn/part_clip.webp",
                        "spec_desc": {"zh": "标准3分快接卡扣", "en": "Standard 3/8 clip"},
                        "allow_free_claim": True,
                    },
                    {
                        "sku": "SP-RO-MEMBRANE",
                        "name_i18n": {"zh": "RO反渗透主膜滤芯", "en": "RO Membrane"},
                        "part_cost": 199.0,
                        "reorder_url": "https://example.com/ro-membrane",
                        "image_url": "/cdn/ro_ops_filter.webp",
                        "spec_desc": {"zh": "建议每24个月更换", "en": "Replace every 24 months"},
                        "allow_free_claim": False,
                    },
                ],
                "emergency_contact": {
                    "label": "净泉官方服务热线",
                    "phone": "400-999-6001",
                    "email": "care@purespring.example.com",
                    "note": "先断电再拆管",
                },
                "service_commitments": [
                    {"title": {"zh": "小件破损免费补", "en": "Free Small Part"}, "desc": {"zh": "拍照秒出单", "en": "Photo claim"}},
                    {"title": {"zh": "先排障再退换", "en": "Fix First"}, "desc": {"zh": "省去拆机麻烦", "en": "Avoid return"}},
                    {"title": {"zh": "终身扫码质保", "en": "QR Support"}, "desc": {"zh": "一机一码", "en": "1-unit 1-QR"}},
                ],
                "safety_notice_preset": "water",
                "safety_notice_custom": {"zh": "", "en": ""},
            },
        )
        assert upd.status_code == 200

        h5 = client.get("/api/h5/models/ro600").json()
        cfg = h5["config"]
        assert cfg["emergency_contact"]["phone"] == "400-999-6001"
        assert cfg["emergency_contact"]["email"] == "care@purespring.example.com"
        assert cfg["safety_notice_preset"] == "water"
        assert len(cfg["service_commitments"]) == 3
        assert cfg["service_commitments"][0]["title"]["zh"] == "小件破损免费补"
        assert cfg["spares"][0]["allow_free_claim"] is True
        assert cfg["spares"][1]["allow_free_claim"] is False
        assert cfg["spares"][1]["spec_desc"]["zh"] == "建议每24个月更换"

        # Under AMAZON_PURE_SUPPORT, domestic phone is stripped when email is present
        client.put(
            "/api/v1/merchant/channels/ro600",
            headers=owner_headers,
            json={"channel_compliance_profile": "AMAZON_PURE_SUPPORT", "sticker_config_json": {}},
        )
        h5_amz = client.get("/api/h5/models/ro600").json()["config"]
        assert "phone" not in h5_amz["emergency_contact"]
        assert h5_amz["emergency_contact"]["email"] == "care@purespring.example.com"


def test_ai_engine_2_colloquial_triage_cards_and_zero_hallucination():
    with TestClient(app) as client:
        # 1. Colloquial install question -> install_step card
        r_inst = client.post(
            "/api/h5/ai-assist",
            json={"model_id": "ro600", "question": "哪个口接进水", "lang": "zh"},
        )
        assert r_inst.status_code == 200
        d_inst = r_inst.json()
        assert d_inst["intent"] == "install"
        assert d_inst["matched_card"]["card_type"] == "install_step"
        assert d_inst["matched_card"]["card_id"] == "ro_step_2"

        # 2. Colloquial filter reset question -> daily_operation card
        r_ops = client.post(
            "/api/h5/ai-assist",
            json={"model_id": "ro600", "question": "换完滤芯红灯怎么消", "lang": "zh"},
        )
        assert r_ops.status_code == 200
        d_ops = r_ops.json()
        assert d_ops["intent"] == "daily_operation"
        assert d_ops["matched_card"]["card_type"] == "daily_operation"
        assert d_ops["matched_card"]["card_id"] == "ro_ops_1"

        # 3. Colloquial symptom -> fault_card
        r_fault = client.post(
            "/api/h5/ai-assist",
            json={"model_id": "ro600", "question": "嗡嗡响不出水", "lang": "zh"},
        )
        assert r_fault.status_code == 200
        d_fault = r_fault.json()
        assert d_fault["intent"] == "fault"
        assert d_fault["matched_card"]["card_type"] == "fault_card"
        assert d_fault["matched_card"]["card_id"] == "ro_fault_air_lock"

        # 4. Hazard keywords abort immediately at 0ms
        r_haz = client.post(
            "/api/h5/ai-assist",
            json={"model_id": "h1heat", "question": "可以自己拆机改装油路吗？", "lang": "zh"},
        )
        assert r_haz.status_code == 200
        d_haz = r_haz.json()
        assert d_haz["status"] == "HAZARD_ABORT"
        assert d_haz["source"] == "rule_hazard"
        assert d_haz["matched_card"] is None

        # 5. Unrelated question -> zero hallucination (no matched_card)
        r_unk = client.post(
            "/api/h5/ai-assist",
            json={"model_id": "ro600", "question": "明天上海天气怎么样", "lang": "zh"},
        )
        assert r_unk.status_code == 200
        d_unk = r_unk.json()
        assert d_unk["intent"] == "unknown"
        assert d_unk["matched_card"] is None


def test_ai_engine_3_photo_preaudit_blocks_junk_and_saves_note():
    with TestClient(app) as client:
        dark_up = client.post(
            "/api/h5/upload",
            files={"file": ("dark.jpg", _make_image_bytes("JPEG", variant="black"), "image/jpeg")},
        ).json()
        flat_up = client.post(
            "/api/h5/upload",
            files={"file": ("flat.jpg", _make_image_bytes("JPEG", variant="blank_flat"), "image/jpeg")},
        ).json()
        good_up = client.post(
            "/api/h5/upload",
            files={"file": ("good.jpg", _make_image_bytes("JPEG", variant="clear_hardware"), "image/jpeg")},
        ).json()

        # Pitch-black photo is rejected with clear retake message
        bad_dark = client.post(
            "/api/h5/claims",
            json={"model_id": "ro600", "part_name": "蓝色卡扣", "photo_url": dark_up["photo_url"]},
        )
        assert bad_dark.status_code == 400
        assert "暗" in bad_dark.json()["detail"] or "黑" in bad_dark.json()["detail"]

        # Featureless / blurry flat photo is rejected
        bad_flat = client.post(
            "/api/h5/claims",
            json={"model_id": "ro600", "part_name": "蓝色卡扣", "photo_url": flat_up["photo_url"]},
        )
        assert bad_flat.status_code == 400
        assert "模糊" in bad_flat.json()["detail"] or "细节" in bad_flat.json()["detail"]

        # Clear photo succeeds and persists ai_audit_note across H5, merchant lookup, and CSV export
        ok_claim = client.post(
            "/api/h5/claims",
            json={"model_id": "ro600", "part_name": "3分蓝色C型防漏卡扣", "photo_url": good_up["photo_url"]},
        )
        assert ok_claim.status_code == 201
        cdata = ok_claim.json()
        assert cdata["ai_audit_note"] and cdata["ai_audit_note"].startswith("AI初审")

        cs_login = client.post("/api/merchant/login", json={"username": "purespring_cs", "password": "akkk2026"})
        cs_headers = {"Authorization": f"Bearer {cs_login.json()['access_token']}"}
        lookup = client.get(f"/api/merchant/claims/lookup?code={cdata['code']}", headers=cs_headers)
        assert lookup.status_code == 200
        assert lookup.json()["ai_audit_note"] == cdata["ai_audit_note"]

        csv_res = client.get("/api/merchant/claims/export", headers=cs_headers)
        assert csv_res.status_code == 200
        assert "AI视觉初审" in csv_res.content.decode("utf-8-sig")

        for up in (dark_up, flat_up, good_up):
            (UPLOAD_DIR / Path(up["photo_url"]).name).unlink(missing_ok=True)


def test_merchant_video_upload_and_safe_delete_protection():
    uploaded_video_paths: list[Path] = []
    try:
        with TestClient(app) as client:
            owner_token = client.post(
                "/api/merchant/login",
                json={"username": "purespring_boss", "password": "akkk2026"},
            ).json()["access_token"]
            owner_headers = {"Authorization": f"Bearer {owner_token}"}

            cs_token = client.post(
                "/api/merchant/login",
                json={"username": "purespring_cs", "password": "akkk2026"},
            ).json()["access_token"]
            cs_headers = {"Authorization": f"Bearer {cs_token}"}

            # 1. CS role forbidden
            r_cs = client.post(
                "/api/v1/merchant/media/video",
                headers=cs_headers,
                files={"file": ("clip.mp4", b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00", "video/mp4")},
            )
            assert r_cs.status_code == 403

            # 2. Invalid extension -> 400
            r_ext = client.post(
                "/api/v1/merchant/media/video",
                headers=owner_headers,
                files={"file": ("bad.txt", b"hello world video", "text/plain")},
            )
            assert r_ext.status_code == 400

            # 3. Invalid MP4 container header -> 400
            r_bad_hdr = client.post(
                "/api/v1/merchant/media/video",
                headers=owner_headers,
                files={"file": ("fake.mp4", b"NOT_AN_MP4_CONTAINER_HEADER", "video/mp4")},
            )
            assert r_bad_hdr.status_code == 400

            # 4. Oversized > 15MB -> 400
            oversized = b"\x00\x00\x00\x18ftypisom" + (b"\x00" * (15 * 1024 * 1024 + 32))
            r_big = client.post(
                "/api/v1/merchant/media/video",
                headers=owner_headers,
                files={"file": ("huge.mp4", oversized, "video/mp4")},
            )
            assert r_big.status_code == 400

            # 5. Valid MP4 upload -> 200 & saved under /cdn/merchant/{merchant_id}/
            valid_mp4 = b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2mp41" + (b"\x00" * 128)
            r_ok = client.post(
                "/api/v1/merchant/media/video",
                headers=owner_headers,
                files={"file": ("step1.mp4", valid_mp4, "video/mp4")},
            )
            assert r_ok.status_code == 200
            vdata = r_ok.json()
            assert vdata["url"].startswith("/cdn/merchant/merchant_purespring/vid_")
            assert vdata["url"].endswith(".mp4")
            assert vdata["size_bytes"] > 0
            assert isinstance(vdata["transcoded"], bool)
            saved_path = GENERATED_CDN_DIR / vdata["url"].removeprefix("/cdn/")
            assert saved_path.exists()
            uploaded_video_paths.append(saved_path)

            # 6. Product with VERIFIED claim cannot be hard-deleted (409)
            claim_img = Image.new("RGB", (320, 240), (235, 240, 245))
            cdraw = ImageDraw.Draw(claim_img)
            cdraw.rectangle([40, 40, 280, 200], fill=(30, 80, 160), outline=(20, 20, 20), width=4)
            cdraw.line([40, 40, 280, 200], fill=(255, 255, 255), width=5)
            claim_buf = io.BytesIO()
            claim_img.save(claim_buf, format="JPEG", quality=92)
            up_claim = client.post(
                "/api/h5/upload",
                files={"file": ("claim.jpg", claim_buf.getvalue(), "image/jpeg")},
            ).json()
            c_post = client.post(
                "/api/h5/claims",
                json={"model_id": "ro600", "part_name": "蓝色防漏卡扣", "photo_url": up_claim["photo_url"]},
            )
            assert c_post.status_code in (200, 201), c_post.text
            claim_res = c_post.json()
            v_res = client.post(
                f"/api/merchant/claims/{claim_res['code']}/verify",
                headers=cs_headers,
                json={"remark": "SF-DEL-LOCK"},
            )
            assert v_res.status_code == 200
            r_del_locked = client.delete("/api/v1/merchant/products/ro600", headers=owner_headers)
            assert r_del_locked.status_code == 409
            (UPLOAD_DIR / Path(up_claim["photo_url"]).name).unlink(missing_ok=True)

            # 7. Temp product + multi-batch toggle & safe delete lifecycle
            r_create = client.post(
                "/api/v1/merchant/products",
                headers=owner_headers,
                json={
                    "model_code": "DEL-99",
                    "short_code": "del99",
                    "name_i18n": {"zh": "测试待删机型", "en": "Delete Test SKU"},
                    "brand_name_i18n": {"zh": "净泉", "en": "PureSpring"},
                    "template_type": "water_v1",
                    "currency": "CNY",
                    "unit_return_loss": 280,
                    "channel_compliance_profile": "STANDARD_DIRECT",
                },
            )
            assert r_create.status_code == 200
            batch1_id = r_create.json()["guide_id"]

            r_auth1 = client.post(
                f"/api/v1/merchant/guides/{batch1_id}/authorize",
                headers=owner_headers,
                json={"confirmed_by": "张总"},
            )
            assert r_auth1.status_code == 200

            r_batch2 = client.post(
                "/api/v1/merchant/guides",
                headers=owner_headers,
                json={
                    "product_id": "del99",
                    "batch_code": "DEL-V2",
                    "batch_label_i18n": {"zh": "第二批次", "en": "Batch 2"},
                    "content": {
                        "schema_version": "1.2",
                        "supported_langs": ["zh", "en"],
                        "spec_options": [],
                        "unboxing_items": [],
                        "steps": [
                            {
                                "step_id": "s1",
                                "scene": "unboxing_install",
                                "apply_specs": [],
                                "title": {"zh": "第一步", "en": "Step 1"},
                                "instruction": {"zh": "检查机身", "en": "Inspect unit"},
                                "poster_url": "/cdn/ro_s1_diagram.webp",
                                "hotspots": [],
                                "quick_faqs": [],
                            }
                        ],
                        "fault_cards": [],
                    },
                },
            )
            assert r_batch2.status_code == 200
            batch2_id = r_batch2.json()["guide_id"]

            # Deactivate batch 2 works; cannot deactivate last active batch 1
            assert (
                client.patch(
                    f"/api/v1/merchant/guides/{batch2_id}/status",
                    headers=owner_headers,
                    json={"is_active": False},
                ).status_code
                == 200
            )
            assert (
                client.patch(
                    f"/api/v1/merchant/guides/{batch1_id}/status",
                    headers=owner_headers,
                    json={"is_active": False},
                ).status_code
                == 400
            )

            # Delete batch 2 -> ok; deleting remaining batch 1 -> 400
            r_del_b2 = client.delete(f"/api/v1/merchant/guides/{batch2_id}", headers=owner_headers)
            assert r_del_b2.status_code == 200
            assert r_del_b2.json()["remaining_batches"] == 1
            assert client.delete(f"/api/v1/merchant/guides/{batch1_id}", headers=owner_headers).status_code == 400

            # Delete clean test product del99 -> 200 & 404 on lookup
            r_del_prod = client.delete("/api/v1/merchant/products/del99", headers=owner_headers)
            assert r_del_prod.status_code == 200
            assert r_del_prod.json()["deleted"] is True
            assert client.get("/api/h5/models/del99").status_code == 404
    finally:
        for p in uploaded_video_paths:
            p.unlink(missing_ok=True)


def test_sticker_302_entry_domain_isolation_and_query_passthrough():
    from app.core.config import settings
    from app.services.sticker_svc import _qr_svg_path, render_sticker_svg_from_data

    svg_text = render_sticker_svg_from_data(
        short_code="ro600",
        model_code="RO-600G",
        region_profile="cn",
        compliance="STANDARD_DIRECT",
        sticker_cfg={"title": {"zh": "扫码看安装"}},
        batch_code="B2026A",
        show_batch=True,
    )
    expected_entry_url = f"{settings.entry_short_base_url.rstrip('/')}/ro600?batch=B2026A"
    legacy_direct_url = f"{settings.public_base_url.rstrip('/')}/s/ro600?batch=B2026A"
    expected_rects, _ = _qr_svg_path(expected_entry_url)
    legacy_rects, _ = _qr_svg_path(legacy_direct_url)

    assert f'data-scan-url="{expected_entry_url}"' in svg_text
    assert expected_rects in svg_text
    assert legacy_rects not in svg_text

    # Custom entry_base override works cleanly too
    svg_prod = render_sticker_svg_from_data(
        short_code="ro600",
        model_code="RO-600G",
        region_profile="cn",
        compliance="STANDARD_DIRECT",
        sticker_cfg={"title": {"zh": "扫码看安装"}},
        base_url="https://qr.example.com/g/",
        batch_code="B2026B",
        show_batch=True,
    )
    prod_rects, _ = _qr_svg_path("https://qr.example.com/g/ro600?batch=B2026B")
    assert 'data-scan-url="https://qr.example.com/g/ro600?batch=B2026B"' in svg_prod
    assert prod_rects in svg_prod

    # GET /g/{model_id} returns 302 and preserves all query params
    with TestClient(app) as client:
        r_redir = client.get(
            "/g/ro600?batch=RO-2026-CLIP&lang=en&utm=sticker",
            follow_redirects=False,
        )
        assert r_redir.status_code == 302
        assert r_redir.headers["location"] == (
            f"{settings.public_base_url.rstrip('/')}/s/ro600?batch=RO-2026-CLIP&lang=en&utm=sticker"
        )


def test_idempotent_db_migration_preserves_existing_data(tmp_path: Path):
    from sqlalchemy.ext.asyncio import create_async_engine

    legacy_db = tmp_path / "legacy_akkk.db"
    conn = sqlite3.connect(legacy_db)
    conn.executescript(
        """
        CREATE TABLE merchants (
            id VARCHAR(64) PRIMARY KEY,
            name VARCHAR(128) NOT NULL,
            unit_save_cost FLOAT NOT NULL DEFAULT 300.0,
            currency VARCHAR(8) NOT NULL DEFAULT 'CNY',
            cross_border_mode BOOLEAN NOT NULL DEFAULT 0
        );
        CREATE TABLE merchant_users (
            id VARCHAR(64) PRIMARY KEY,
            merchant_id VARCHAR(64) NOT NULL,
            username VARCHAR(64) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            role VARCHAR(16) NOT NULL DEFAULT 'cs'
        );
        CREATE TABLE product_models (
            id VARCHAR(64) PRIMARY KEY,
            merchant_id VARCHAR(64) NOT NULL,
            code VARCHAR(64) UNIQUE NOT NULL,
            config_json JSON NOT NULL
        );
        CREATE TABLE telemetry_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            merchant_id VARCHAR(64) NOT NULL,
            model_id VARCHAR(64) NOT NULL,
            event_type VARCHAR(32) NOT NULL,
            fault_id VARCHAR(64),
            created_at DATETIME NOT NULL
        );
        CREATE TABLE claim_tickets (
            id VARCHAR(64) PRIMARY KEY,
            merchant_id VARCHAR(64) NOT NULL,
            model_id VARCHAR(64) NOT NULL,
            code VARCHAR(16) UNIQUE NOT NULL,
            part_name VARCHAR(128) NOT NULL,
            fault_trace VARCHAR(256),
            photo_url VARCHAR(512) NOT NULL,
            status VARCHAR(16) NOT NULL DEFAULT 'PENDING',
            remark TEXT,
            verified_at DATETIME,
            created_at DATETIME NOT NULL
        );
        INSERT INTO merchants (id, name, unit_save_cost, currency, cross_border_mode)
            VALUES ('m_legacy', '老厂测试', 280.0, 'CNY', 0);
        INSERT INTO claim_tickets (id, merchant_id, model_id, code, part_name, photo_url, status, created_at)
            VALUES ('c_legacy', 'm_legacy', 'm1', 'L9K2', '旧版密封圈', '/uploads/old.jpg', 'VERIFIED', '2026-12-01T00:00:00Z');
        """
    )
    conn.commit()
    conn.close()

    async def _migrate_twice():
        tmp_engine = create_async_engine(f"sqlite+aiosqlite:///{legacy_db.as_posix()}")
        try:
            await init_db_tables(tmp_engine)
            await init_db_tables(tmp_engine)
        finally:
            await tmp_engine.dispose()

    asyncio.run(_migrate_twice())

    conn2 = sqlite3.connect(legacy_db)
    claim_cols = {row[1] for row in conn2.execute("PRAGMA table_info(claim_tickets)").fetchall()}
    telem_cols = {row[1] for row in conn2.execute("PRAGMA table_info(telemetry_events)").fetchall()}
    legacy_row = conn2.execute(
        "SELECT code, part_name, spare_part_cost, return_loss_avoided, outcome FROM claim_tickets WHERE id='c_legacy'"
    ).fetchone()
    conn2.close()

    assert {"device_fp_hash", "spare_part_cost", "return_loss_avoided", "outcome", "verified_by", "ai_audit_note"} <= claim_cols
    assert "device_fp_hash" in telem_cols
    assert legacy_row == ("L9K2", "旧版密封圈", 0.0, 0.0, "UNVERIFIED")


def test_honest_ledger_multi_model_cost_deduction_and_7day_clawback():
    with TestClient(app) as client:
        owner_login = client.post("/api/v1/merchant/login", json={"username": "purespring_boss", "password": "akkk2026"})
        owner_headers = {"Authorization": f"Bearer {owner_login.json()['access_token']}"}
        cs_login = client.post("/api/merchant/login", json={"username": "purespring_cs", "password": "akkk2026"})
        cs_headers = {"Authorization": f"Bearer {cs_login.json()['access_token']}"}

        # Create second model under same merchant with independent unit_return_loss=500 and spare cost=20
        create_res = client.post(
            "/api/v1/merchant/products",
            headers=owner_headers,
            json={
                "model_code": "RO-800PRO",
                "short_code": "ro800",
                "name_i18n": {"zh": "RO-800PRO 旗舰净水器", "en": "RO-800PRO"},
                "brand_name_i18n": {"zh": "净泉", "en": "PureSpring"},
                "template_type": "water_v1",
                "currency": "CNY",
                "unit_return_loss": 500.0,
                "channel_compliance_profile": "STANDARD_DIRECT",
            },
        )
        assert create_res.status_code == 200
        ws = client.get("/api/v1/merchant/workspace", headers=owner_headers).json()
        ro800_prod = next(p for p in ws["products"] if p["id"] == "ro800")

        # Update ro800 commercials (500.0) & ro600 commercials (300.0) -> must stay isolated
        assert (
            client.put(
                "/api/v1/merchant/products/ro800",
                headers=owner_headers,
                json={
                    "unit_return_loss": 500.0,
                    "loss_confirmed_by": "王总",
                    "spares": [
                        {
                            "sku": "SP-RO800-PUMP",
                            "name_i18n": {"zh": "RO800静音增压泵", "en": "Booster Pump"},
                            "part_cost": 20.0,
                            "allow_free_claim": True,
                        }
                    ],
                },
            ).status_code
            == 200
        )
        # Verify merchant default unit_save_cost is NOT overwritten by ro800's 500.0
        assert client.get("/api/merchant/dashboard", headers=owner_headers).json()["unit_save_cost"] == 300.0
        assert client.get("/api/merchant/dashboard?model_id=ro800", headers=owner_headers).json()["unit_save_cost"] == 500.0
        # Authorize ro800 guide for completeness
        client.post(
            f"/api/v1/merchant/guides/{ro800_prod['guides'][0]['id']}/authorize",
            headers=owner_headers,
            json={"confirmed_by": "王总"},
        )

        img_bytes = _make_image_bytes("JPEG")
        up1 = client.post("/api/h5/upload", files={"file": ("c1.jpg", img_bytes, "image/jpeg")}).json()
        up2 = client.post("/api/h5/upload", files={"file": ("c2.jpg", img_bytes, "image/jpeg")}).json()

        # Claim 1 on ro600: matches SP-CLIP-06 (part_cost=4.5, ro600 loss=300.0)
        c1 = client.post(
            "/api/h5/claims",
            json={
                "model_id": "ro600",
                "part_name": "蓝色C型卡扣",
                "fault_trace": "__UNBOXING__",
                "photo_url": up1["photo_url"],
            },
            headers={"X-AK-DID": "dev_fp_001"},
        ).json()
        # Claim 2 on ro800: matches SP-RO800-PUMP (part_cost=20.0, ro800 loss=500.0)
        c2 = client.post(
            "/api/h5/claims",
            json={
                "model_id": "ro800",
                "part_name": "RO800静音增压泵",
                "fault_trace": "ro_fault_pump",
                "photo_url": up2["photo_url"],
            },
            headers={"X-AK-DID": "dev_fp_002"},
        ).json()

        # Verify both claims
        v1 = client.post(f"/api/merchant/claims/{c1['code']}/verify", headers=cs_headers, json={"remark": "SF-1"}).json()
        v2 = client.post(f"/api/merchant/claims/{c2['code']}/verify", headers=cs_headers, json={"remark": "SF-2"}).json()
        assert v1["outcome"] == "INTERCEPTED_RETURN"
        assert v1["spare_part_cost"] == 4.5
        assert v1["return_loss_avoided"] == 300.0
        assert v1["net_saved_amount"] == 295.5

        assert v2["outcome"] == "INTERCEPTED_RETURN"
        assert v2["spare_part_cost"] == 20.0
        assert v2["return_loss_avoided"] == 500.0
        assert v2["net_saved_amount"] == 480.0

        # Dashboard honest ledger: hard_net_saved = 295.5 + 480 = 775.5, total_spare_cost = 24.5
        dash = client.get("/api/merchant/dashboard", headers=owner_headers).json()
        assert dash["verified_claims_count"] == 2
        assert dash["hard_net_saved"] == 775.5
        assert dash["total_spare_cost"] == 24.5
        assert dash["still_returned_count"] == 0
        assert dash["cs_leaderboard"][0]["net_saved_amount"] == 775.5
        assert dash["pilot_milestone"]["effective_interceptions"] == 2
        assert dash["pilot_milestone"]["status"] == "COLLECTING"

        # Clawback c2 within 7 days -> mark STILL_RETURNED (remark preserved)
        claw = client.patch(
            f"/api/merchant/claims/{c2['code']}/outcome",
            headers=cs_headers,
            json={"outcome": "STILL_RETURNED"},
        )
        assert claw.status_code == 200
        claw_data = claw.json()
        assert claw_data["outcome"] == "STILL_RETURNED"
        assert claw_data["status"] == "VERIFIED"
        assert claw_data["remark"] == "SF-2"
        assert claw_data["net_saved_amount"] == 0.0

        dash_after = client.get("/api/merchant/dashboard", headers=owner_headers).json()
        assert dash_after["verified_claims_count"] == 1
        assert dash_after["still_returned_count"] == 1
        assert dash_after["hard_net_saved"] == 295.5
        assert dash_after["total_spare_cost"] == 24.5
        assert dash_after["cs_leaderboard"][0]["verified_count"] == 1
        assert dash_after["cs_leaderboard"][0]["net_saved_amount"] == 295.5

        # Summary reflects total=2, verified=2, still_returned=1, effective_verified=1
        summary = client.get("/api/merchant/claims/summary", headers=cs_headers).json()
        assert summary == {
            "total": 2,
            "pending": 0,
            "verified": 2,
            "still_returned": 1,
            "effective_verified": 1,
        }

        # CSV export supports model_id/status filter and includes 3 new accounting columns
        exp = client.get("/api/merchant/claims/export?model_id=ro800&status=STILL_RETURNED", headers=owner_headers)
        assert exp.status_code == 200
        rows = list(csv.reader(io.StringIO(exp.content.decode("utf-8-sig"))))
        header = rows[0]
        assert "核销结果(拦截/仍退货)" in header
        assert "配件成本" in header
        assert "净省金额" in header
        assert len(rows) == 2
        assert rows[1][header.index("核销口令")] == c2["code"]
        assert rows[1][header.index("核销结果(拦截/仍退货)")] == "仍退货"
        assert rows[1][header.index("配件成本")] == "20.00"
        assert rows[1][header.index("净省金额")] == "0.00"

        # Undo accidental verify -> UNVERIFIED reverts status back to PENDING
        undo = client.patch(
            f"/api/merchant/claims/{c1['code']}/outcome",
            headers=cs_headers,
            json={"outcome": "UNVERIFIED", "remark": "客服误点撤回"},
        )
        assert undo.status_code == 200
        assert undo.json()["status"] == "PENDING"
        assert undo.json()["outcome"] == "UNVERIFIED"
        assert undo.json()["verified_by"] is None

        # > 7 days clawback window is rejected with 400
        async def _age_ticket():
            async with AsyncSessionLocal() as db:
                from sqlalchemy import update

                old_dt = datetime.now(timezone.utc) - timedelta(days=9)
                await db.execute(
                    update(ClaimTicket)
                    .where(ClaimTicket.code == c2["code"])
                    .values(verified_at=old_dt, created_at=old_dt)
                )
                await db.commit()

        asyncio.run(_age_ticket())
        too_late = client.patch(
            f"/api/merchant/claims/{c2['code']}/outcome",
            headers=cs_headers,
            json={"outcome": "INTERCEPTED_RETURN"},
        )
        assert too_late.status_code == 400

        for up in (up1, up2):
            (UPLOAD_DIR / Path(up["photo_url"]).name).unlink(missing_ok=True)


def test_dup_claim_alert_search_pagination_uv_bot_filter_and_range():
    with TestClient(app) as client:
        owner_login = client.post("/api/v1/merchant/login", json={"username": "purespring_boss", "password": "akkk2026"})
        owner_headers = {"Authorization": f"Bearer {owner_login.json()['access_token']}"}
        cs_login = client.post("/api/merchant/login", json={"username": "purespring_cs", "password": "akkk2026"})
        cs_headers = {"Authorization": f"Bearer {cs_login.json()['access_token']}"}

        # 1. Pure crawler UAs do not write SCAN telemetry
        for ua in (
            "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
            "curl/8.4.0",
        ):
            bot_res = client.post(
                "/api/h5/events",
                json={"model_id": "ro600", "event_type": "SCAN"},
                headers={"User-Agent": ua, "X-AK-DID": "bot_fp"},
            )
            assert bot_res.status_code == 201
            assert bot_res.json()["ignored"] is True

        # 2. Same device_fp_hash scans 3 times -> scan_count=3, uv_scan_count=1; another device scans once -> scan_count=4, uv_scan_count=2
        for _ in range(3):
            assert (
                client.post(
                    "/api/h5/events",
                    json={"model_id": "ro600", "event_type": "SCAN"},
                    headers={"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)", "X-AK-DID": "fp_repeat_buyer"},
                ).status_code
                == 201
            )
        assert (
            client.post(
                "/api/h5/events",
                json={"model_id": "ro600", "event_type": "SCAN", "device_fp_hash": "fp_normal_buyer"},
            ).status_code
            == 201
        )
        assert (
            client.post(
                "/api/h5/events",
                json={"model_id": "ro600", "event_type": "INSTALL_DONE"},
            ).status_code
            == 201
        )
        assert (
            client.post(
                "/api/h5/events",
                json={"model_id": "ro600", "event_type": "FAULT_SOLVED", "fault_id": "__UNBOXING__"},
            ).status_code
            == 201
        )

        # 3. Same device submits 2 claims within 30 days -> dup_claim_count == 1; unique device -> 0
        img_bytes = _make_image_bytes("JPEG")
        up = client.post("/api/h5/upload", files={"file": ("d.jpg", img_bytes, "image/jpeg")}).json()
        claims_created = []
        for idx, (fp, part) in enumerate(
            [
                ("fp_repeat_buyer", "蓝色C型卡扣"),
                ("fp_repeat_buyer", "铜质三通进水球阀"),
                ("fp_normal_buyer", "蓝色C型卡扣"),
                ("fp_milestone_4", "蓝色C型卡扣"),
                ("fp_milestone_5", "蓝色C型卡扣"),
                ("fp_milestone_6", "蓝色C型卡扣"),
            ]
        ):
            r_clm = client.post(
                "/api/h5/claims",
                json={
                    "model_id": "ro600",
                    "part_name": part,
                    "fault_trace": "__UNBOXING__" if idx == 0 else "ro_fault_leak",
                    "photo_url": up["photo_url"],
                },
                headers={"X-AK-DID": fp, "X-Forwarded-For": f"198.51.100.{idx + 1}"},
            )
            assert r_clm.status_code == 201
            claims_created.append(r_clm.json())

        # Verify 5 claims to reach READY_FOR_RENEWAL milestone (5-10)
        for clm in claims_created[:5]:
            assert client.post(f"/api/merchant/claims/{clm['code']}/verify", headers=cs_headers).status_code == 200

        # Check dup_claim_count & search/pagination
        q_valve = client.get("/api/merchant/claims?q=三通&limit=10", headers=cs_headers).json()
        assert len(q_valve) == 1
        assert q_valve[0]["dup_claim_count"] == 1
        assert q_valve[0]["device_fp_hash"] == "fp_repeat_buyer"

        q_normal = client.get(f"/api/merchant/claims/lookup?code={claims_created[2]['code']}", headers=cs_headers).json()
        assert q_normal["dup_claim_count"] == 0

        page1 = client.get("/api/merchant/claims?limit=2&offset=0", headers=cs_headers).json()
        page2 = client.get("/api/merchant/claims?limit=2&offset=2", headers=cs_headers).json()
        assert len(page1) == 2 and len(page2) == 2
        assert {x["code"] for x in page1}.isdisjoint({x["code"] for x in page2})

        # Age 1 verified claim & 1 SCAN event beyond 7 days -> range=7d excludes them, range=all includes them
        async def _seed_old_rows():
            async with AsyncSessionLocal() as db:
                from sqlalchemy import update

                old_dt = datetime.now(timezone.utc) - timedelta(days=15)
                await db.execute(
                    update(ClaimTicket)
                    .where(ClaimTicket.code == claims_created[0]["code"])
                    .values(created_at=old_dt)
                )
                db.add(
                    TelemetryEvent(
                        merchant_id="merchant_purespring",
                        model_id="ro600",
                        event_type="SCAN",
                        device_fp_hash="fp_old_scan",
                        created_at=old_dt,
                    )
                )
                await db.commit()

        asyncio.run(_seed_old_rows())

        dash_all = client.get("/api/merchant/dashboard?range=all", headers=owner_headers).json()
        dash_7d = client.get("/api/merchant/dashboard?range=7d", headers=owner_headers).json()
        assert dash_all["scan_count"] == 5
        assert dash_all["uv_scan_count"] == 3
        assert dash_all["verified_claims_count"] == 5
        assert dash_all["pilot_milestone"]["status"] == "READY_FOR_RENEWAL"
        assert dash_all["funnel"]["scan_to_install_rate"] > 0

        assert dash_7d["scan_count"] == 4
        assert dash_7d["uv_scan_count"] == 2
        assert dash_7d["verified_claims_count"] == 4
        assert dash_7d["pilot_milestone"]["status"] == "COLLECTING"

        # top_faults includes model_id and maps __UNBOXING__ cleanly
        unboxing_fault = next(f for f in dash_all["top_faults"] if f["fault_id"] == "__UNBOXING__")
        assert unboxing_fault["model_id"] == "ro600"
        assert "开箱点检缺件" in unboxing_fault["label"]

        (UPLOAD_DIR / Path(up["photo_url"]).name).unlink(missing_ok=True)


def test_h5_step_inspect_quality_gate_vlm_guardrail_and_safe_fallback(monkeypatch):
    from app.services import ai_assist_svc

    with TestClient(app) as client:
        dark_up = client.post(
            "/api/h5/upload",
            files={"file": ("dark.jpg", _make_image_bytes("JPEG", variant="black"), "image/jpeg")},
        ).json()
        flat_up = client.post(
            "/api/h5/upload",
            files={"file": ("flat.jpg", _make_image_bytes("JPEG", variant="blank_flat"), "image/jpeg")},
        ).json()
        good_up = client.post(
            "/api/h5/upload",
            files={"file": ("good.jpg", _make_image_bytes("JPEG", variant="clear_hardware"), "image/jpeg")},
        ).json()

        # 1. Dark photo -> HTTP 200 UNCERTAIN + flash prompt
        r_dark = client.post(
            "/api/h5/step-inspect",
            json={"model_id": "ro600", "step_id": "ro_step_2", "photo_url": dark_up["photo_url"], "lang": "zh"},
            headers={"X-AK-DID": "ak_test_device_01", "X-Forwarded-For": "198.51.100.77"},
        )
        assert r_dark.status_code == 200
        d_dark = r_dark.json()
        assert d_dark["verdict"] == "UNCERTAIN"
        assert d_dark["quality_flag"] == "TOO_DARK"
        assert "闪光灯" in d_dark["reason"]

        # 2. Blurry flat photo -> HTTP 200 UNCERTAIN + TOO_BLURRY
        r_flat = client.post(
            "/api/h5/step-inspect",
            json={"model_id": "ro600", "step_id": "ro_step_2", "photo_url": flat_up["photo_url"], "lang": "zh"},
            headers={"X-Forwarded-For": "198.51.100.78"},
        )
        assert r_flat.status_code == 200
        assert r_flat.json()["verdict"] == "UNCERTAIN"
        assert r_flat.json()["quality_flag"] == "TOO_BLURRY"

        # 3. Clear photo without live API keys -> HTTP 200 MANUAL_EVIDENCE safe fallback
        r_manual = client.post(
            "/api/h5/step-inspect",
            json={"model_id": "ro600", "step_id": "ro_step_2", "photo_url": good_up["photo_url"], "lang": "zh"},
            headers={"X-Forwarded-For": "198.51.100.79"},
        )
        assert r_manual.status_code == 200
        d_manual = r_manual.json()
        assert d_manual["verdict"] == "MANUAL_EVIDENCE"
        assert d_manual["source"] == "manual_fallback"
        assert d_manual["difference_highlight"]
        assert d_manual["physical_verify_tip"]

        # 4. Guardrail: VLM returns PASS with confidence < 0.80 -> forced UNCERTAIN
        async def _mock_low_conf(*_args, **_kwargs):
            return {
                "verdict": "PASS",
                "confidence": 0.72,
                "key_part_visible": True,
                "reason": "看起来插上了",
                "matched_spare_sku": None,
            }

        monkeypatch.setattr(ai_assist_svc, "_call_live_step_inspect_vlm", _mock_low_conf)
        r_low = client.post(
            "/api/h5/step-inspect",
            json={"model_id": "ro600", "step_id": "ro_step_2", "photo_url": good_up["photo_url"], "lang": "zh"},
            headers={"X-Forwarded-For": "198.51.100.80"},
        )
        assert r_low.status_code == 200
        assert r_low.json()["verdict"] == "UNCERTAIN"
        assert r_low.json()["source"] == "live_vlm"

        # 5. Guardrail: VLM returns PASS with key_part_visible=False -> forced UNCERTAIN
        async def _mock_hidden_part(*_args, **_kwargs):
            return {
                "verdict": "PASS",
                "confidence": 0.96,
                "key_part_visible": False,
                "reason": "手挡住了接口",
                "matched_spare_sku": None,
            }

        monkeypatch.setattr(ai_assist_svc, "_call_live_step_inspect_vlm", _mock_hidden_part)
        r_hidden = client.post(
            "/api/h5/step-inspect",
            json={"model_id": "ro600", "step_id": "ro_step_2", "photo_url": good_up["photo_url"], "lang": "zh"},
            headers={"X-Forwarded-For": "198.51.100.81"},
        )
        assert r_hidden.status_code == 200
        assert r_hidden.json()["verdict"] == "UNCERTAIN"

        # 6. High-confidence visible PASS -> PASS
        async def _mock_pass(*_args, **_kwargs):
            return {
                "verdict": "PASS",
                "confidence": 0.92,
                "key_part_visible": True,
                "reason": "PE管已插到底且蓝色C型卡扣已卡紧。",
                "matched_spare_sku": None,
            }

        monkeypatch.setattr(ai_assist_svc, "_call_live_step_inspect_vlm", _mock_pass)
        r_pass = client.post(
            "/api/h5/step-inspect",
            json={"model_id": "ro600", "step_id": "ro_step_2", "photo_url": good_up["photo_url"], "lang": "zh"},
            headers={"X-Forwarded-For": "198.51.100.82"},
        )
        assert r_pass.status_code == 200
        assert r_pass.json()["verdict"] == "PASS"
        assert r_pass.json()["confidence"] == 0.92

        # 7. PART_DEFECT preserves valid matched_spare_sku
        async def _mock_defect(*_args, **_kwargs):
            return {
                "verdict": "PART_DEFECT",
                "confidence": 0.90,
                "key_part_visible": True,
                "reason": "蓝色防漏卡扣断裂缺失，需补寄。",
                "matched_spare_sku": "SP-CLIP-06",
            }

        monkeypatch.setattr(ai_assist_svc, "_call_live_step_inspect_vlm", _mock_defect)
        r_def = client.post(
            "/api/h5/step-inspect",
            json={"model_id": "ro600", "step_id": "ro_step_2", "photo_url": good_up["photo_url"], "lang": "zh"},
            headers={"X-Forwarded-For": "198.51.100.83"},
        )
        assert r_def.status_code == 200
        assert r_def.json()["verdict"] == "PART_DEFECT"
        assert r_def.json()["matched_spare_sku"] == "SP-CLIP-06"

        # 8. Soft-limit (>20/h/IP) degrades cleanly to HTTP 200 MANUAL_EVIDENCE
        for idx in range(21):
            r_lim = client.post(
                "/api/h5/step-inspect",
                json={"model_id": "ro600", "step_id": "ro_step_2", "photo_url": good_up["photo_url"], "lang": "zh"},
                headers={"X-Forwarded-For": "198.51.100.99"},
            )
            assert r_lim.status_code == 200
            if idx == 20:
                assert r_lim.json()["verdict"] == "MANUAL_EVIDENCE"
                assert r_lim.json()["source"] == "manual_fallback"

        for up in (dark_up, flat_up, good_up):
            (UPLOAD_DIR / Path(up["photo_url"]).name).unlink(missing_ok=True)


def test_merchant_video_upload_and_safe_delete_protection():
    uploaded_video_paths: list[Path] = []
    try:
        with TestClient(app) as client:
            owner_token = client.post(
                "/api/merchant/login",
                json={"username": "purespring_boss", "password": "akkk2026"},
            ).json()["access_token"]
            owner_headers = {"Authorization": f"Bearer {owner_token}"}

            cs_token = client.post(
                "/api/merchant/login",
                json={"username": "purespring_cs", "password": "akkk2026"},
            ).json()["access_token"]
            cs_headers = {"Authorization": f"Bearer {cs_token}"}

            # 1. CS role forbidden
            r_cs = client.post(
                "/api/v1/merchant/media/video",
                headers=cs_headers,
                files={"file": ("clip.mp4", b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00", "video/mp4")},
            )
            assert r_cs.status_code == 403

            # 2. Invalid extension -> 400
            r_ext = client.post(
                "/api/v1/merchant/media/video",
                headers=owner_headers,
                files={"file": ("bad.txt", b"hello world video", "text/plain")},
            )
            assert r_ext.status_code == 400

            # 3. Invalid MP4 container header -> 400
            r_bad_hdr = client.post(
                "/api/v1/merchant/media/video",
                headers=owner_headers,
                files={"file": ("fake.mp4", b"NOT_AN_MP4_CONTAINER_HEADER", "video/mp4")},
            )
            assert r_bad_hdr.status_code == 400

            # 4. Oversized > 15MB -> 400
            oversized = b"\x00\x00\x00\x18ftypisom" + (b"\x00" * (15 * 1024 * 1024 + 32))
            r_big = client.post(
                "/api/v1/merchant/media/video",
                headers=owner_headers,
                files={"file": ("huge.mp4", oversized, "video/mp4")},
            )
            assert r_big.status_code == 400

            # 5. Valid MP4 upload -> 200 & saved under /cdn/merchant/{merchant_id}/
            valid_mp4 = b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2mp41" + (b"\x00" * 128)
            r_ok = client.post(
                "/api/v1/merchant/media/video",
                headers=owner_headers,
                files={"file": ("step1.mp4", valid_mp4, "video/mp4")},
            )
            assert r_ok.status_code == 200
            vdata = r_ok.json()
            assert vdata["url"].startswith("/cdn/merchant/merchant_purespring/vid_")
            assert vdata["url"].endswith(".mp4")
            assert vdata["size_bytes"] > 0
            assert isinstance(vdata["transcoded"], bool)
            saved_path = GENERATED_CDN_DIR / vdata["url"].removeprefix("/cdn/")
            assert saved_path.exists()
            uploaded_video_paths.append(saved_path)

            # 6. Product with VERIFIED claim cannot be hard-deleted (409)
            claim_img = Image.new("RGB", (320, 240), (235, 240, 245))
            cdraw = ImageDraw.Draw(claim_img)
            cdraw.rectangle([40, 40, 280, 200], fill=(30, 80, 160), outline=(20, 20, 20), width=4)
            cdraw.line([40, 40, 280, 200], fill=(255, 255, 255), width=5)
            claim_buf = io.BytesIO()
            claim_img.save(claim_buf, format="JPEG", quality=92)
            up_claim = client.post(
                "/api/h5/upload",
                files={"file": ("claim.jpg", claim_buf.getvalue(), "image/jpeg")},
            ).json()
            c_post = client.post(
                "/api/h5/claims",
                json={"model_id": "ro600", "part_name": "蓝色防漏卡扣", "photo_url": up_claim["photo_url"]},
            )
            assert c_post.status_code in (200, 201), c_post.text
            claim_res = c_post.json()
            v_res = client.post(
                f"/api/merchant/claims/{claim_res['code']}/verify",
                headers=cs_headers,
                json={"remark": "SF-DEL-LOCK"},
            )
            assert v_res.status_code == 200
            r_del_locked = client.delete("/api/v1/merchant/products/ro600", headers=owner_headers)
            assert r_del_locked.status_code == 409
            (UPLOAD_DIR / Path(up_claim["photo_url"]).name).unlink(missing_ok=True)

            # 7. Temp product + multi-batch toggle & safe delete lifecycle
            r_create = client.post(
                "/api/v1/merchant/products",
                headers=owner_headers,
                json={
                    "model_code": "DEL-99",
                    "short_code": "del99",
                    "name_i18n": {"zh": "测试待删机型", "en": "Delete Test SKU"},
                    "brand_name_i18n": {"zh": "净泉", "en": "PureSpring"},
                    "template_type": "water_v1",
                    "currency": "CNY",
                    "unit_return_loss": 280,
                    "channel_compliance_profile": "STANDARD_DIRECT",
                },
            )
            assert r_create.status_code == 200
            batch1_id = r_create.json()["guide_id"]

            r_auth1 = client.post(
                f"/api/v1/merchant/guides/{batch1_id}/authorize",
                headers=owner_headers,
                json={"confirmed_by": "张总"},
            )
            assert r_auth1.status_code == 200

            r_batch2 = client.post(
                "/api/v1/merchant/guides",
                headers=owner_headers,
                json={
                    "product_id": "del99",
                    "batch_code": "DEL-V2",
                    "batch_label_i18n": {"zh": "第二批次", "en": "Batch 2"},
                    "content": {
                        "schema_version": "1.2",
                        "supported_langs": ["zh", "en"],
                        "spec_options": [],
                        "unboxing_items": [],
                        "steps": [
                            {
                                "step_id": "s1",
                                "scene": "unboxing_install",
                                "apply_specs": [],
                                "title": {"zh": "第一步", "en": "Step 1"},
                                "instruction": {"zh": "检查机身", "en": "Inspect unit"},
                                "poster_url": "/cdn/ro_s1_diagram.webp",
                                "hotspots": [],
                                "quick_faqs": [],
                            }
                        ],
                        "fault_cards": [],
                    },
                },
            )
            assert r_batch2.status_code == 200
            batch2_id = r_batch2.json()["guide_id"]

            # Deactivate batch 2 works; cannot deactivate last active batch 1
            assert (
                client.patch(
                    f"/api/v1/merchant/guides/{batch2_id}/status",
                    headers=owner_headers,
                    json={"is_active": False},
                ).status_code
                == 200
            )
            assert (
                client.patch(
                    f"/api/v1/merchant/guides/{batch1_id}/status",
                    headers=owner_headers,
                    json={"is_active": False},
                ).status_code
                == 400
            )

            # Delete batch 2 -> ok; deleting remaining batch 1 -> 400
            r_del_b2 = client.delete(f"/api/v1/merchant/guides/{batch2_id}", headers=owner_headers)
            assert r_del_b2.status_code == 200
            assert r_del_b2.json()["remaining_batches"] == 1
            assert client.delete(f"/api/v1/merchant/guides/{batch1_id}", headers=owner_headers).status_code == 400

            # Delete clean test product del99 -> 200 & 404 on lookup
            r_del_prod = client.delete("/api/v1/merchant/products/del99", headers=owner_headers)
            assert r_del_prod.status_code == 200
            assert r_del_prod.json()["deleted"] is True
            assert client.get("/api/h5/models/del99").status_code == 404
    finally:
        for p in uploaded_video_paths:
            p.unlink(missing_ok=True)


def test_team_management_password_and_weekly_report_idempotency(monkeypatch):
    from app.services import merchant_svc
    from app.services.maintenance_svc import run_scheduled_weekly_reports

    sent_webhooks: list[dict] = []

    async def _fake_send_markdown_webhook(url: str, *, platform: str, title: str, markdown_body: str, **kwargs):
        sent_webhooks.append(
            {
                "url": url,
                "platform": platform,
                "title": title,
                "markdown_body": markdown_body,
                **kwargs,
            }
        )
        return {
            "ok": True,
            "platform": platform,
            "http_status": 200,
            "provider_code": 0,
            "provider_message": "ok",
            "raw_response": '{"errcode":0}',
        }

    monkeypatch.setattr(merchant_svc, "send_markdown_webhook", _fake_send_markdown_webhook)

    with TestClient(app) as client:
        # 1. Owner logs in and manages CS team members
        r_owner_login = client.post(
            "/api/merchant/login",
            json={"username": "purespring_boss", "password": "akkk2026"},
        )
        assert r_owner_login.status_code == 200
        owner_token = r_owner_login.json()["access_token"]
        owner_headers = {"Authorization": f"Bearer {owner_token}"}

        r_users = client.get("/api/v1/merchant/users", headers=owner_headers)
        assert r_users.status_code == 200
        users_before = r_users.json()["items"]
        owner_row = next(u for u in users_before if u["username"] == "purespring_boss")
        assert owner_row["role"] == "owner"
        assert owner_row["is_active"] is True

        # Create CS user kf_auto_01
        r_create_cs = client.post(
            "/api/v1/merchant/users",
            headers=owner_headers,
            json={"username": "kf_auto_01", "password": "cs_pass_123"},
        )
        assert r_create_cs.status_code == 200
        cs_user = r_create_cs.json()
        assert cs_user["username"] == "kf_auto_01"
        assert cs_user["role"] == "cs"
        assert cs_user["is_active"] is True
        cs_user_id = cs_user["id"]

        # Duplicate username -> 409; short password -> 422
        assert (
            client.post(
                "/api/v1/merchant/users",
                headers=owner_headers,
                json={"username": "kf_auto_01", "password": "cs_pass_123"},
            ).status_code
            == 409
        )
        assert (
            client.post(
                "/api/v1/merchant/users",
                headers=owner_headers,
                json={"username": "kf_short", "password": "123"},
            ).status_code
            in (400, 422)
        )

        # CS user cannot call owner team endpoints
        r_cs_login = client.post(
            "/api/merchant/login",
            json={"username": "kf_auto_01", "password": "cs_pass_123"},
        )
        assert r_cs_login.status_code == 200
        cs_token = r_cs_login.json()["access_token"]
        cs_headers = {"Authorization": f"Bearer {cs_token}"}
        assert client.get("/api/v1/merchant/users", headers=cs_headers).status_code == 403

        # CS user changes own password (wrong old password -> 400; correct -> 200)
        assert (
            client.post(
                "/api/merchant/me/password",
                headers=cs_headers,
                json={"old_password": "wrong_old", "new_password": "cs_new_456"},
            ).status_code
            == 400
        )
        r_chg_pw = client.post(
            "/api/merchant/me/password",
            headers=cs_headers,
            json={"old_password": "cs_pass_123", "new_password": "cs_new_456"},
        )
        assert r_chg_pw.status_code == 200
        assert (
            client.post(
                "/api/merchant/login",
                json={"username": "kf_auto_01", "password": "cs_new_456"},
            ).status_code
            == 200
        )

        # Owner cannot disable self (400), can reset CS password & disable CS
        assert (
            client.patch(
                f"/api/v1/merchant/users/{owner_row['id']}",
                headers=owner_headers,
                json={"is_active": False},
            ).status_code
            == 400
        )
        r_disable_cs = client.patch(
            f"/api/v1/merchant/users/{cs_user_id}",
            headers=owner_headers,
            json={"is_active": False, "new_password": "cs_reset_789"},
        )
        assert r_disable_cs.status_code == 200
        assert r_disable_cs.json()["is_active"] is False

        # Disabled CS gets 401 on existing JWT and 403 on login
        assert client.get("/api/merchant/claims", headers=cs_headers).status_code == 401
        assert (
            client.post(
                "/api/merchant/me/password",
                headers=cs_headers,
                json={"old_password": "cs_new_456", "new_password": "cs_new_999"},
            ).status_code
            == 401
        )
        assert (
            client.post(
                "/api/merchant/login",
                json={"username": "kf_auto_01", "password": "cs_reset_789"},
            ).status_code
            == 403
        )

        # Re-enable restores login with reset password
        r_enable_cs = client.patch(
            f"/api/v1/merchant/users/{cs_user_id}",
            headers=owner_headers,
            json={"is_active": True},
        )
        assert r_enable_cs.status_code == 200
        assert r_enable_cs.json()["is_active"] is True
        r_cs_relogin = client.post(
            "/api/merchant/login",
            json={"username": "kf_auto_01", "password": "cs_reset_789"},
        )
        assert r_cs_relogin.status_code == 200
        cs_headers_new = {"Authorization": f"Bearer {r_cs_relogin.json()['access_token']}"}

        # 2. Configure webhook, verify 5 effective claims, push weekly report & check 3,000-sticker milestone
        r_set_wh = client.put(
            "/api/v1/merchant/settings",
            headers=owner_headers,
            json={
                "notify_webhook_url": "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=akkk_weekly_test",
                "webhook_platform": "wecom",
            },
        )
        assert r_set_wh.status_code == 200

        r_push1 = client.post("/api/v1/merchant/report/push-weekly", headers=owner_headers)
        assert r_push1.status_code == 200
        assert r_push1.json()["delivered"] is True
        assert len(sent_webhooks) == 1

        # Create & verify 5 effective claims via kf_auto_01
        img_bytes = _make_image_bytes(width=320, height=240, variant="clear_hardware")
        uploaded_claim_paths: list[Path] = []
        try:
            for idx in range(5):
                r_up = client.post(
                    "/api/h5/upload",
                    files={"file": (f"claim_{idx}.jpg", img_bytes, "image/jpeg")},
                )
                assert r_up.status_code == 200
                photo_url = r_up.json()["photo_url"]
                uploaded_claim_paths.append(UPLOAD_DIR / Path(photo_url).name)
                r_claim = client.post(
                    "/api/h5/claims",
                    headers={"X-AK-DID": f"did-weekly-smoke-{idx}"},
                    json={
                        "model_id": "ro600",
                        "part_name": "3分蓝色C型卡扣",
                        "photo_url": photo_url,
                    },
                )
                assert r_claim.status_code in (200, 201), r_claim.text
                code = r_claim.json()["code"]
                r_ver = client.post(
                    f"/api/merchant/claims/{code}/verify",
                    headers=cs_headers_new,
                    json={"remark": f"SF99{idx}"},
                )
                assert r_ver.status_code == 200
        finally:
            for p in uploaded_claim_paths:
                p.unlink(missing_ok=True)

        r_push2 = client.post("/api/v1/merchant/report/push-weekly", headers=owner_headers)
        assert r_push2.status_code == 200
        push2_data = r_push2.json()
        assert push2_data["delivered"] is True
        report2 = push2_data["report"]
        assert report2["total_effective_interceptions"] >= 5
        assert report2["milestone_level"] >= 5
        assert report2["renewal_notice_included"] is True
        assert "3,000 张" in report2["markdown_body"]
        assert "kf_auto_01" in report2["markdown_body"]

        # 3. Monday 09:00 Beijing scheduled push + weekly idempotency
        bj_tz = timezone(timedelta(hours=8))
        now_bj = datetime.now(bj_tz)
        days_until_next_monday = (7 - now_bj.weekday()) % 7 or 7
        next_monday = (now_bj + timedelta(days=days_until_next_monday)).date()

        sunday_utc = datetime(next_monday.year, next_monday.month, next_monday.day, 2, 0, tzinfo=bj_tz) - timedelta(days=1)
        monday_early_utc = datetime(next_monday.year, next_monday.month, next_monday.day, 8, 50, tzinfo=bj_tz).astimezone(timezone.utc)
        monday_0930_utc = datetime(next_monday.year, next_monday.month, next_monday.day, 9, 30, tzinfo=bj_tz).astimezone(timezone.utc)
        monday_1000_utc = datetime(next_monday.year, next_monday.month, next_monday.day, 10, 0, tzinfo=bj_tz).astimezone(timezone.utc)

        async def _check_scheduler():
            async with AsyncSessionLocal() as db:
                res_sun = await run_scheduled_weekly_reports(db, now=sunday_utc.astimezone(timezone.utc))
                assert res_sun["ran"] is False
                res_early = await run_scheduled_weekly_reports(db, now=monday_early_utc)
                assert res_early["ran"] is False
                res_mon1 = await run_scheduled_weekly_reports(db, now=monday_0930_utc)
                assert res_mon1 == {"ran": True, "sent": 1, "skipped": 0, "errors": 0}
                res_mon2 = await run_scheduled_weekly_reports(db, now=monday_1000_utc)
                assert res_mon2 == {"ran": True, "sent": 0, "skipped": 1, "errors": 0}

        asyncio.run(_check_scheduler())
        assert len(sent_webhooks) == 3


def test_security_accounting_and_audit_regressions(tmp_path: Path, monkeypatch):
    """Verify security boundaries, CSV/SVG escaping, JWT invalidation, SoftLimiter isolation, and accounting invariants."""
    import asyncio
    import copy
    import io
    import zipfile
    from urllib.parse import quote

    from PIL import Image, ImageDraw
    from sqlalchemy import select
    from starlette.requests import Request

    from app.core.config import GENERATED_CDN_DIR, settings
    from app.core.database import AsyncSessionLocal
    from app.core.soft_limiter import get_client_ip, soft_limiter
    from app.models.db_models import Merchant
    from app.services.merchant_svc import _norm_part_text, is_bot_user_agent

    # 1. Pure unit checks: get_client_ip, _norm_part_text, is_bot_user_agent
    req_real = Request(
        {
            "type": "http",
            "headers": [
                (b"x-real-ip", b"9.9.9.9"),
                (b"x-forwarded-for", b"1.2.3.4, 5.6.7.8"),
            ],
            "client": ("127.0.0.1", 12345),
        }
    )
    assert get_client_ip(req_real) == "9.9.9.9"
    req_xff = Request(
        {
            "type": "http",
            "headers": [(b"x-forwarded-for", b"1.2.3.4, 5.6.7.8")],
            "client": ("127.0.0.1", 12345),
        }
    )
    assert get_client_ip(req_xff) == "5.6.7.8"

    assert _norm_part_text("") == ""
    assert _norm_part_text("蓝色卡扣 x2") == "蓝色卡扣"
    assert is_bot_user_agent("Mozilla/5.0 (Linux; Android 10) Sogou Mobile Browser") is False
    assert is_bot_user_agent("Sogou web spider/4.0") is True

    with TestClient(app) as client:
        ps_login = client.post("/api/v1/merchant/login", json={"username": "purespring_boss", "password": "akkk2026"})
        assert ps_login.status_code == 200
        ps_token = ps_login.json()["access_token"]
        ps_headers = {"Authorization": f"Bearer {ps_token}"}

        nh_login = client.post("/api/v1/merchant/login", json={"username": "nordheat_boss", "password": "akkk2026"})
        assert nh_login.status_code == 200
        nh_headers = {"Authorization": f"Bearer {nh_login.json()['access_token']}"}

        ps_ws = client.get("/api/v1/merchant/workspace", headers=ps_headers).json()
        nh_ws = client.get("/api/v1/merchant/workspace", headers=nh_headers).json()
        ps_merchant_id = ps_ws["tenant"]["id"]
        nh_prod = nh_ws["products"][0]
        nh_guide = nh_prod["guides"][0]
        orig_nh_content = copy.deepcopy(nh_guide["content"])

        # 2. Offline backup ZIP blocks cross-tenant /cdn/merchant/{other}/... & /uploads/../ traversal
        cross_dir = GENERATED_CDN_DIR / "merchant" / ps_merchant_id
        cross_dir.mkdir(parents=True, exist_ok=True)
        secret_file = cross_dir / "cross_tenant_secret.txt"
        secret_file.write_text("TOP_SECRET_OTHER_TENANT", encoding="utf-8")
        try:
            poisoned = copy.deepcopy(orig_nh_content)
            poisoned["steps"][0]["poster_url"] = f"/cdn/merchant/{ps_merchant_id}/cross_tenant_secret.txt"
            if len(poisoned["steps"]) > 1:
                poisoned["steps"][1]["poster_url"] = "/uploads/../../etc/passwd"
            put_res = client.put(
                f"/api/v1/merchant/guides/{nh_guide['id']}",
                headers=nh_headers,
                json={
                    "product_id": nh_prod["id"],
                    "batch_code": nh_guide["batch_code"],
                    "batch_label_i18n": nh_guide["batch_label_i18n"],
                    "batch_thumb_url": nh_guide.get("batch_thumb_url") or "",
                    "content": poisoned,
                },
            )
            assert put_res.status_code == 200
            zip_resp = client.get("/api/v1/merchant/backup/offline.zip", headers=nh_headers)
            assert zip_resp.status_code == 200
            with zipfile.ZipFile(io.BytesIO(zip_resp.content)) as zf:
                names = zf.namelist()
                assert not any("cross_tenant_secret" in name for name in names)
                assert not any("passwd" in name for name in names)
        finally:
            secret_file.unlink(missing_ok=True)
            client.put(
                f"/api/v1/merchant/guides/{nh_guide['id']}",
                headers=nh_headers,
                json={
                    "product_id": nh_prod["id"],
                    "batch_code": nh_guide["batch_code"],
                    "batch_label_i18n": nh_guide["batch_label_i18n"],
                    "batch_thumb_url": nh_guide.get("batch_thumb_url") or "",
                    "content": orig_nh_content,
                },
            )

        # 3. Sticker SVG XSS escaping, URL encoding, CSP sandbox, and /g/ validation
        evil_batch = 'A" onload="alert(1)'
        svg_resp = client.get(
            "/api/v1/sticker/ro600.svg",
            params={"batch": evil_batch, "tagline": "<script>alert(1)</script>"},
        )
        assert svg_resp.status_code == 200
        assert svg_resp.headers.get("content-security-policy") == "default-src 'none'; sandbox"
        assert svg_resp.headers.get("x-content-type-options") == "nosniff"
        assert '" onload="' not in svg_resp.text
        assert "<script" not in svg_resp.text
        assert "&lt;script&gt;" in svg_resp.text
        assert quote(evil_batch, safe="") in svg_resp.text

        bad_redir = client.get("/g/..%2Fdemo", follow_redirects=False)
        assert bad_redir.status_code == 404
        ok_redir = client.get("/g/ro600?batch=B2026&lang=en", follow_redirects=False)
        assert ok_redir.status_code == 302
        assert "batch=B2026" in ok_redir.headers["location"]
        assert "lang=en" in ok_redir.headers["location"]

        # 4. External or missing photo_url rejected with 400 on /claims & /step-inspect
        ro_prod = next(
            p
            for p in ps_ws["products"]
            if any(c.get("short_code") == "ro600" for c in p.get("channels", []))
        )
        ro_step_id = ro_prod["guides"][0]["content"]["steps"][0]["step_id"]
        for bad_url in ("https://evil.example/x.jpg", "/uploads/nonexistent_file_999.jpg"):
            c_bad = client.post(
                "/api/h5/claims",
                json={"model_id": "ro600", "part_name": "蓝色卡扣", "photo_url": bad_url},
            )
            assert c_bad.status_code == 400
            s_bad = client.post(
                "/api/h5/step-inspect",
                json={"model_id": "ro600", "step_id": ro_step_id, "photo_url": bad_url, "lang": "zh"},
            )
            assert s_bad.status_code == 400

        # 5. 0ms hazard gate does NOT consume SoftLimiter live quota
        soft_limiter.reset()
        monkeypatch.setattr(settings, "dashscope_api_key", "test-fake-key")
        haz = client.post(
            "/api/h5/ai-assist",
            json={"model_id": "ro600", "question": "能不能自己拆电池或短接220V电源线？", "lang": "zh"},
        )
        assert haz.status_code == 200
        assert haz.json()["status"] == "HAZARD_ABORT"
        assert sum(len(q) for q in soft_limiter._ai_hits.values()) == 0
        soft_limiter.reset()

        # 6. CSV export formula neutralization, q filter, & SELF_FIXED_NO_PART zero spare cost
        img = Image.new("RGB", (360, 360), (245, 245, 245))
        draw = ImageDraw.Draw(img)
        for y in range(20, 340, 24):
            draw.rectangle([20, y, 340, y + 10], fill=(35, 35, 35))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        up_resp = client.post(
            "/api/h5/upload",
            files={"file": ("sharp_part.png", buf.getvalue(), "image/png")},
        )
        assert up_resp.status_code == 200
        uploaded_photo = up_resp.json()["url"]

        formula_claim = client.post(
            "/api/h5/claims",
            json={"model_id": "ro600", "part_name": "=CMD|test", "photo_url": uploaded_photo},
        )
        assert formula_claim.status_code == 201
        formula_code = formula_claim.json()["code"]

        ver_res = client.post(
            f"/api/merchant/claims/{formula_code}/verify",
            headers=ps_headers,
            json={"remark": "=1+1"},
        )
        assert ver_res.status_code == 200

        csv_resp = client.get("/api/merchant/claims/export?q==CMD", headers=ps_headers)
        assert csv_resp.status_code == 200
        csv_text = csv_resp.content.decode("utf-8-sig")
        assert "'=CMD|test" in csv_text
        assert "'=1+1" in csv_text

        self_fixed = client.patch(
            f"/api/merchant/claims/{formula_code}/outcome",
            headers=ps_headers,
            json={"outcome": "SELF_FIXED_NO_PART"},
        )
        assert self_fixed.status_code == 200
        dash_after = client.get("/api/merchant/dashboard?range=all", headers=ps_headers).json()
        assert dash_after["verified_claims_saved"] >= dash_after["hard_net_saved"]

        # Reset formula claim to STILL_RETURNED so it doesn't skew subsequent tests/runs
        client.patch(
            f"/api/merchant/claims/{formula_code}/outcome",
            headers=ps_headers,
            json={"outcome": "STILL_RETURNED"},
        )

        # 7. Password change invalidates old JWT (401), returns fresh token, case-insensitive username login
        create_u = client.post(
            "/api/v1/merchant/users",
            headers=ps_headers,
            json={"username": "CaseMixUser", "password": "initpass123"},
        )
        assert create_u.status_code == 200
        created_uid = create_u.json()["id"]
        try:
            ci_login = client.post(
                "/api/merchant/login",
                json={"username": "casemixuser", "password": "initpass123"},
            )
            assert ci_login.status_code == 200
            old_tok = ci_login.json()["access_token"]

            pw_change = client.post(
                "/api/merchant/me/password",
                headers={"Authorization": f"Bearer {old_tok}"},
                json={"old_password": "initpass123", "new_password": "newpass456"},
            )
            assert pw_change.status_code == 200
            fresh_tok = pw_change.json().get("access_token")
            assert fresh_tok

            old_check = client.get("/api/merchant/claims/summary", headers={"Authorization": f"Bearer {old_tok}"})
            assert old_check.status_code == 401
            new_check = client.get("/api/merchant/claims/summary", headers={"Authorization": f"Bearer {fresh_tok}"})
            assert new_check.status_code == 200
        finally:
            client.patch(
                f"/api/v1/merchant/users/{created_uid}",
                headers=ps_headers,
                json={"is_active": False},
            )

        # 8. Manual weekly push (force=True) does NOT overwrite last_weekly_report_week; last active batch & pending-claim delete guards
        async def _fake_webhook_send(*args, **kwargs):
            return {
                "ok": True,
                "platform": "wecom",
                "http_status": 200,
                "provider_code": "0",
                "provider_message": "mocked",
                "raw_response": {"errcode": 0, "errmsg": "ok"},
            }

        import app.services.merchant_svc as m_svc

        monkeypatch.setattr(m_svc, "send_markdown_webhook", _fake_webhook_send)

        async def _reset_week_marker(restore: bool = False) -> None:
            async with AsyncSessionLocal() as db:
                res = await db.execute(select(Merchant).where(Merchant.id == ps_merchant_id))
                m = res.scalar_one()
                cfg = dict(m.deploy_config_json or {})
                cfg.pop("last_weekly_report_week", None)
                m.deploy_config_json = cfg
                m.notify_webhook_url = None if restore else "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=test-mock"
                await db.commit()

        async def _read_week_marker() -> tuple[str | None, str | None]:
            async with AsyncSessionLocal() as db:
                res = await db.execute(select(Merchant).where(Merchant.id == ps_merchant_id))
                m = res.scalar_one()
                cfg = dict(m.deploy_config_json or {})
                return cfg.get("last_weekly_report_week"), cfg.get("last_manual_weekly_report_at")

        asyncio.run(_reset_week_marker(restore=False))
        try:
            push_res = client.post("/api/v1/merchant/report/push-weekly", headers=ps_headers)
            assert push_res.status_code == 200
            assert push_res.json().get("delivered") is True
            auto_week, manual_at = asyncio.run(_read_week_marker())
            assert auto_week is None
            assert manual_at is not None
        finally:
            asyncio.run(_reset_week_marker(restore=True))

        # Create temporary product -> verify last-active-batch & pending-claim delete protections
        temp_prod = client.post(
            "/api/v1/merchant/products",
            headers=ps_headers,
            json={
                "model_code": "GUARD-99",
                "short_code": "guard99",
                "name_i18n": {"zh": "守卫测试机型", "en": "Guard Test Unit"},
                "brand_name_i18n": {"zh": "净泉", "en": "PureSpring"},
                "template_type": "water_v1",
                "currency": "CNY",
                "unit_return_loss": 200,
                "channel_compliance_profile": "STANDARD_DIRECT",
            },
        )
        assert temp_prod.status_code == 200
        t_pid = temp_prod.json()["product_id"]
        t_ws = client.get("/api/v1/merchant/workspace", headers=ps_headers).json()
        t_obj = next(p for p in t_ws["products"] if p["id"] == t_pid)
        t_gid = t_obj["guides"][0]["id"]
        # Authorize single batch first, then confirm disabling or deleting last active authorized batch is blocked
        assert (
            client.post(
                f"/api/v1/merchant/guides/{t_gid}/authorize",
                headers=ps_headers,
                json={"confirmed_by": "测试审核"},
            ).status_code
            == 200
        )
        assert (
            client.patch(
                f"/api/v1/merchant/guides/{t_gid}/status",
                headers=ps_headers,
                json={"is_active": False},
            ).status_code
            == 400
        )
        assert client.delete(f"/api/v1/merchant/guides/{t_gid}", headers=ps_headers).status_code == 400

        # Submit a PENDING claim on guard99 -> product deletion must be blocked (409)
        pend_claim = client.post(
            "/api/h5/claims",
            json={"model_id": "guard99", "part_name": "密封圈", "photo_url": uploaded_photo},
        )
        assert pend_claim.status_code == 201
        del_blocked = client.delete(f"/api/v1/merchant/products/{t_pid}", headers=ps_headers)
        assert del_blocked.status_code in (400, 409)
