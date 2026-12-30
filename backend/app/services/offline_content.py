"""把当前允许公开的内容投影为离线文字。原件、凭据、内部成本和需实时授权的媒体不进入副本。"""
from __future__ import annotations

import re
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select

from app.models.db_models import ProductEntry
from app.services import official_state_svc as official
from app.services.legacy_public import _sanitize_cross_border_config
from app.services.source_inbox_svc import normalize_token
from app.services.support_contact import safe_contact


def _text_only(value):
    if isinstance(value, dict):
        return {key: _text_only(child) for key, child in value.items()
                if not key.endswith(("_url", "_uri", "_token")) and key not in {
                    "url", "uri", "href", "entry_code", "media_manifest", "routing_bundle", "wechat",
                    "warehouse_cost", "unit_return_loss", "part_cost", "spare_part_cost",
                }}
    if isinstance(value, list):
        return [_text_only(child) for child in value]
    if isinstance(value, str) and value.strip().startswith(("/api/", "/cdn/", "/uploads/", "blob:", "data:")):
        return ""
    return value


def _slice(bundle):
    channel = bundle["locked_channel"]
    directory = bundle.get("directory") or {}
    projected = _text_only(directory)
    guide_ids = {target["item_id"] for target in directory.get("targets", [])}
    tasks = [t for t in bundle["tasks"] if t["item_id"] not in guide_ids and
             t.get("payload", {}).get("guide_kind") != "root"]
    # 已有一套公开投影。不得从快照原始 items 重新拼接已隐藏的适配底稿。
    step_ids = {iid for task in tasks for iid in task.get("payload", {}).get("step_ids") or []}
    items = {iid: item for iid, item in bundle["items"].items()
             if (iid in step_ids and item.get("item_kind") == "step") or (tasks and item.get("item_kind") == "safety")}
    has_media = bool(directory.get("device_url") or any(it.get("item_kind") == "media"
                                                      for it in bundle["items"].values()))
    contact = safe_contact(bundle.get("support_contact"), channel)
    return {
        "channel": channel, "lang": bundle["lang"], "variant": bundle["variant"],
        "pack": bundle["pack"], "spec": bundle["spec"],
        "directory": projected, "tasks": _text_only(tasks), "items": _text_only(items),
        "contact": contact, "requires_online_media": has_media,
        "requires_online_lookup": bool(bundle.get("lookup")),
    }


async def _published(db, pm, state, entries):
    from app.services.release_svc import read_public_published_bundle

    slices = {}
    for audience in sorted(state.snapshot.public_bundle):
        parts = official.parse_audience_key(audience)
        if parts["channel"] not in official.VALID_CHANNELS:
            continue
        entry = next((e for e in entries if e.channel_limit == parts["channel"]), None)
        if not entry:
            entry = next((e for e in entries if not e.channel_limit), None)
        if not entry:
            continue
        try:
            bundle = await read_public_published_bundle(
                db, token_or_id=pm.id, entry_code=entry.token_key, target="lookup",
                requested_audience_key=audience, requested_lang=parts["lang"],
                requested_variant=parts["variant"], requested_pack=parts["pack"], requested_spec=parts["spec"])
        except HTTPException as exc:
            if exc.status_code not in {403, 404, 409, 410, 422, 423}:
                raise
            continue
        if (bundle["product_id"] != pm.id or bundle["event_id"] != state.publication.event_id
                or bundle["audience_key"] != audience or not bundle["scope_matched"]
                or bundle["needs_scope_selection"] or bundle["locked_channel"] != parts["channel"]):
            continue
        data = _slice(bundle)
        if data["directory"].get("targets") or data["tasks"] or data["requires_online_lookup"]:
            slices[audience] = data
    if not slices:
        return None
    return {"event_id": state.publication.event_id, "release_no": state.publication.release_no, "slices": slices}


# 仅允许离线阅读器实际展示的旧字段。嵌套扩展字段不会自动进入归档。
_LEGACY_FIELDS = frozenset({
    "zh", "en", "de", "guide_id", "batch_code", "version_no", "batch_label_i18n", "batch_thumb_url",
    "content", "steps", "unboxing_items", "thumb_url", "name", "qty", "title", "instruction",
    "scene", "apply_specs", "spec_options", "key", "label", "poster_url", "pitfall_tip", "quick_faqs", "q", "a", "fault_cards", "error_code",
    "symptom_title", "symptom_desc", "prechecks", "fallback_spare_sku", "sku", "name_i18n",
})


def _legacy_copy(value, channel):
    # 旧版仅带已授权的买家字段。图片路径再由导出端按当前租户和 CDN 根目录验证。
    if isinstance(value, dict):
        return {k: _legacy_copy(v, channel) for k, v in value.items()
                if k in _LEGACY_FIELDS}
    if isinstance(value, list):
        return [_legacy_copy(item, channel) for item in value]
    if isinstance(value, str):
        if value.strip().lower().startswith(("/api/", "/uploads/", "blob:", "data:", "http:", "https:", "//")):
            return ""
        if channel == "AMAZON_PURE_SUPPORT":
            return official.sanitize_amazon_text(value)
    return value


async def offline_model(db, merchant, pm) -> dict[str, Any]:
    cfg = pm.config_json or {}
    short = normalize_token(str(cfg.get("short_code") or pm.id))
    channel = official._default_channel_for_model(pm, merchant)
    row = dict(id=pm.id, model_code=pm.code, product_name={}, short_code="", batches=[], spares=[],
               emergency_contact={}, channel_compliance_profile=channel, published_v1=None, stickers=None,
               availability="unavailable")
    entries = list((await db.scalars(select(ProductEntry).where(
        ProductEntry.merchant_id == merchant.id, ProductEntry.product_id == pm.id,
        ProductEntry.status == "active").order_by(ProductEntry.token_key))).all())
    if not entries:
        return row
    entries.sort(key=lambda e: e.token_key != short)
    try:
        state = await official.resolve_official_product_state(db, model_id_or_code=pm.id, entry_code=entries[0].token_key)
    except HTTPException as exc:
        if exc.status_code in {403, 404, 409, 410, 422, 423}:
            return row
        raise
    if not state.model or state.model.id != pm.id or state.model.merchant_id != merchant.id:
        return row
    if state.status == "v1_published" and state.snapshot and state.publication:
        published = await _published(db, pm, state, entries)
        if not published:
            return row
        row.update(availability="published", published_v1=published)
    elif state.status == "legacy_published" and state.read_mode == "legacy":
        clean = _sanitize_cross_border_config(cfg, merchant, preview=False)
        for batch in clean["batches"]:
            row["batches"].append(_legacy_copy({
                "guide_id": batch.get("guide_id"), "batch_code": batch.get("batch_code") or "STD",
                "version_no": batch.get("version_no", 1), "batch_label_i18n": batch.get("batch_label_i18n") or {},
                "batch_thumb_url": batch.get("batch_thumb_url"), "content": batch.get("content") or {},
            }, channel))
        if not row["batches"]:
            return row
        row.update(availability="legacy", emergency_contact=safe_contact(clean.get("emergency_contact"), channel),
                   spares=[_legacy_copy({"sku": p.get("sku"), "name_i18n": p.get("name_i18n")}, channel)
                           for p in clean.get("spares") or [] if isinstance(p, dict)])
    else:
        return row
    row["product_name"] = _legacy_copy(cfg.get("product_name") or {"zh": pm.code}, channel)
    if (entries[0].token_key == short and re.fullmatch(r"[A-Za-z0-9_-]{1,96}", short)
            and (entries[0].channel_limit or channel) == channel and
            (not row["published_v1"] or any(s["channel"] == channel for s in row["published_v1"]["slices"].values()))):
        row["short_code"] = short
    return row
