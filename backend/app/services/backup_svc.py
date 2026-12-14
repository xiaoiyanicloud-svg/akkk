from __future__ import annotations

from datetime import datetime, timezone
from html import escape
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import BACKUPS_DIR, GENERATED_CDN_DIR
from app.models.db_models import Product, ProductGuide, QrChannel, Tenant
from app.services.sticker_svc import render_sticker_svg_from_data


def _render_offline_html(product: Product, guide: ProductGuide, compliance: str) -> str:
    zh_name = product.name_i18n.get("zh") or product.model_code
    en_name = product.name_i18n.get("en") or product.model_code
    batch = guide.batch_label_i18n.get("zh") or guide.batch_code
    steps_html = []
    for idx, st in enumerate(guide.content_json.get("steps", []), start=1):
        t_zh = escape(st.get("title", {}).get("zh", ""))
        t_en = escape(st.get("title", {}).get("en", ""))
        i_zh = escape(st.get("instruction", {}).get("zh", ""))
        i_en = escape(st.get("instruction", {}).get("en", ""))
        tip_zh = escape(st.get("pitfall_tip", {}).get("zh", ""))
        steps_html.append(
            f"""
            <article class="step">
              <h3>Step {idx} · {t_zh} / {t_en}</h3>
              <p>{i_zh}</p>
              <p class="en">{i_en}</p>
              {f'<div class="tip"><strong>Key Check:</strong> {tip_zh}</div>' if tip_zh else ''}
            </article>
            """
        )

    spares_html = "".join(
        f"<li><code>{escape(sp.get('sku', ''))}</code> — {escape(sp.get('name_i18n', {}).get('zh', ''))} / {escape(sp.get('name_i18n', {}).get('en', ''))}</li>"
        for sp in (product.spares_json or [])
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>{escape(product.model_code)} · {escape(zh_name)} Offline Support Archive</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 780px; margin: 32px auto; padding: 0 20px; color: #18181b; background: #fafaf9; line-height: 1.6; }}
    header {{ border-bottom: 2px solid #18181b; padding-bottom: 16px; margin-bottom: 24px; }}
    .meta {{ font-size: 13px; color: #52525b; }}
    .step {{ background: #fff; border: 1px solid #e4e4e7; border-radius: 10px; padding: 18px; margin-bottom: 16px; }}
    .en {{ color: #52525b; font-size: 14px; }}
    .tip {{ background: #fef3c7; border-left: 3px solid #d97706; padding: 8px 12px; margin-top: 8px; font-size: 14px; }}
  </style>
</head>
<body>
  <header>
    <div class="meta">Model: {escape(product.model_code)} | Batch: {escape(batch)} | Mode: {escape(compliance)}</div>
    <h1>{escape(zh_name)}</h1>
    <p class="en">{escape(en_name)}</p>
  </header>
  <section>
    <h2>Standard Steps</h2>
    {''.join(steps_html)}
  </section>
  <section>
    <h2>Covered Spare Parts</h2>
    <ul>{spares_html}</ul>
  </section>
</body>
</html>
"""


async def build_offline_backup_zip(db: AsyncSession, *, tenant_id: str) -> tuple[str, bytes]:
    t_res = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
    tenant = t_res.scalar_one()

    p_res = await db.execute(select(Product).where(Product.tenant_id == tenant_id))
    products = {p.id: p for p in p_res.scalars().all()}

    ch_res = await db.execute(select(QrChannel).where(QrChannel.tenant_id == tenant_id))
    channels = list(ch_res.scalars().all())
    comp_by_prod = {ch.product_id: ch.channel_compliance_profile for ch in channels}

    g_res = await db.execute(
        select(ProductGuide).where(ProductGuide.tenant_id == tenant_id, ProductGuide.is_active.is_(True))
    )
    guides = list(g_res.scalars().all())

    buf = BytesIO()
    manifest = {
        "exported_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tenant_id": tenant.id,
        "tenant_name": tenant.name,
        "login_account": tenant.login_account,
        "products": [
            {
                "id": p.id,
                "model_code": p.model_code,
                "name_i18n": p.name_i18n,
                "currency": p.currency,
                "unit_return_loss": float(p.unit_return_loss),
                "spares": p.spares_json,
            }
            for p in products.values()
        ],
    }

    written_media: set[str] = set()
    with ZipFile(buf, "w", compression=ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))

        for g in guides:
            prod = products.get(g.product_id)
            if not prod:
                continue
            comp = comp_by_prod.get(prod.id, "STANDARD_DIRECT")
            zf.writestr(
                f"guides/{prod.model_code}_{g.batch_code}_v{g.version_no}.json",
                json.dumps(g.content_json, ensure_ascii=False, indent=2),
            )
            zf.writestr(
                f"offline_html/{prod.model_code}_{g.batch_code}.html",
                _render_offline_html(prod, g, comp),
            )

            # Copy local /cdn assets referenced by guide steps if present on disk
            for st in g.content_json.get("steps", []):
                pc = st.get("photo_check") or {}
                for url_key in [
                    st.get("poster_url"),
                    pc.get("pass_ref_img_url"),
                    pc.get("fail_ref_img_url"),
                ]:
                    if isinstance(url_key, str) and url_key.startswith("/cdn/"):
                        rel = url_key.removeprefix("/cdn/").lstrip("/")
                        arc = f"media/{rel}"
                        asset_path: Path = GENERATED_CDN_DIR / rel
                        if arc not in written_media and asset_path.is_file():
                            zf.write(asset_path, arcname=arc)
                            written_media.add(arc)

        for ch in channels:
            prod = products.get(ch.product_id)
            if not prod:
                continue
            for size in ("50x30", "60x40"):
                svg = render_sticker_svg_from_data(
                    short_code=ch.short_code,
                    model_code=prod.model_code,
                    region_profile=tenant.region_profile,
                    compliance=ch.channel_compliance_profile,  # type: ignore[arg-type]
                    sticker_cfg=ch.sticker_config_json or {},
                    size_preset=size,
                )
                zf.writestr(f"stickers/sticker-{ch.short_code}-{size}.svg", svg)

    raw_zip = buf.getvalue()
    filename = f"akkk-backup-{tenant.login_account}.zip"
    (BACKUPS_DIR / filename).write_bytes(raw_zip)
    return filename, raw_zip
