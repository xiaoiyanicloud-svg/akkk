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

from app.core.config import GENERATED_CDN_DIR, GUIDES_DIR, settings
from app.core.database import AsyncSessionLocal, init_db_tables
from app.data.generate_demo_assets import ensure_demo_assets
from app.schemas.guide import GuideContentSchema
from app.services.ai_assist_svc import parse_manual_and_reviews_to_config
from app.services.seed_svc import upsert_merchant_seed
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
    product_name: str,
    template: str,
    manual_text: str,
    reviews: list[str],
    region: str,
    pass_img: str,
    fail_img: str,
    diagram_img: str,
) -> dict[str, Any]:
    parsed = asyncio.run(
        parse_manual_and_reviews_to_config(
            model_code=model_code,
            product_name=product_name,
            template_type=template,  # type: ignore[arg-type]
            region_profile=region,  # type: ignore[arg-type]
            manual_text=manual_text,
            bad_reviews=reviews,
            pass_img=pass_img,
            fail_img=fail_img,
            diagram_img=diagram_img,
        )
    )
    content = parsed.content.model_dump()
    GuideContentSchema.model_validate(content)
    spares = [sp.model_dump() for sp in parsed.spares]
    r1 = reviews[0] if len(reviews) > 0 else (content["fault_cards"][0]["symptom_title"]["zh"] if content.get("fault_cards") else "新机接好管线/电源不出工作状态")
    r2 = reviews[1] if len(reviews) > 1 else (content["fault_cards"][1]["symptom_title"]["zh"] if len(content.get("fault_cards", [])) > 1 else "关键卡扣或接口未推到底导致渗漏/报错")
    r3 = reviews[2] if len(reviews) > 2 else (content["fault_cards"][2]["symptom_title"]["zh"] if len(content.get("fault_cards", [])) > 2 else "缺少小螺丝/卡扣或日常保养不知怎么复位")
    return {
        "content": content,
        "spares": spares,
        "ai_source": parsed.source,
        "ai_summary": parsed.summary,
        "r1": r1,
        "r2": r2,
        "r3": r3,
    }


async def _upsert_bundle_to_db(
    bundle: dict[str, Any],
    *,
    return_loss: float,
    brand: str,
    region: str,
    short_code: str,
    model_code: str,
) -> dict[str, Any]:
    ensure_demo_assets()
    await init_db_tables()
    payload = {
        "merchant": {
            "id": f"merchant_{short_code}",
            "name": brand,
            "unit_save_cost": float(return_loss),
            "currency": "USD" if region == "global" else "CNY",
            "cross_border_mode": region == "global",
        },
        "users": [
            {
                "id": f"usr_{short_code}_owner",
                "username": f"{short_code}_boss",
                "password": "akkk2026",
                "role": "owner",
            },
            {
                "id": f"usr_{short_code}_cs",
                "username": f"{short_code}_cs",
                "password": "akkk2026",
                "role": "cs",
            },
        ],
        "models": [
            {
                "id": short_code,
                "code": model_code,
                "config_json": bundle,
            }
        ],
    }
    async with AsyncSessionLocal() as db:
        return await upsert_merchant_seed(db, payload)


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

    manual_text = args.manual_text or ""
    if args.manual_file:
        manual_text = Path(args.manual_file).read_text(encoding="utf-8")

    reviews_raw = args.reviews or ""
    if args.reviews_file:
        reviews_raw = "\n".join(filter(None, [reviews_raw, Path(args.reviews_file).read_text(encoding="utf-8")]))

    reviews = [x.strip() for x in re.split(r"[\r\n|]+", reviews_raw) if x.strip()]
    if not reviews and not manual_text.strip():
        raise ValueError("Please provide --reviews/--reviews-file or --manual-text/--manual-file")

    built = _build_steps_and_faults(
        short_code=short_code,
        model_code=args.model_code,
        product_name=args.product,
        template=args.template,
        manual_text=manual_text,
        reviews=reviews,
        region=args.region,
        pass_img=pass_img,
        fail_img=fail_img,
        diagram_img=diagram_img,
    )

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    compliance = "AMAZON_PURE_SUPPORT" if args.region == "global" else "STANDARD_DIRECT"
    bundle = {
        "short_code": short_code,
        "region_profile": args.region,
        "template_type": args.template,
        "unit_return_loss": float(args.return_loss),
        "brand_name": {"zh": args.brand, "en": args.brand, "de": args.brand},
        "product_id": short_code,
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
        "content_confirmed_at": now_iso,
        "spares": built["spares"],
        "batches": [
            {
                "guide_id": f"guide_{short_code}_v1",
                "batch_code": f"{args.model_code}-STD",
                "version_no": 1,
                "batch_label_i18n": {"zh": "2026 主力款", "en": "2026 Standard"},
                "batch_thumb_url": batch_thumb,
                "is_active": True,
                "content_confirmed_by": "boss-demo-cli",
                "content_confirmed_at": now_iso,
                "content": built["content"],
            }
        ],
    }

    GUIDES_DIR.mkdir(parents=True, exist_ok=True)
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
    asyncio.run(
        _upsert_bundle_to_db(
            bundle,
            return_loss=args.return_loss,
            brand=args.brand,
            region=args.region,
            short_code=short_code,
            model_code=args.model_code,
        )
    )

    break_even = max(3, round(2980 / max(args.return_loss, 100)))
    demo_url = f"{settings.public_base_url.rstrip('/')}/s/{short_code}"
    admin_url = f"{settings.admin_base_url.rstrip('/')}/"
    pitch_out = outreach_dir / "boss_outreach_kit.md"
    pitch_out.write_text(
        f"""# 专属老板敲门包 · {args.brand}（{args.model_code}）

- **店铺/品牌**：{args.shop_name}
- **专属样板链接（立即打开演示）**：`{demo_url}`
- **商家体验工作台**：`{admin_url}`（老板号 `{short_code}_boss` / 客服号 `{short_code}_cs` · 密码 `akkk2026`）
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
    p.add_argument("--reviews", default="", help="Pipe-separated top bad reviews")
    p.add_argument("--reviews-file", default="", help="Path to text file of bad reviews")
    p.add_argument("--manual-text", default="", help="Raw manual text for AI Engine 1 parsing")
    p.add_argument("--manual-file", default="", help="Path to raw manual text file for AI Engine 1 parsing")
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
