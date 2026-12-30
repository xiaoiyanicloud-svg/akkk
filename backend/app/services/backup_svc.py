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

from app.core.config import BACKUPS_DIR, GENERATED_CDN_DIR
from app.models.db_models import Merchant, ProductModel
from app.services.offline_content import offline_model
from app.services.sticker_svc import render_model_sticker_svg


def _collect_and_rewrite_assets(
    value: Any,
    asset_files: dict[str, Path],
    *,
    merchant_id: str,
) -> Any:
    """只打包公共演示目录或本企业目录内、允许离线浏览的媒体。"""
    if isinstance(value, dict):
        return {k: _collect_and_rewrite_assets(v, asset_files, merchant_id=merchant_id) for k, v in value.items()}
    if isinstance(value, list):
        return [_collect_and_rewrite_assets(item, asset_files, merchant_id=merchant_id) for item in value]
    if isinstance(value, str):
        raw = value.strip()
        if raw.startswith("/cdn/"):
            rel = raw.removeprefix("/cdn/").lstrip("/\\")
            if not rel or ".." in Path(rel).parts:
                return ""
            cdn_root = GENERATED_CDN_DIR.resolve()
            disk_path = (cdn_root / rel).resolve()
            if (not disk_path.is_relative_to(cdn_root) or not disk_path.is_file()
                    or disk_path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp", ".mp4", ".webm", ".mov"}):
                return ""
            rel_posix = disk_path.relative_to(cdn_root).as_posix()
            # Enforce merchant directory isolation: shared root demo assets (*.webp) or own merchant/<id>/...
            if "/" in rel_posix and not rel_posix.startswith(f"merchant/{merchant_id}/"):
                return ""
            safe_name = f"cdn_{rel_posix.replace('/', '_')}"
            arc_name = f"assets/{safe_name}"
            asset_files[arc_name] = disk_path
            return f"./{arc_name}"
        elif raw.startswith("/uploads/"):
            # 买家举证和客服附件不属于公开的商家指南。
            return ""
    return value


def _build_offline_viewer_html(merchant_name: str, data_payload: dict[str, Any]) -> str:
    safe_json = (json.dumps(data_payload, ensure_ascii=False).replace("<", "\\u003c")
                 .replace(">", "\\u003e").replace("&", "\\u0026").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))
    title = escape(f"{merchant_name} · 离线售后说明书与排障手册")
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; script-src-attr 'none'; style-src 'unsafe-inline'; img-src 'self' file:; connect-src 'none'; base-uri 'none'; form-action 'none'" />
  <title>{title}</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif; background: #F5F6F8; color: #111827; line-height: 1.55; }}
    body, select {{ overflow-wrap:anywhere; }}
    .bar > *, .controls, select {{ min-width:0; max-width:100%; }}
    .guide {{ break-inside:avoid; }}
    .guide strong {{ display:block; margin:4px 0; }}
    .guide p {{ margin:6px 0; }}
    .result {{ border-left:3px solid #2563eb; background:#F5F6F8; padding:8px 12px; }}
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
    .stickers {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(240px, 100%), 1fr)); gap: 12px; }}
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
        <select aria-label="选择机型" id="model-select"></select>
        <select aria-label="选择适用范围或旧版批次" id="batch-select"></select>
      </div>
    </div>
    <div class="card">本机参考副本 · 内容固定在导出时点。后续停发、换版、撤权无法收回旧文件，请及时替换。实际操作前，请联网扫描机身码核对当前版本、机型和安全条件。</div>
    <div id="content" aria-live="polite"></div>
  </div>
  <script>
    window.__AKKK_OFFLINE_DATA__ = {safe_json};
    (function () {{
      var data = window.__AKKK_OFFLINE_DATA__;
      var modelSel = document.getElementById('model-select');
      var batchSel = document.getElementById('batch-select');
      var contentEl = document.getElementById('content');
      var metaEl = document.getElementById('meta-line');
      metaEl.textContent = '导出于 ' + data.exported_at + ' · ' + data.models.length + ' 款机型';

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
        var versions = m.published_v1 && m.published_v1.slices;
        var choices = versions ? Object.keys(versions) : (m.batches || []);
        batchSel.hidden = !choices.length;
        choices.forEach(function(b, bi) {{
          var opt = document.createElement('option');
          opt.value = bi;
          opt.textContent = versions ? scopeName(versions[b]) : b.batch_code + ' · ' + t(b.batch_label_i18n);
          batchSel.appendChild(opt);
        }});
        render(mIdx, 0);
      }}

      function scopeName(s) {{
        var channel = s.channel === 'AMAZON_PURE_SUPPORT' ? '亚马逊站内' : '直销';
        var dims = [['款式',s.variant],['包装',s.pack],['规格',s.spec]]
          .filter(function(r) {{ return r[1] && r[1] !== 'default'; }})
          .map(function(r) {{ return r[0]+' '+r[1]; }});
        return [channel, s.lang, dims.join(' · ') || '整机通用'].join(' · ');
      }}
      function contact(c, channel) {{
        var note = channel === 'AMAZON_PURE_SUPPORT' ? '请通过亚马逊原订单消息联系店铺。' :
          [c.phone,c.email,c.service_hours,c.note].filter(Boolean).join(' · ') || '请通过原购买平台联系店铺。';
        return '<div class="card"><strong>需要人工核对</strong><p>' + esc(note) + '</p>补件、费用、适配与售后资格须联网核实。</div>';
      }}
      function official(m, index) {{
        var v = m.published_v1, key = Object.keys(v.slices)[index], s = v.slices[key];
        if (!s) return '<div class="card">该范围没有可提供的正式内容。</div>';
        var names = {{manual:'产品说明书',install:'安装指南',use:'日常操作与保养',fault:'故障排查'}};
        var targets = (s.directory && s.directory.targets || []).slice();
        var html = '<div class="card"><h2 class="h2">'+esc(m.model_code)+' · 第 '+esc(v.release_no)+' 版</h2>'
          +esc(scopeName(s))+'<p class="meta">发布回执 '+esc(v.event_id)+'</p>';
        if (s.requires_online_media) html += '<p class="tip">整机图与步骤配图需要联网核实权限。无法确认图中位置时请停止操作。</p>';
        if (s.requires_online_lookup) html += '<p>适配查询需要联网确认具体面板和完整标识。</p>';
        html += '</div>';
        var cautions=Object.values(s.items||{{}}).filter(function(it) {{ return it.item_kind==='safety'; }});
        (s.tasks||[]).forEach(function(task) {{
          var pl=task.payload||{{}};
          var steps=(pl.step_ids||[]).map(function(id) {{
            var it=s.items[id]; return it && it.item_kind==='step' ? it.payload : null;
          }}).filter(Boolean);
          var restricted=cautions.length || (pl.safety_ids||[]).length || pl.required_safety_ack ||
            pl.maintenance_mode==='professional' || (pl.prerequisites||[]).length ||
            steps.some(function(st) {{ return st.mandatory_visual || st.photo_check || (st.safety_ids||[]).length; }});
          if (restricted || !steps.length || steps.length !== pl.step_ids.length) {{
            html += '<article class="card"><h2 class="h2">'+esc(t(pl.title))+'</h2><p class="tip">本项需核实安全要求、图片或适用条件。请联网查看完整任务，暂勿操作。</p></article>';
          }} else targets.push({{
            title:t(pl.title), summary:t(pl.summary), steps:steps, rev:task.rev, source:'公开任务'
          }});
        }});
        targets.forEach(function(g) {{
          html += '<article class="card guide"><div class="meta">'+esc(names[g.category]||'正式任务')+' · 第 '+esc(g.rev)+' 稿 · '+esc(g.source)+'</div>';
          html += '<h2 class="h2">'+esc(t(g.title))+'</h2>';
          if(g.kind==='professional') html += '<strong>仅由专业人员处理，请联系店铺核实。</strong>';
          if(g.prerequisite) html += '<p class="tip">'+esc(g.prerequisite)+'</p>';
          var guidance=g.guidance||{{}};
          if(guidance.preparation) html += '<p>准备物品　'+esc(guidance.preparation.join('、'))+'</p>';
          if(guidance.stop_condition) html += '<p class="tip">遇到以下情况请停止　'+esc(guidance.stop_condition)+'</p>';
          if(g.summary && !(g.steps||[]).length) html += '<p>'+esc(t(g.summary))+'</p>';
          (g.steps||[]).forEach(function(st,i) {{
            var line=t(st.instruction), name=t(st.title);
            html += '<div class="step"><strong>'+ (i+1) +'. '+esc(name && name!==t(g.title)?name:line)+'</strong>';
            if(line && name && name!==line && name!==t(g.title)) html += '<p>'+esc(line)+'</p>';
            if(st.pitfall_tip || st.tip) html += '<p class="tip">'+esc(t(st.pitfall_tip||st.tip))+'</p>';
            if(st.location) html += '<p>位置　'+esc(st.location)+'</p>';
            if(st.expected_result) html += '<p class="result">核对结果　'+esc(t(st.expected_result))+'</p>';
            if(st.help_question && st.help_text) html += '<p>'+esc(st.help_question)+'　'+esc(st.help_text)+'</p>';
            html += '</div>';
          }});
          if(g.failure) html += '<p>'+esc(g.failure)+'</p>';
          html += '</article>';
        }});
        if(!targets.length) html += '<div class="card">本范围没有完整的可离线查阅步骤，请联网核实。</div>';
        return html + contact(s.contact||{{}},s.channel);
      }}

      function render(mIdx, bIdx) {{
        var m = data.models[mIdx];
        var b = (m.batches || [])[bIdx] || {{}};
        var c = b.content || {{}};
        var html = '';
        if (m.published_v1) {{
          html += official(m, bIdx);
        }} else if (m.availability === 'legacy' && b.batch_code) {{
        html += '<div class="card">已确认旧版 · '+esc(b.batch_code)+' · 第 '+esc(b.version_no)+' 版</div>';
        if ((c.unboxing_items||[]).length) {{
          html += '<div class="card"><h2 class="h2">开箱清单</h2>';
          c.unboxing_items.forEach(function(it) {{
            html += '<div class="step">'+esc(t(it.name));
            if (typeof it.thumb_url==='string' && it.thumb_url.startsWith('./assets/')) html += '<img class="step-img" src="'+esc(it.thumb_url)+'" alt="" />';
            html += '</div>';
          }});
          html += '</div>';
        }}
        html += '<div class="card"><h2 class="h2">安装与保养步骤 (' + (c.steps || []).length + ')</h2>';
        (c.steps || []).forEach(function(st, idx) {{
          html += '<div class="step">';
          html += '<div class="step-title">' + (idx + 1) + '. ' + esc(t(st.title)) + '</div>';
          if ((st.apply_specs || []).length) {{
            var specs=st.apply_specs.map(function(key) {{
              var opt=(c.spec_options||[]).find(function(o) {{ return o.key===key; }});
              return opt ? t(opt.label) : key;
            }});
            html += '<p class="tip">仅适用于 '+esc(specs.join('、'))+'。无法确认规格请勿操作。</p>';
          }}
          html += '<div>' + esc(t(st.instruction)) + '</div>';
          if (typeof st.poster_url==='string' && st.poster_url.startsWith('./assets/')) html += '<img class="step-img" src="' + esc(st.poster_url) + '" alt="" />';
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
        html += '<table><thead><tr><th>SKU</th><th>配件名称</th></tr></thead><tbody>';
        (m.spares || []).forEach(function(sp) {{
          html += '<tr><td><code>' + esc(sp.sku) + '</code></td><td>' + esc(t(sp.name_i18n)) + '</td></tr>';
        }});
        html += '</tbody></table></div>';

        html += contact(m.emergency_contact||{{}},m.channel_compliance_profile);
        }} else {{
          html += '<div class="card">导出时没有可用的正式版，可能未发布、已停发或授权受限。请联系店铺核实。</div>';
        }}
        if (m.stickers) {{
          html += '<div class="card"><h2 class="h2">样贴版式参考</h2><p>仅供核对外观。批量印刷前请回工作台逐批完成实扫和复核。</p><div class="stickers">';
          html += '<div><div class="meta" style="margin-bottom:6px;">50×30mm</div><img src="' + esc(m.stickers.svg_50x30) + '" /></div>';
          html += '<div><div class="meta" style="margin-bottom:6px;">60×40mm</div><img src="' + esc(m.stickers.svg_60x40) + '" /></div>';
          html += '</div></div>';
        }}
        contentEl.innerHTML = html;
      }}

      modelSel.addEventListener('change', function() {{ populateBatches(Number(modelSel.value)); }});
      batchSel.addEventListener('change', function() {{ render(Number(modelSel.value), Number(batchSel.value)); }});
      if (data.models.length) populateBatches(0);
      else contentEl.textContent='还没有可供导出的机型。';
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
        row = await offline_model(db, merchant, pm)
        if row["batches"]:
            row["batches"] = _collect_and_rewrite_assets(row["batches"], asset_files, merchant_id=merchant.id)
        short_code = row["short_code"]
        if short_code:
            row["stickers"] = {}
            for size in ("50x30", "60x40"):
                svg_rel = f"stickers/sticker-{short_code}-{size}.svg"
                sticker_svgs[svg_rel] = render_model_sticker_svg(
                    pm, merchant, size_preset=size, entry_code=short_code, channel=row["channel_compliance_profile"])
                row["stickers"]["svg_" + size] = "./" + svg_rel
        exported_models.append(row)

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
        "inventory": [{
            "product_id": row["id"], "availability": row["availability"],
            "event_id": (row["published_v1"] or {}).get("event_id"),
            "release_no": (row["published_v1"] or {}).get("release_no"),
            "slices": [{"channel": s["channel"], "lang": s["lang"], "variant": s["variant"],
                        "pack": s["pack"], "spec": s["spec"],
                        "count": len(s["directory"].get("targets") or []) + len(s["tasks"]),
                        "requires_online_media": s["requires_online_media"],
                        "requires_online_lookup": s["requires_online_lookup"]}
                       for s in (row["published_v1"] or {}).get("slices", {}).values()],
            "batches": [{"code": b["batch_code"], "version": b["version_no"],
                         "steps": len(b["content"].get("steps") or []),
                         "faults": len(b["content"].get("fault_cards") or [])} for b in row["batches"]],
        } for row in exported_models],
    }

    deploy_cfg = copy.deepcopy(merchant.deploy_config_json or {})
    deploy_cfg["last_backup"] = meta
    merchant.deploy_config_json = deploy_cfg
    await db.commit()

    return filename, raw_zip, meta
