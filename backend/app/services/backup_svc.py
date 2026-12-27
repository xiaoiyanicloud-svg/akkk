from __future__ import annotations

import copy
from datetime import datetime, timezone
from html import escape
from io import BytesIO
import json
from pathlib import Path
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import BACKUPS_DIR, GENERATED_CDN_DIR, UPLOAD_DIR
from app.models.db_models import Merchant, ProductModel, Publication, ReleaseSnapshot
from app.services.sticker_svc import render_model_sticker_svg


def _collect_and_rewrite_assets(
    value: Any,
    asset_files: dict[str, Path],
    *,
    merchant_id: str,
) -> Any:
    """Recursively find safe local /cdn/ and /uploads/ URLs, map to ./assets/<name>, and enforce tenant & root bounds."""
    if isinstance(value, dict):
        return {k: _collect_and_rewrite_assets(v, asset_files, merchant_id=merchant_id) for k, v in value.items()}
    if isinstance(value, list):
        return [_collect_and_rewrite_assets(item, asset_files, merchant_id=merchant_id) for item in value]
    if isinstance(value, str):
        raw = value.strip()
        if raw.startswith("/cdn/"):
            rel = raw.removeprefix("/cdn/").lstrip("/\\")
            if not rel or ".." in Path(rel).parts:
                return value
            cdn_root = GENERATED_CDN_DIR.resolve()
            disk_path = (cdn_root / rel).resolve()
            if not disk_path.is_relative_to(cdn_root) or not disk_path.is_file():
                return value
            rel_posix = disk_path.relative_to(cdn_root).as_posix()
            # Enforce merchant directory isolation: shared root demo assets (*.webp) or own merchant/<id>/...
            if "/" in rel_posix and not rel_posix.startswith(f"merchant/{merchant_id}/"):
                return value
            safe_name = f"cdn_{rel_posix.replace('/', '_')}"
            arc_name = f"assets/{safe_name}"
            asset_files[arc_name] = disk_path
            return f"./{arc_name}"
        elif raw.startswith("/uploads/"):
            rel = raw.removeprefix("/uploads/").lstrip("/\\")
            # Only direct child filenames inside UPLOAD_DIR are allowed; no path traversal
            if not rel or rel != Path(rel).name or ".." in rel or "/" in rel or "\\" in rel:
                return value
            upload_root = UPLOAD_DIR.resolve()
            disk_path = (upload_root / rel).resolve()
            if not disk_path.is_relative_to(upload_root) or not disk_path.is_file():
                return value
            safe_name = f"up_{rel}"
            arc_name = f"assets/{safe_name}"
            asset_files[arc_name] = disk_path
            return f"./{arc_name}"
    return value


def _build_offline_viewer_html(merchant_name: str, data_payload: dict[str, Any]) -> str:
    safe_json = json.dumps(data_payload, ensure_ascii=False).replace("</", "<\\/")
    title = escape(f"{merchant_name} · 离线售后说明书与排障手册")
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>{title}</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif; background: #F5F6F8; color: #111827; line-height: 1.55; }}
    .wrap {{ max-width: 980px; margin: 0 auto; padding: 24px 16px 64px; }}
    .bar {{ background: #fff; border: 1px solid #EAECF0; border-radius: 14px; padding: 16px 20px; display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between; margin-bottom: 16px; }}
    .brand {{ font-size: 16px; font-weight: 700; }}
    .meta {{ font-size: 12px; color: #6B7280; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 8px; }}
    select {{ height: 36px; padding: 0 12px; border: 1px solid #EAECF0; border-radius: 10px; background: #F5F6F8; font-size: 13px; font-weight: 600; color: #111827; }}
    .card {{ background: #fff; border: 1px solid #EAECF0; border-radius: 14px; padding: 18px 20px; margin-bottom: 16px; }}
    .h2 {{ font-size: 14px; font-weight: 700; margin: 0 0 12px; padding-bottom: 8px; border-bottom: 1px solid #EAECF0; }}
    .step {{ border: 1px solid #EAECF0; border-radius: 12px; padding: 14px; margin-bottom: 12px; background: #FAFAFA; }}
    .step-title {{ font-size: 14px; font-weight: 700; margin-bottom: 6px; }}
    .step-img {{ max-width: 100%; max-height: 280px; border-radius: 10px; border: 1px solid #EAECF0; background: #111827; display: block; margin: 10px 0; }}
    .tip {{ background: #FFFBEB; border: 1px solid #FDE68A; color: #92400E; padding: 8px 12px; border-radius: 8px; font-size: 12px; margin-top: 8px; }}
    .fault {{ border: 1px solid #EAECF0; border-radius: 12px; padding: 14px; margin-bottom: 10px; }}
    .badge {{ display: inline-block; padding: 2px 8px; border-radius: 6px; font-family: monospace; font-size: 12px; font-weight: 700; background: #111827; color: #fff; margin-right: 6px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #EAECF0; }}
    th {{ color: #6B7280; font-weight: 600; font-size: 12px; }}
    .stickers {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 12px; }}
    .stickers img {{ width: 100%; border: 1px solid #EAECF0; border-radius: 10px; background: #fff; padding: 8px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="bar">
      <div>
        <div class="brand">{escape(merchant_name)} · 离线售后手册</div>
        <div class="meta" id="meta-line"></div>
      </div>
      <div class="controls">
        <select id="model-select"></select>
        <select id="batch-select"></select>
      </div>
    </div>
    <div id="content"></div>
  </div>
  <script>
    window.__AKKK_OFFLINE_DATA__ = {safe_json};
    (function () {{
      var data = window.__AKKK_OFFLINE_DATA__;
      var modelSel = document.getElementById('model-select');
      var batchSel = document.getElementById('batch-select');
      var contentEl = document.getElementById('content');
      var metaEl = document.getElementById('meta-line');
      metaEl.textContent = '导出时间：' + data.exported_at + ' · 共 ' + data.models.length + ' 款机型（完全离线可用）';

      function t(obj) {{
        if (!obj) return '';
        if (typeof obj === 'string') return obj;
        return obj.zh || obj.en || obj.de || '';
      }}
      function esc(s) {{
        return String(s || '').replace(/[&<>"']/g, function(c) {{
          return ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}})[c];
        }});
      }}

      data.models.forEach(function(m, i) {{
        var opt = document.createElement('option');
        opt.value = i;
        opt.textContent = m.model_code + ' · ' + t(m.product_name);
        modelSel.appendChild(opt);
      }});

      function populateBatches(mIdx) {{
        var m = data.models[mIdx];
        batchSel.innerHTML = '';
        (m.batches || []).forEach(function(b, bi) {{
          var opt = document.createElement('option');
          opt.value = bi;
          opt.textContent = b.batch_code + ' · ' + t(b.batch_label_i18n);
          batchSel.appendChild(opt);
        }});
        render(mIdx, 0);
      }}

      function render(mIdx, bIdx) {{
        var m = data.models[mIdx];
        var b = (m.batches || [])[bIdx] || {{}};
        var c = b.content || {{}};
        var html = '';

        html += '<div class="card"><h2 class="h2">安装与保养步骤 (' + (c.steps || []).length + ')</h2>';
        (c.steps || []).forEach(function(st, idx) {{
          html += '<div class="step">';
          html += '<div class="step-title">' + (idx + 1) + '. ' + esc(t(st.title)) + '</div>';
          html += '<div>' + esc(t(st.instruction)) + '</div>';
          if (st.poster_url) html += '<img class="step-img" src="' + esc(st.poster_url) + '" alt="" />';
          if (t(st.pitfall_tip)) html += '<div class="tip"><strong>避坑提醒：</strong>' + esc(t(st.pitfall_tip)) + '</div>';
          if ((st.quick_faqs || []).length) {{
            html += '<div style="margin-top:8px;font-size:12px;color:#374151;">';
            st.quick_faqs.forEach(function(fq) {{
              html += '<div><strong>Q：</strong>' + esc(t(fq.q)) + ' <strong>A：</strong>' + esc(t(fq.a)) + '</div>';
            }});
            html += '</div>';
          }}
          html += '</div>';
        }});
        html += '</div>';

        html += '<div class="card"><h2 class="h2">故障排查树 (' + (c.fault_cards || []).length + ')</h2>';
        (c.fault_cards || []).forEach(function(fc) {{
          html += '<div class="fault">';
          html += '<div><span class="badge">' + esc(fc.error_code || 'FAULT') + '</span><strong>' + esc(t(fc.symptom_title)) + '</strong></div>';
          if (t(fc.symptom_desc)) html += '<div style="font-size:13px;color:#4B5563;margin-top:4px;">' + esc(t(fc.symptom_desc)) + '</div>';
          if ((fc.prechecks || []).length) {{
            html += '<ul style="margin:6px 0 0 18px;font-size:12px;color:#374151;">';
            fc.prechecks.forEach(function(pq) {{ html += '<li>' + esc(t(pq.q)) + '</li>'; }});
            html += '</ul>';
          }}
          if (fc.fallback_spare_sku) html += '<div style="font-size:12px;color:#2563EB;margin-top:6px;">关联补发配件 SKU：' + esc(fc.fallback_spare_sku) + '</div>';
          html += '</div>';
        }});
        html += '</div>';

        html += '<div class="card"><h2 class="h2">配件清单 (' + (m.spares || []).length + ')</h2>';
        html += '<table><thead><tr><th>SKU</th><th>配件名称</th><th>成本</th></tr></thead><tbody>';
        (m.spares || []).forEach(function(sp) {{
          html += '<tr><td><code>' + esc(sp.sku) + '</code></td><td>' + esc(t(sp.name_i18n)) + '</td><td>' + esc(sp.part_cost) + '</td></tr>';
        }});
        html += '</tbody></table></div>';

        if (m.stickers) {{
          html += '<div class="card"><h2 class="h2">印刷贴纸源文件</h2><div class="stickers">';
          html += '<div><div class="meta" style="margin-bottom:6px;">50×30mm</div><img src="' + esc(m.stickers.svg_50x30) + '" /></div>';
          html += '<div><div class="meta" style="margin-bottom:6px;">60×40mm</div><img src="' + esc(m.stickers.svg_60x40) + '" /></div>';
          html += '</div></div>';
        }}
        contentEl.innerHTML = html;
      }}

      modelSel.addEventListener('change', function() {{ populateBatches(Number(modelSel.value)); }});
      batchSel.addEventListener('change', function() {{ render(Number(modelSel.value), Number(batchSel.value)); }});
      if (data.models.length) populateBatches(0);
    }})();
  </script>
</body>
</html>
"""


async def build_offline_backup_zip(
    db: AsyncSession,
    *,
    merchant_id: str,
) -> tuple[str, bytes, dict[str, Any]]:
    m_res = await db.execute(select(Merchant).where(Merchant.id == merchant_id))
    merchant = m_res.scalar_one()

    p_res = await db.execute(
        select(ProductModel).where(ProductModel.merchant_id == merchant_id).order_by(ProductModel.id.asc())
    )
    models = list(p_res.scalars().all())

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    asset_files: dict[str, Path] = {}
    exported_models: list[dict[str, Any]] = []
    sticker_svgs: dict[str, str] = {}

    for pm in models:
        cfg = copy.deepcopy(pm.config_json or {})
        short_code = str(cfg.get("short_code") or pm.id)

        rewritten_batches: list[dict[str, Any]] = []
        for batch in cfg.get("batches", []):
            content = batch.get("content") or {}
            rewritten_batches.append(
                {
                    "guide_id": batch.get("guide_id"),
                    "batch_code": batch.get("batch_code") or "STD",
                    "version_no": int(batch.get("version_no", 1)),
                    "batch_label_i18n": batch.get("batch_label_i18n") or {},
                    "batch_thumb_url": _collect_and_rewrite_assets(
                        batch.get("batch_thumb_url"), asset_files, merchant_id=merchant.id
                    ),
                    "content": _collect_and_rewrite_assets(
                        content, asset_files, merchant_id=merchant.id
                    ),
                }
            )

        for size in ("50x30", "60x40"):
            svg_rel = f"stickers/sticker-{short_code}-{size}.svg"
            sticker_svgs[svg_rel] = render_model_sticker_svg(pm, merchant, size_preset=size)

        exported_batches_v1: dict[str, Any] | None = None
        if getattr(pm, "read_mode", "legacy") == "v1" or pm.state_event_id:
            from app.services.official_state_svc import (
                VALID_CHANNELS,
                evaluate_snapshot_live_validity,
                parse_audience_key,
                sanitize_public_item,
            )

            pub_row = (
                await db.execute(
                    select(Publication).where(
                        Publication.merchant_id == merchant.id,
                        Publication.product_id == pm.id,
                        Publication.event_id == pm.state_event_id,
                    )
                )
            ).scalar_one_or_none() if pm.state_event_id else None
            if pub_row is not None and pub_row.action == "publish" and pub_row.snapshot_id:
                snap_row = (
                    await db.execute(
                        select(ReleaseSnapshot).where(
                            ReleaseSnapshot.merchant_id == merchant.id,
                            ReleaseSnapshot.product_id == pm.id,
                            ReleaseSnapshot.snapshot_id == pub_row.snapshot_id,
                        )
                    )
                ).scalar_one_or_none()
                if snap_row is not None:
                    validity = await evaluate_snapshot_live_validity(
                        db, merchant=merchant, pm=pm, snap=snap_row, require_all_members_valid=False
                    )
                    if not validity.whole_product_blocked:
                        clean_slices: dict[str, Any] = {}
                        for aud, sl in sorted((snap_row.public_bundle or {}).items()):
                            if not isinstance(sl, dict):
                                continue
                            local = validity.for_audience(aud)
                            if local.whole_product_blocked:
                                continue
                            parsed = parse_audience_key(aud)
                            eff_ch = parsed["channel"] if parsed["channel"] in VALID_CHANNELS else "STANDARD_DIRECT"
                            raw_items = sl.get("items") or {}
                            c_items: dict[str, Any] = {}
                            c_tasks: list[dict[str, Any]] = []
                            for iid, raw_it in raw_items.items():
                                if not isinstance(raw_it, dict) or iid not in local.valid_item_ids:
                                    continue
                                ik = str(raw_it.get("item_kind") or "")
                                c_pl = sanitize_public_item(
                                    ik,
                                    raw_it.get("payload") or {},
                                    model_id=pm.id,
                                    channel=eff_ch,
                                    item_id=iid,
                                    authorized_media_ids=local.authorized_media_ids,
                                )
                                if ik == "media" and not c_pl:
                                    continue
                                clean_it = {"item_id": iid, "item_kind": ik, "rev": int(raw_it.get("rev") or 1), "payload": c_pl}
                                c_items[iid] = clean_it
                                if ik == "task":
                                    c_tasks.append(clean_it)
                            clean_slices[aud] = {"channel": eff_ch, "tasks": c_tasks, "items": c_items}
                        exported_batches_v1 = {
                            "event_id": pub_row.event_id,
                            "release_no": int(pub_row.release_no) if pub_row.release_no is not None else None,
                            "slices": clean_slices,
                        }

        exported_models.append(
            {
                "id": pm.id,
                "short_code": short_code,
                "model_code": pm.code,
                "product_name": cfg.get("product_name") or {"zh": pm.code},
                "unit_return_loss": float(cfg.get("unit_return_loss", merchant.unit_save_cost)),
                "channel_compliance_profile": cfg.get("channel_compliance_profile", "STANDARD_DIRECT"),
                "spares": cfg.get("spares") or [],
                "emergency_contact": cfg.get("emergency_contact") or {},
                "batches": rewritten_batches,
                "published_v1": exported_batches_v1,
                "stickers": {
                    "svg_50x30": f"./stickers/sticker-{short_code}-50x30.svg",
                    "svg_60x40": f"./stickers/sticker-{short_code}-60x40.svg",
                },
            }
        )

    data_payload: dict[str, Any] = {
        "exported_at": now_iso,
        "merchant_id": merchant.id,
        "merchant_name": merchant.name,
        "currency": merchant.currency,
        "models": exported_models,
    }

    buf = BytesIO()
    with ZipFile(buf, "w", compression=ZIP_DEFLATED) as zf:
        zf.writestr("index.html", _build_offline_viewer_html(merchant.name, data_payload))
        zf.writestr("data.json", json.dumps(data_payload, ensure_ascii=False, indent=2))
        zf.writestr("manifest.json", json.dumps(data_payload, ensure_ascii=False, indent=2))

        for arc_name, disk_path in sorted(asset_files.items()):
            zf.write(disk_path, arcname=arc_name)

        for svg_rel, svg_text in sticker_svgs.items():
            zf.writestr(svg_rel, svg_text)

    raw_zip = buf.getvalue()
    filename = f"akkk-offline-backup-{merchant.id}.zip"
    (BACKUPS_DIR / filename).write_bytes(raw_zip)

    meta = {
        "generated_at": now_iso,
        "filename": filename,
        "size_bytes": len(raw_zip),
        "models_count": len(models),
        "assets_count": len(asset_files),
    }

    deploy_cfg = copy.deepcopy(merchant.deploy_config_json or {})
    deploy_cfg["last_backup"] = meta
    merchant.deploy_config_json = deploy_cfg
    await db.commit()

    return filename, raw_zip, meta
