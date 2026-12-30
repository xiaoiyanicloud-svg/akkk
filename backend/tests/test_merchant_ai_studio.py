from __future__ import annotations

import asyncio
import base64
import io

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
import pytest
from sqlalchemy import delete

from app.core.config import settings
from app.core.database import AsyncSessionLocal, init_db_tables
from app.core.soft_limiter import soft_limiter
from app.main import app
from app.models.db_models import (
    ClaimTicket,
    EvidenceLink,
    ExtractionChunk,
    ItemRevision,
    Merchant,
    MerchantUser,
    ProductEntry,
    ProductModel,
    ProfileItem,
    Publication,
    ReleaseCheck,
    ReleaseMember,
    ReleaseSnapshot,
    ReviewDecision,
    RevisionRef,
    SourceBinding,
    SourceVersion,
    TelemetryEvent,
)
from app.schemas.guide import GuideContentSchema, SparePartItem
from app.services import ai_assist_svc, source_inbox_svc
from app.services.seed_svc import seed_default_merchants_if_empty

FORBIDDEN_PLACEHOLDERS = ("示例步骤", "TODO", "请手动填写")


async def _reset_db() -> None:
    await init_db_tables()
    async with AsyncSessionLocal() as db:
        await db.execute(delete(Publication))
        await db.execute(delete(ReleaseCheck))
        await db.execute(delete(ReleaseMember))
        await db.execute(delete(ReleaseSnapshot))
        await db.execute(delete(ReviewDecision))
        await db.execute(delete(EvidenceLink))
        await db.execute(delete(ExtractionChunk))
        await db.execute(delete(RevisionRef))
        await db.execute(delete(ItemRevision))
        await db.execute(delete(ProfileItem))
        await db.execute(delete(SourceBinding))
        await db.execute(delete(SourceVersion))
        await db.execute(delete(ProductEntry))
        await db.execute(delete(ClaimTicket))
        await db.execute(delete(TelemetryEvent))
        await db.execute(delete(ProductModel))
        await db.execute(delete(MerchantUser))
        await db.execute(delete(Merchant))
        await db.commit()
        await seed_default_merchants_if_empty(db)
        await source_inbox_svc.sync_all_legacy_product_entries(db)


@pytest.fixture(autouse=True)
def clean_db_per_test():
    soft_limiter.reset()
    asyncio.run(_reset_db())
    yield
    soft_limiter.reset()


def _make_b64_manual_image() -> str:
    img = Image.new("RGB", (320, 220), "#f8fafc")
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, 300, 200], outline="#111827", width=3)
    draw.text((36, 40), "RO-800G INSTALL MANUAL", fill="#111827")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _login_headers(client: TestClient, username: str) -> dict[str, str]:
    res = client.post("/api/v1/merchant/login", json={"username": username, "password": "akkk2026"})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _assert_no_placeholders(obj: object) -> None:
    text = str(obj)
    for bad in FORBIDDEN_PLACEHOLDERS:
        assert bad not in text, f"Unexpected placeholder {bad!r} in response: {text[:240]}"


def test_ai_studio_parse_manual_multimodal_and_full_config_alignment():
    with TestClient(app) as client:
        owner_headers = _login_headers(client, "purespring_boss")
        img_data_url = _make_b64_manual_image()

        # 1. Text + reviews + base64 images
        res = client.post(
            "/api/v1/merchant/ai/parse-manual",
            headers=owner_headers,
            json={
                "product_id": "ro600",
                "model_code": "RO-600G",
                "product_name": "RO-600G 厨下无桶净水器",
                "template_type": "water_v1",
                "region_profile": "cn",
                "manual_text": (
                    "1. 关闭冷水角阀，三通球阀缠12圈生料带顺时针拧紧。\n"
                    "2. 白色PE水管垂直插到底18mm并卡入蓝色防漏卡扣。\n"
                    "3. 通水冲洗3分钟排尽空气。\n"
                    "4. 半年更换PPC复合滤芯后通电长按复位键3秒清零红灯。\n"
                    "售后热线：400-800-8899，跨境邮箱：care@ro800.example.com"
                ),
                "reviews": [
                    "通水后机器嗡嗡响不出水报错 AIR-01",
                    "接口漏水，原来没插到底也没卡蓝色卡扣",
                ],
                "images": [img_data_url],
            },
        )
        assert res.status_code == 200
        data = res.json()
        _assert_no_placeholders(data)

        # Validate exact config_json compatibility
        GuideContentSchema.model_validate(data["content"])
        for sp in data["spares"]:
            SparePartItem.model_validate(sp)

        steps = data["content"]["steps"]
        install_steps = [s for s in steps if s["scene"] == "unboxing_install"]
        ops_steps = [s for s in steps if s["scene"] == "daily_operation"]
        assert len(install_steps) == 3 and len(ops_steps) == 1
        # 没有依据的示例图、耗时、评价推断的诊断和模板配件只能在演示工具里生成。
        assert all(not s["poster_url"] and not s.get("photo_check") and not s.get("estimated_mins") for s in steps)
        assert [s["instruction"]["zh"] for s in steps] == [
            "关闭冷水角阀，三通球阀缠12圈生料带顺时针拧紧。",
            "白色PE水管垂直插到底18mm并卡入蓝色防漏卡扣。",
            "通水冲洗3分钟排尽空气。",
            "半年更换PPC复合滤芯后通电长按复位键3秒清零红灯。",
        ]
        faults = data["content"]["fault_cards"]
        assert not faults and not data["spares"] and not data["content"]["unboxing_items"]
        assert "AIR-01" not in str(data["content"])
        assert data["emergency_contact"]["phone"] == "400-800-8899"
        assert data["emergency_contact"]["email"] == "care@ro800.example.com"
        assert data["safety_notice_preset"] == "general"
        # E0 honesty: AI must NOT fabricate service/free-claim commitments absent from manual text
        assert data["service_commitments"] == []
        assert all(sp["allow_free_claim"] is False for sp in data["spares"])
        assert data["stats"]["install_steps"] == len(install_steps)
        assert data["stats"]["daily_operation_steps"] == len(ops_steps)
        assert data["stats"]["fault_cards"] == len(faults)
        assert data["stats"]["spares"] == len(data["spares"])
        assert data["stats"]["images_processed"] == 0 and data["coverage"]["images_received"] == 1
        assert "1 张" in data["summary"]

        # 2. Image-only request in offline mode must NOT fabricate steps or spares (B02)
        res_img_only = client.post(
            "/api/v1/merchant/ai/parse-manual",
            headers=owner_headers,
            json={
                "model_code": "H2-HEAT",
                "product_name": "北境智能驻车柴暖",
                "template_type": "mech_v1",
                "region_profile": "global",
                "images": [img_data_url],
            },
        )
        assert res_img_only.status_code == 200
        d_img = res_img_only.json()
        _assert_no_placeholders(d_img)
        assert d_img["safety_notice_preset"] == "general"
        assert d_img["stats"]["images_processed"] == 0 and d_img["coverage"]["images_received"] == 1
        assert d_img["content"]["steps"] == []
        assert d_img["spares"] == []
        assert d_img["warnings"]


def test_ai_studio_polish_content_simplify_and_translate_en():
    with TestClient(app) as client:
        owner_headers = _login_headers(client, "purespring_boss")

        # 1. Simplify verbose engineering step
        r_simp = client.post(
            "/api/v1/merchant/ai/polish-content",
            headers=owner_headers,
            json={
                "product_id": "ro600",
                "mode": "simplify",
                "target_type": "step",
                "template_type": "water_v1",
                "payload": {
                    "title": "第2步：在进行进水管路对接操作之前请务必确保三通球阀已经顺时针拧紧",
                    "instruction": "用户应当首先关闭冷水总角阀，然后顺时针缠绕12圈生料带拧紧三通球阀，随后将白色PE管垂直用力插到底18mm并卡入蓝色防漏卡扣。",
                    "pitfall_tip": "⚠️ 注意事项：请务必注意如果未卡入蓝色卡扣将会导致通水漏水风险。",
                },
            },
        )
        assert r_simp.status_code == 200
        d_simp = r_simp.json()
        assert set(d_simp["result"].keys()) == {"title", "instruction", "pitfall_tip"}
        assert len(d_simp["result"]["title"]) <= 15
        assert "好的" not in d_simp["result"]["title"]
        assert "1." in d_simp["result"]["instruction"]
        assert not d_simp["result"]["pitfall_tip"].startswith("⚠️")
        _assert_no_placeholders(d_simp)

        # 2. Translate nested i18n fault card to English
        r_en_fault = client.post(
            "/api/v1/merchant/ai/polish-content",
            headers=owner_headers,
            json={
                "mode": "translate_en",
                "target_type": "fault",
                "template_type": "water_v1",
                "payload": {
                    "symptom_title": {"zh": "通水后嗡嗡响不出水", "en": ""},
                    "symptom_desc": {"zh": "排尽空气后冲洗3分钟即可恢复", "en": ""},
                    "prechecks": [
                        {"q": {"zh": "关闭冷水角阀", "en": ""}, "expected_answer": "yes"},
                    ],
                },
            },
        )
        assert r_en_fault.status_code == 200
        d_en = r_en_fault.json()["result"]
        assert d_en["symptom_title"]["zh"] == "通水后嗡嗡响不出水"
        assert d_en["symptom_title"]["en"]
        assert not any("\u4e00" <= ch <= "\u9fff" for ch in d_en["symptom_title"]["en"])
        assert d_en["prechecks"][0]["q"]["en"]
        _assert_no_placeholders(d_en)

        # 3. Translate service guarantees list
        r_en_srv = client.post(
            "/api/v1/merchant/ai/polish-content",
            headers=owner_headers,
            json={
                "mode": "translate_en",
                "target_type": "service_guarantees",
                "template_type": "water_v1",
                "payload": {
                    "service_commitments": [
                        {
                            "title": {"zh": "小件损坏免费直补", "en": ""},
                            "desc": {"zh": "开箱少件或运输小件破损，拍照生成口令即可免费补寄，免寄整机", "en": ""},
                        }
                    ]
                },
            },
        )
        assert r_en_srv.status_code == 200
        commit = r_en_srv.json()["result"]["service_commitments"][0]
        assert "Free Small-Part Replacement" in commit["title"]["en"]
        assert not any("\u4e00" <= ch <= "\u9fff" for ch in commit["desc"]["en"])


def test_ai_studio_generate_fault_grounding_and_zero_hallucination(monkeypatch: pytest.MonkeyPatch):
    existing_steps = [
        {"step_id": "ro_step_1", "title": {"zh": "关闭冷水角阀并安装三通球阀"}},
        {"step_id": "ro_step_2", "title": {"zh": "白色PE进水管插到底并卡入蓝色卡扣"}},
        {"step_id": "ro_ops_1", "title": {"zh": "换完滤芯后长按复位键3秒消红灯"}},
    ]
    existing_parts = [
        {"sku": "SP-CLIP-06", "name_i18n": {"zh": "3分蓝色C型防漏卡扣"}},
        {"sku": "SP-RO-FILTER1", "name_i18n": {"zh": "原装PPC复合滤芯"}},
    ]

    with TestClient(app) as client:
        owner_headers = _login_headers(client, "purespring_boss")

        # 1. Grounded fault matching existing step & part
        r1 = client.post(
            "/api/v1/merchant/ai/generate-fault",
            headers=owner_headers,
            json={
                "product_id": "ro600",
                "symptom": "故障码 LEAK-01，白色PE进水管卡扣标识，红灯快闪3下",
                "template_type": "water_v1",
                "existing_steps": existing_steps,
                "existing_parts": existing_parts,
            },
        )
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["error_code"] == "LEAK-01"
        assert d1["led_anim_type"] == "red_fast_blink_3"
        assert d1["matched_step_id"] == "ro_step_2"
        assert d1["matched_part_sku"] == "SP-CLIP-06"
        assert d1["fix_steps_ref"] == ["ro_step_2"]
        assert d1["fallback_spare_sku"] == "SP-CLIP-06"
        assert len(d1["prechecks"]) >= 2
        _assert_no_placeholders(d1)

        # 此前输入漏水就猜出 LEAK-01 和重插操作。风险反馈必须返回停手指引。
        def suggest(symptom, **extra):
            res = client.post("/api/v1/merchant/ai/generate-fault", headers=owner_headers,
                              json={"symptom": symptom, **extra})
            assert res.status_code == 200
            return res.json()

        stop = suggest("白色PE进水管接口漏水，红灯快闪3下", existing_steps=existing_steps, existing_parts=existing_parts)
        assert "停止操作" in stop["notice"]
        assert not any(stop[x] for x in ("error_code", "led_anim_type", "prechecks", "fix_steps_ref", "fallback_spare_sku"))
        for symptom in ("底座标识偏左", "面板闪烁", "型号 AU-7", "不是红灯常亮", "没有红灯快闪三下",
                        "故障码 E03 或故障码 F14", "红灯常亮还是红绿交替", "灯色未知"):
            unknown = suggest(symptom)
            assert unknown["notice"]
            assert not any(unknown[x] for x in ("error_code", "led_anim_type", "symptom_desc", "prechecks"))
        assert suggest("故障码：E08")["error_code"] == "E08"
        assert suggest("红灯常亮")["led_anim_type"] == "red_solid"
        assert suggest("红绿灯交替")["led_anim_type"] == "red_green_alt"

        # 2. Empty existing_steps / existing_parts -> strictly returns null (no invented IDs)
        r2 = client.post(
            "/api/v1/merchant/ai/generate-fault",
            headers=owner_headers,
            json={
                "symptom": "通水后红灯常亮不出水",
                "template_type": "water_v1",
                "existing_steps": [],
                "existing_parts": [],
            },
        )
        assert r2.status_code == 200
        d2 = r2.json()
        assert d2["matched_step_id"] is None
        assert d2["matched_part_sku"] is None
        assert d2["fix_steps_ref"] == []
        assert d2["fallback_spare_sku"] is None

        # 3. Simulated hallucinating Live LLM returning non-existent step_id & SKU -> strictly stripped to None
        async def _fake_hallucinating_llm(**_kwargs):
            return {
                "error_code": "AIR-01",
                "led_anim_type": "red_solid",
                "led_status_desc": "红灯常亮",
                "symptom_title": {"zh": "通水不出水", "en": "No Water Flow"},
                "symptom_desc": {"zh": "先排空气再检查阀门", "en": "Purge trapped air first"},
                "prechecks": [
                    {"q": {"zh": "角阀是否打开？", "en": "Is angle valve open?"}, "expected_answer": "yes"},
                ],
                "matched_step_id": "FAKE_STEP_999",
                "matched_part_sku": "FAKE-SKU-999",
            }

        monkeypatch.setattr(settings, "dashscope_api_key", "dummy-key-for-test")
        monkeypatch.setattr(ai_assist_svc, "_call_openai_compat_json", _fake_hallucinating_llm)

        r3 = client.post(
            "/api/v1/merchant/ai/generate-fault",
            headers=owner_headers,
            json={
                "symptom": "通水后红灯常亮不出水",
                "template_type": "water_v1",
                "existing_steps": existing_steps,
                "existing_parts": existing_parts,
            },
        )
        assert r3.status_code == 200
        d3 = r3.json()
        assert d3["matched_step_id"] is None
        assert d3["matched_part_sku"] is None
        assert d3["fix_steps_ref"] == []
        assert d3["fallback_spare_sku"] is None
        assert d3["error_code"] == "" and d3["led_anim_type"] == "red_solid"
        assert d3["prechecks"] == [] and d3["symptom_desc"] == {}


def test_ai_studio_recommend_parts_dedup_and_free_claim_policy():
    with TestClient(app) as client:
        owner_headers = _login_headers(client, "purespring_boss")

        # Existing parts include C-clip and PPC filter (with slightly different phrasing)
        res = client.post(
            "/api/v1/merchant/ai/recommend-parts",
            headers=owner_headers,
            json={
                "product_id": "ro600",
                "model_name": "RO-600G 厨下无桶净水器",
                "template_type": "water_v1",
                "existing_part_names": ["蓝色防漏卡扣", "PPC前置复合滤芯"],
            },
        )
        assert res.status_code == 200
        items = res.json()["items"]
        assert 3 <= len(items) <= 4
        _assert_no_placeholders(items)
        for item in items:
            assert "卡扣" not in item["name"]
            assert "PPC" not in item["name"]
            assert item["suggested_sku"]
            assert item["estimated_cost"] > 0
            assert item["cycle_note"]
            assert item["reason"]
            assert item["allow_free_claim"] is False
            assert item["image_url"] == ""
        assert res.json()["reference_only"] is True

        # Mech template test
        res_mech = client.post(
            "/api/v1/merchant/ai/recommend-parts",
            headers=owner_headers,
            json={
                "model_name": "北境 H1-5KW 驻车柴暖",
                "template_type": "mech_v1",
                "existing_part_names": ["不锈钢紧固卡箍"],
            },
        )
        assert res_mech.status_code == 200
        mech_items = res_mech.json()["items"]
        assert 3 <= len(mech_items) <= 4
        assert all("卡箍" not in it["name"] for it in mech_items)


def test_ai_studio_auth_and_tenant_isolation_across_all_4_endpoints():
    endpoints_and_payloads = [
        ("/api/v1/merchant/ai/parse-manual", {"product_id": "h1heat", "model_code": "H1-5KW", "manual_text": "1. 接油管"}),
        (
            "/api/v1/merchant/ai/polish-content",
            {
                "product_id": "h1heat",
                "mode": "simplify",
                "target_type": "step",
                "payload": {"title": "步骤标题", "instruction": "接好油管"},
            },
        ),
        (
            "/api/v1/merchant/ai/generate-fault",
            {"product_id": "h1heat", "symptom": "点火失败报错E08", "template_type": "mech_v1"},
        ),
        (
            "/api/v1/merchant/ai/recommend-parts",
            {"product_id": "h1heat", "model_name": "H1-5KW", "template_type": "mech_v1"},
        ),
    ]

    with TestClient(app) as client:
        ps_cs_headers = _login_headers(client, "purespring_cs")
        ps_owner_headers = _login_headers(client, "purespring_boss")
        nh_owner_headers = _login_headers(client, "nordheat_boss")

        for url, payload in endpoints_and_payloads:
            # Unauthenticated -> 401
            assert client.post(url, json=payload).status_code == 401
            # CS role -> 403
            assert client.post(url, headers=ps_cs_headers, json=payload).status_code == 403
            # Cross-tenant product_id (PureSpring owner targeting NordHeat's h1heat) -> 403
            assert client.post(url, headers=ps_owner_headers, json=payload).status_code == 403
            # Owning tenant (NordHeat owner targeting h1heat) -> 200
            assert client.post(url, headers=nh_owner_headers, json=payload).status_code == 200
