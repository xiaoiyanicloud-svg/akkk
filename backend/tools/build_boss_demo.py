"""Stage 0.5 Rapid Boss-Demo Pack Generator.

Usage example:
  python tools/build_boss_demo.py ^
    --short-code k8boss ^
    --model-code "KF-200A" ^
    --brand "极萃商用饮品" ^
    --product "半自动意式咖啡机 KF-200A" ^
    --template water_v1 ^
    --region cn ^
    --return-loss 320 ^
    --reviews "蒸汽管没排空气不出奶泡|手柄胶圈没压紧漏水|报错E02不知道怎么复位" ^
    --shop-name "极萃官方旗舰店"
"""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
import json
import re
import sys
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from PIL import Image, ImageOps
import pillow_heif

from sqlalchemy import select

from app.core.config import GENERATED_CDN_DIR, GUIDES_DIR, settings
from app.core.database import AsyncSessionLocal, init_db_tables
from app.data.seed import seed_initial_tenants_and_guides
from app.models.db_models import Product, ProductGuide, QrChannel, Tenant
from app.schemas.guide import GuideContentSchema
from app.services.sticker_svc import render_sticker_svg_from_data

pillow_heif.register_heif_opener()


def _copy_as_webp(src: Path, dest_rel: str) -> str:
    target = GENERATED_CDN_DIR / dest_rel
    target.parent.mkdir(parents=True, exist_ok=True)
    img = Image.open(src)
    img = ImageOps.exif_transpose(img).convert("RGB")
    if max(img.width, img.height) > 1280:
        img.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
    img.save(target, format="WEBP", quality=86)
    return f"/cdn/{dest_rel.replace('\\', '/')}"


def _build_steps_and_faults(
    *,
    short_code: str,
    model_code: str,
    template: str,
    reviews: list[str],
    region: str,
    pass_img: str,
    fail_img: str,
    diagram_img: str,
) -> dict[str, Any]:
    r1 = reviews[0] if len(reviews) > 0 else "新机接好管线/电源不出工作状态"
    r2 = reviews[1] if len(reviews) > 1 else "关键卡扣或接口未推到底导致渗漏/报错"
    r3 = reviews[2] if len(reviews) > 2 else "缺少小螺丝/卡扣或日常保养不知怎么复位"

    if template == "water_v1":
        spec_options = [
            {"key": "std_in", "label": {"zh": "标准自来水直连款", "en": "Standard Direct Line"}},
            {"key": "tank_in", "label": {"zh": "外置水箱款", "en": "External Tank Variant"}},
        ]
        default_spare = {"sku": f"SP-{short_code.upper()}-SEAL", "name_zh": "专用密封圈/快接卡扣备件包", "name_en": "Seal & Quick-Clip Kit", "cost": 8.0}
        diff_zh = "唯一观察点：正确=接口完全插到底且锁紧卡扣；错误=管口留缝或密封圈歪斜！"
        diff_en = "Key Check: PASS = tube/seal fully seated and locked; FAIL = gap visible!"
    else:
        spec_options = [
            {"key": "12v", "label": {"zh": "12V/直流供电款", "en": "12V DC Variant"}},
            {"key": "220v", "label": {"zh": "家用/商用插电款", "en": "AC Power Variant"}},
        ]
        default_spare = {"sku": f"SP-{short_code.upper()}-PART", "name_zh": "原厂易损卡扣/传感器小配件", "name_en": "OEM Clamp / Sensor Spare", "cost": 12.0}
        diff_zh = "唯一观察点：正确=管线或插头完全越过倒刺锁紧；错误=金属接头外露留缝！"
        diff_en = "Key Check: PASS = connector covers full shoulder; FAIL = collar gap exposed!"

    specs = [s["key"] for s in spec_options]
    steps = [
        {
            "step_id": f"{short_code}_s1",
            "scene": "unboxing_install",
            "apply_specs": specs,
            "title": {"zh": f"第1步：排查【{r1}】安装要点", "en": f"Step 1: Fix Setup Issue — {r1}"},
            "instruction": {"zh": f"对应型号 {model_code}：先拆除运输保护堵头/封条，按图对齐主接口推到底并听见咔哒锁定声。", "en": f"For {model_code}: remove shipping plugs and seat main connector past lock shoulder."},
            "pitfall_tip": {"zh": f"⚠️ 差评最高发：{r1} 90% 因未排气或未推到底引起，无需退机。", "en": f"⚠️ Top return cause: {r1} — almost always incomplete priming/seating."},
            "poster_url": diagram_img,
            "hotspots": [{"x_pct": 50.0, "y_pct": 48.0, "label": {"zh": "对齐推到底锁紧处", "en": "Push & Lock Here"}}],
            "quick_faqs": [
                {"q": {"zh": f"遇到「{r1}」怎么办？", "en": f"Why does '{r1}' happen?"}, "a": {"zh": "按本步提示排空气/重插到底并长按复位 3 秒，即可恢复正常工作。", "en": "Prime air / reseat connector firmly and hold RESET 3s."}},
                {"q": {"zh": "刚通电/通水有声音正常吗？", "en": "Is initial noise normal?"}, "a": {"zh": "前 60 秒排空内部余气会有轻微声响，属正常现象。", "en": "Initial 60s priming sound is normal."}},
            ],
            "linked_fault_id": f"{short_code}_f1",
        },
        {
            "step_id": f"{short_code}_s2",
            "scene": "unboxing_install",
            "apply_specs": specs,
            "title": {"zh": f"第2步：防【{r2}】接口微距核验", "en": f"Step 2: Macro Photo Check ({r2})"},
            "instruction": {"zh": "用手机对准接口拍一张近照，AI 自动对照厂家标准图确认是否装到位或坏了小件。", "en": "Snap one close-up of the joint so we verify proper fit vs defective clip."},
            "pitfall_tip": {"zh": f"⚠️ 若拍完确认为卡扣/垫圈缺失，直接领 4 位口令免费补寄，不用退整机。", "en": "⚠️ If a clip or seal is damaged, get a 4-char code for free part dispatch."},
            "poster_url": diagram_img,
            "hotspots": [{"x_pct": 42.0, "y_pct": 50.0, "label": {"zh": "对准此处拍近照", "en": "Photo target"}}],
            "quick_faqs": [
                {"q": {"zh": f"还出现「{r2}」怎么办？", "en": f"Still seeing '{r2}'?"}, "a": {"zh": "点击下方【拍照核验】核对间隙；确属小件问题可直接免费补寄新配件。", "en": "Use Photo Check below to inspect gap or request free replacement part."}},
            ],
            "linked_fault_id": f"{short_code}_f2",
            "photo_check": {
                "enabled": True,
                "svg_mask_type": "tube_connector_horizontal",
                "pass_ref_img_url": pass_img,
                "fail_ref_img_url": fail_img,
                "difference_highlight": {"zh": diff_zh, "en": diff_en},
                "min_confidence": 0.80,
                "physical_verify_tip": {"zh": "外观检查通过 ✅ 请试机运行 10 秒确认接口无渗漏/松脱再完成收尾。", "en": "Visual check passed ✅ Test run 10s to confirm tight seal."},
                "check_prompt": f"Inspect {model_code} main connector/seal photo. Verify it matches PASS reference without gap or broken clip ({default_spare['sku']}).",
            },
        },
        {
            "step_id": f"{short_code}_ops",
            "scene": "daily_operation",
            "apply_specs": specs,
            "title": {"zh": f"日常保养与解决【{r3}】", "en": f"Care & Maintenance ({r3})"},
            "instruction": {"zh": "定期清理滤网/更换耗材后，按规定长按复位键 3 秒清零提示灯。", "en": "Clean/replace wear parts periodically and hold RESET 3s after service."},
            "pitfall_tip": {"zh": "⚠️ 保留机身二维码贴纸，半年后保养/查故障随时再扫。", "en": "⚠️ Keep QR sticker on body for future maintenance."},
            "poster_url": diagram_img,
            "hotspots": [],
            "quick_faqs": [],
        },
    ]

    if region == "cn":
        steps[2]["consumable_reorder"] = {
            "title": f"{model_code} 原厂易损件/耗材直发",
            "subtitle": "官方原厂直供，扫码一键补齐",
            "cta": "查看原厂耗材配件",
            "spare_sku": default_spare["sku"],
            "url": "https://example.com/oem-consumables",
        }

    fault_cards = [
        {
            "fault_id": f"{short_code}_f1",
            "error_code": "ERR-01",
            "led_anim_type": "red_solid",
            "symptom_title": {"zh": r1, "en": r1},
            "symptom_desc": {"zh": "90% 属首次装机未排空气或开关未完全开启", "en": "Usually priming/valve precheck needed"},
            "prechecks": [{"q": {"zh": "总电源/进水进油开关及运输保护塞是否均已确认打开或拔除？", "en": "Main switch open & shipping plugs removed?"}}],
            "fix_steps_ref": [f"{short_code}_s1"],
            "fallback_spare_sku": default_spare["sku"],
        },
        {
            "fault_id": f"{short_code}_f2",
            "error_code": "ERR-02",
            "led_anim_type": "red_fast_blink_3",
            "symptom_title": {"zh": f"{r2} / {r3}", "en": f"{r2} / {r3}"},
            "symptom_desc": {"zh": "接口卡扣间隙或小配件缺损引发保护报错", "en": "Loose joint gap or missing small clip"},
            "prechecks": [{"q": {"zh": "是否已对照第2步拍照确认卡扣锁紧无间隙？", "en": "Confirmed collar locked with zero gap?"}}],
            "fix_steps_ref": [f"{short_code}_s2"],
            "fallback_spare_sku": default_spare["sku"],
        },
    ]

    content = {
        "schema_version": "1.2",
        "supported_langs": ["zh", "en", "de"] if region == "global" else ["zh", "en"],
        "spec_options": spec_options,
        "unboxing_items": [
            {"id": f"{short_code}_u1", "name": {"zh": f"{model_code} 主机 ×1", "en": f"{model_code} Unit ×1"}, "thumb_url": "/cdn/part_host.webp", "spare_sku": None},
            {"id": f"{short_code}_u2", "name": {"zh": default_spare["name_zh"], "en": default_spare["name_en"]}, "thumb_url": "/cdn/part_clip.webp", "spare_sku": default_spare["sku"]},
        ],
        "steps": steps,
        "fault_cards": fault_cards,
    }
    # Validate strictly against Stage 0 schema before writing
    GuideContentSchema.model_validate(content)

    return {
        "content": content,
        "default_spare": default_spare,
        "r1": r1,
        "r2": r2,
        "r3": r3,
    }


async def _upsert_bundle_to_db(bundle: dict[str, Any], return_loss: float) -> None:
    await init_db_tables()
    async with AsyncSessionLocal() as db:
        await seed_initial_tenants_and_guides(db)
        login_acc = "demo_global" if bundle["region_profile"] == "global" else "demo_cn"
        t_res = await db.execute(select(Tenant).where(Tenant.login_account == login_acc))
        tenant = t_res.scalar_one()

        short_code = bundle["short_code"]
        prod_id = bundle["product_id"]
        p_res = await db.execute(select(Product).where(Product.id == prod_id))
        prod = p_res.scalar_one_or_none()
        if not prod:
            prod = Product(
                id=prod_id,
                tenant_id=tenant.id,
                model_code=bundle["model_code"],
                name_i18n=bundle["product_name"],
                brand_name_i18n=bundle["brand_name"],
                template_type="water_v1",
                currency="USD" if bundle["region_profile"] == "global" else "CNY",
                unit_return_loss=return_loss,
                spares_json=bundle["spares"],
                emergency_contact=bundle["emergency_contact"],
            )
            db.add(prod)

        b0 = bundle["batches"][0]
        g_res = await db.execute(select(ProductGuide).where(ProductGuide.id == b0["guide_id"]))
        if not g_res.scalar_one_or_none():
            db.add(
                ProductGuide(
                    id=b0["guide_id"],
                    tenant_id=tenant.id,
                    product_id=prod_id,
                    version_no=1,
                    batch_code=b0["batch_code"],
                    batch_label_i18n=b0["batch_label_i18n"],
                    batch_thumb_url=b0.get("batch_thumb_url"),
                    content_json=b0["content"],
                    content_confirmed_by="boss-demo-cli",
                    content_confirmed_at=datetime.now(timezone.utc),
                    is_active=True,
                )
            )

        ch_res = await db.execute(select(QrChannel).where(QrChannel.short_code == short_code))
        if not ch_res.scalar_one_or_none():
            db.add(
                QrChannel(
                    id=f"ch_{short_code}",
                    tenant_id=tenant.id,
                    product_id=prod_id,
                    short_code=short_code,
                    channel_compliance_profile=bundle["channel_compliance_profile"],
                    sticker_config_json=bundle["sticker_config"],
                )
            )
        await db.commit()


async def _remove_bundle_from_db(short_code: str) -> None:
    async with AsyncSessionLocal() as db:
        ch_res = await db.execute(select(QrChannel).where(QrChannel.short_code == short_code))
        ch = ch_res.scalar_one_or_none()
        if ch:
            pid = ch.product_id
            await db.delete(ch)
            g_res = await db.execute(select(ProductGuide).where(ProductGuide.product_id == pid))
            for g in g_res.scalars().all():
                await db.delete(g)
            p_res = await db.execute(select(Product).where(Product.id == pid))
            p = p_res.scalar_one_or_none()
            if p:
                await db.delete(p)
            await db.commit()


def generate_pack(args: argparse.Namespace) -> tuple[Path, Path]:
    short_code = re.sub(r"[^a-z0-9_]", "", args.short_code.lower())
    if not short_code:
        raise ValueError("Invalid short_code")

    if args.template == "water_v1":
        pass_img = "/cdn/ro_s2_pass.webp"
        fail_img = "/cdn/ro_s2_fail.webp"
        diagram_img = "/cdn/ro_s2_diagram.webp"
        batch_thumb = "/cdn/ro_batch_clip.webp"
    else:
        pass_img = "/cdn/h1_s1_pass.webp"
        fail_img = "/cdn/h1_s1_fail.webp"
        diagram_img = "/cdn/h1_s1_diagram.webp"
        batch_thumb = "/cdn/h1_batch_std.webp"

    if args.pass_photo:
        pass_img = _copy_as_webp(Path(args.pass_photo), f"{short_code}/pass.webp")
    if args.fail_photo:
        fail_img = _copy_as_webp(Path(args.fail_photo), f"{short_code}/fail.webp")
    if args.diagram_photo:
        diagram_img = _copy_as_webp(Path(args.diagram_photo), f"{short_code}/diagram.webp")

    reviews = [x.strip() for x in args.reviews.split("|") if x.strip()]
    built = _build_steps_and_faults(
        short_code=short_code,
        model_code=args.model_code,
        template=args.template,
        reviews=reviews,
        region=args.region,
        pass_img=pass_img,
        fail_img=fail_img,
        diagram_img=diagram_img,
    )

    compliance = "AMAZON_PURE_SUPPORT" if args.region == "global" else "STANDARD_DIRECT"
    bundle = {
        "short_code": short_code,
        "region_profile": args.region,
        "brand_name": {"zh": args.brand, "en": args.brand, "de": args.brand},
        "product_id": f"prod_{short_code}",
        "model_code": args.model_code,
        "product_name": {"zh": args.product, "en": args.product, "de": args.product},
        "channel_compliance_profile": compliance,
        "sticker_config": {
            "size": "50x30",
            "anti_mix_tag": f"{args.model_code} 专用 · 勿贴混" if args.region == "cn" else f"{args.model_code} · DO NOT MIX",
            "title": {
                "zh": "开箱必扫 · 1分钟装机/排障 · 少件直发",
                "en": "Setup Help / Error Fix / Parts Support",
                "de": "1-Min Aufbauhilfe & Teile-Service",
            },
        },
        "emergency_contact": {
            "label": "官方售后技术支持",
            "phone": args.support_contact,
            "email": args.support_contact,
        },
        "content_confirmed_at": "2026-12-15T00:00:00Z",
        "spares": [
            {
                "sku": built["default_spare"]["sku"],
                "name_i18n": {"zh": built["default_spare"]["name_zh"], "en": built["default_spare"]["name_en"]},
                "part_cost": built["default_spare"]["cost"],
                "reorder_url": None if compliance == "AMAZON_PURE_SUPPORT" else "https://example.com/oem-spare",
            }
        ],
        "batches": [
            {
                "guide_id": f"guide_{short_code}_v1",
                "batch_code": f"{args.model_code}-STD",
                "batch_label_i18n": {"zh": "2026 主力款", "en": "2026 Standard"},
                "batch_thumb_url": batch_thumb,
                "content": built["content"],
            }
        ],
    }

    guide_out = GUIDES_DIR / f"{short_code}.json"
    guide_out.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")

    outreach_dir = REPO_DIR / "outreach" / short_code
    outreach_dir.mkdir(parents=True, exist_ok=True)
    svg_out = outreach_dir / f"sticker_{short_code}_50x30.svg"
    svg_out.write_text(
        render_sticker_svg_from_data(
            short_code=short_code,
            model_code=args.model_code,
            region_profile=args.region,
            compliance=compliance,
            sticker_cfg=bundle["sticker_config"],
            size_preset="50x30",
            lang="en" if args.region == "global" else "zh",
        ),
        encoding="utf-8",
    )
    asyncio.run(_upsert_bundle_to_db(bundle, return_loss=args.return_loss))

    break_even = max(3, round(2980 / max(args.return_loss, 100)))
    demo_url = f"{settings.public_base_url.rstrip('/')}/s/{short_code}"
    pitch_out = outreach_dir / "boss_outreach_kit.md"
    pitch_out.write_text(
        f"""# 专属老板敲门包 · {args.brand}（{args.model_code}）

- **店铺/品牌**：{args.shop_name}
- **专属样板链接（立即打开演示）**：`{demo_url}`
- **印刷贴纸文件**：`sticker_{short_code}_50x30.svg`
- **扒取的高频假故障差评 TOP 3**：
  1. {built['r1']}
  2. {built['r2']}
  3. {built['r3']}

---

## 一、直接发给老板/售后负责人的微信敲门话术

> X总好！刚看了你们家 **{args.shop_name}** 那款【{args.model_code} {args.product}】的中差评，好几条都是因为买家遇到“{built['r1']} / {built['r2']}”直接点退货或要求售后上门，其实机器根本没坏。
> 你们现在退一台重货来回运费加折损（或派一次上门）至少亏 **¥{int(args.return_loss)}** 块。我拿这款最容易退货的 3 个卡点，花半小时做了个**“专拦假故障的扫码退货止损器”**样板（见链接 `{demo_url}`），您点开试 20 秒：
> - 跟普通视频二维码不同，买家按步骤点选就能自己排掉 80% 假故障；
> - 真遇到【{built['r3']}】直接拍张近照拿 4 位短口令回千牛/旺旺领几块钱小配件，不用整机退回来！
>
> **不用改彩盒、不用折腾你们 IT，甚至不用你们自己写文案**——把说明书和客服最烦的 5 个问题丢给我，安排技术员打个 **15 分钟微信视频**让我现场截好正误对比图，48 小时上线，顺丰直寄 **500 张防水耐磨卷筒平面贴**到你车间。
> **¥2,980 实战试跑包**（真买家跑出第 5–10 单有效拦截再算账转年费，且这 ¥2,980 **全额抵扣**首年年费）。这 500 台里只要少退 **{break_even} 台** 就回本了，方便加个微信聊 5 分钟吗？

---

## 二、收到 ¥2,980 后：15 分钟微信视频云取景拍照清单

1. 让工厂技术员手机切后置摄像头，找一张白桌或亮光处摆好 `{args.model_code}` 样机；
2. 现场拍 2 组微距特写发微信原图：① 关键接口/管路**完全插到底锁死**的近照（Pass）；② 故意**留出 3mm 缝隙或忘装卡扣**的近照（Fail）；
3. 录 2 段 10 秒拆装/排空气静音手机小视频 + 指明面板上**非保护膜的永久平面贴标位置**（控制面板旁或水箱正面）。
""",
        encoding="utf-8",
    )
    return guide_out, outreach_dir


def main() -> None:
    p = argparse.ArgumentParser(description="Stage 0.5 Boss Demo Pack Generator")
    p.add_argument("--short-code", required=True, help="6-8 char alphanumeric code, e.g. kf200")
    p.add_argument("--model-code", required=True, help="Product model code shown on sticker")
    p.add_argument("--brand", required=True, help="Brand name")
    p.add_argument("--product", required=True, help="Product title")
    p.add_argument("--template", default="water_v1", choices=["water_v1", "mech_v1"])
    p.add_argument("--region", default="cn", choices=["cn", "global"])
    p.add_argument("--return-loss", type=float, default=300.0, help="RMB loss per return or dispatch")
    p.add_argument("--reviews", required=True, help="Pipe-separated top 3 bad reviews")
    p.add_argument("--shop-name", default="品牌官方旗舰店")
    p.add_argument("--support-contact", default="400-800-0000")
    p.add_argument("--pass-photo", default="")
    p.add_argument("--fail-photo", default="")
    p.add_argument("--diagram-photo", default="")
    args = p.parse_args()

    guide_out, outreach_dir = generate_pack(args)
    print(f"Created boss demo guide: {guide_out}")
    print(f"Created outreach kit:    {outreach_dir}")


if __name__ == "__main__":
    main()
