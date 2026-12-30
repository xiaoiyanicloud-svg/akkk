"""旧版公开批次与渠道口径。供 H5、旧版预览和本机导出共用。"""
from __future__ import annotations

import copy
import hashlib
import json
from fastapi import HTTPException
from typing import Any

from app.models.db_models import Merchant
from app.services.public_copy import outside_contact, promises_free
from app.services.legacy_media import check_media
from app.services.official_state_svc import _is_batch_published


def _effective_compliance(config: dict[str, Any], merchant: Merchant) -> str:
    explicit = config.get("channel_compliance_profile")
    if explicit in ("AMAZON_PURE_SUPPORT", "STANDARD_DIRECT"):
        return str(explicit)
    return "AMAZON_PURE_SUPPORT" if merchant.cross_border_mode else "STANDARD_DIRECT"


def checked_commitments(config, merchant, *, strict=False):
    """逐条核对，多语言任一版本不合适就不展示整条。空草稿行不构成服务承诺。"""
    options = config.get("compliance_options") or (merchant.deploy_config_json or {}).get("compliance_options") or {}
    policy = options.get("show_no_return_notice") is not False and any(
        isinstance(sp, dict) and sp.get("allow_free_claim") is True and str(sp.get("sku") or "").strip()
        for sp in config.get("spares") or [])
    limited = _effective_compliance(config, merchant) == "AMAZON_PURE_SUPPORT" or options.get("hide_external_links")
    approved = []
    for i, row in enumerate(config.get("service_commitments") or [], start=1):
        if not isinstance(row, dict):
            continue
        fields = {k: {lang: value.strip() for lang, value in (row.get(k) or {}).items()
                      if lang in ("zh", "en", "de") and isinstance(value, str) and value.strip()}
                  if isinstance(row.get(k), dict) else {} for k in ("title", "desc")}
        texts = [t for item in fields.values() for t in item.values()]
        if not texts:
            continue
        issue = ""
        if not policy and any(map(promises_free, texts)):
            issue = "没有有效的免费补件政策，请移除免费承诺并核对本款售后条件"
        if limited and any(map(outside_contact, texts)):
            issue = "当前渠道只提供站内支持，请移除站外联系与链接"
        if issue:
            if strict:
                raise HTTPException(422, f"服务保障第 {i} 条 · {issue}")
            continue
        approved.append(fields)
    return approved


def _sanitize_cross_border_config(
    config: dict[str, Any],
    merchant: Merchant,
    *,
    preview: bool = False,
) -> dict[str, Any]:
    out = copy.deepcopy(config)
    compliance = _effective_compliance(out, merchant)
    out["channel_compliance_profile"] = compliance

    deploy_cfg = merchant.deploy_config_json or {}
    comp_opts = out.get("compliance_options") or deploy_cfg.get("compliance_options") or {}
    hide_links = compliance == "AMAZON_PURE_SUPPORT" or bool(comp_opts.get("hide_external_links"))
    force_multilang = bool(comp_opts.get("force_multilang", compliance == "AMAZON_PURE_SUPPORT"))
    show_no_return = bool(comp_opts.get("show_no_return_notice", True))
    out["compliance_options"] = {
        "hide_external_links": hide_links,
        "force_multilang": force_multilang,
        "show_no_return_notice": show_no_return,
    }

    if preview and isinstance(out.get("draft_commercials"), dict):
        dc = out["draft_commercials"]
        for key in ("spares", "emergency_contact", "service_commitments", "safety_notice_preset", "safety_notice_custom"):
            if key in dc and dc[key] is not None:
                out[key] = copy.deepcopy(dc[key])
    out.pop("draft_commercials", None)
    if not preview:
        out.pop("unit_return_loss", None)
        out.pop("loss_confirmed_by", None)
        out.pop("content_confirmed_at", None)
        out.pop("content_confirmed_by", None)
        for part in out.get("spares") or []:
            if isinstance(part, dict):
                part.pop("part_cost", None)
                part.pop("spare_part_cost", None)

    raw_batches = out.get("batches", [])
    cleaned_batches: list[dict[str, Any]] = []
    for batch in raw_batches:
        if not preview and not _is_batch_published(batch):
            continue
        if preview:
            if isinstance(batch.get("draft_meta"), dict):
                dm = batch["draft_meta"]
                if dm.get("batch_code"):
                    batch["batch_code"] = dm["batch_code"]
                if dm.get("batch_label_i18n"):
                    batch["batch_label_i18n"] = dm["batch_label_i18n"]
                if "batch_thumb_url" in dm and dm["batch_thumb_url"] is not None:
                    batch["batch_thumb_url"] = dm["batch_thumb_url"]
            if batch.get("draft_content"):
                batch["content"] = batch["draft_content"]
        batch.pop("draft_content", None)
        batch.pop("draft_meta", None)
        batch.pop("draft_version_no", None)
        if not preview:
            for key in ("has_unpublished_draft", "content_confirmed_by", "confirmed_review"):
                batch.pop(key, None)
        content = batch.get("content") or {}
        if force_multilang:
            langs = list(content.get("supported_langs") or ["zh", "en"])
            for lc in ("zh", "en", "de"):
                if lc not in langs:
                    langs.append(lc)
            content["supported_langs"] = langs
            batch["content"] = content
        if compliance == "AMAZON_PURE_SUPPORT" or hide_links:
            for step in content.get("steps", []):
                step["consumable_reorder"] = None
        cleaned_batches.append(batch)
    out["batches"] = cleaned_batches
    check_media(out, cleaned_batches, merchant.id, compliance == "AMAZON_PURE_SUPPORT", strict=False)

    from app.services.support_contact import safe_contact

    if hide_links:
        for sp in out.get("spares", []):
            sp["reorder_url"] = None
    out["service_commitments"] = checked_commitments(out, merchant)
    if not preview:
        out["emergency_contact"] = safe_contact(out.get("emergency_contact"), compliance)
    if compliance == "AMAZON_PURE_SUPPORT":
        out["emergency_contact"] = {}
    elif hide_links and isinstance(out.get("emergency_contact"), dict):
        out["emergency_contact"].pop("wechat", None)
    if not preview:
        for batch in cleaned_batches:
            # 只取已经公开的事实。私下存稿不影响正在使用的批次，更换任一共用支持规则要重新读取。
            basis = {
                "batch": {k: batch.get(k) for k in ("guide_id", "batch_code", "version_no",
                          "content_confirmed_at", "content")},
                "common": {k: out.get(k) for k in ("spares", "safety_notice_preset", "safety_notice_custom",
                           "service_commitments", "channel_compliance_profile", "compliance_options")},
            }
            raw = json.dumps(basis, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            batch["result_ref"] = hashlib.sha256(raw.encode()).hexdigest()
    return out


def verify_legacy_result(config, merchant, req) -> str | None:
    """旧版正式结果必须与本批次及场景匹配。过渡期只兼容从未按新授权流程确认的旧机型。"""
    ref = (req.task_ref or "").strip()
    if not ref:
        if any(b.get("confirmed_review") for b in config.get("batches", []) if _is_batch_published(b)):
            raise HTTPException(409, "请重新扫码核对已授权的批次")
        return None
    visible = _sanitize_cross_border_config(config, merchant)
    batch = next((b for b in visible["batches"] if b["result_ref"] == ref), None)
    if not batch:
        raise HTTPException(409, "批次或已授权内容已变化，请重新扫码核对")
    if not (req.client_event_id or "").strip() or req.result_basis != "user_explicit_confirmed":
        raise HTTPException(422, "请实际核对结果后再确认")
    content = batch.get("content") or {}
    spec = (req.spec or "").strip()
    options = {s.get("key") for s in content.get("spec_options") or [] if s.get("key")}
    if (options or spec) and spec not in options:
        raise HTTPException(409, "请重新核对当前规格")
    fault = (req.fault_id or "").strip()
    scene = "unboxing_install" if req.event_type == "INSTALL_DONE" else "fault_diagnosis"
    steps = [step for step in content.get("steps") or []
             if step.get("scene") == scene and (not step.get("apply_specs") or spec in step["apply_specs"])]
    if req.event_type == "INSTALL_DONE":
        ok = steps and not fault
    elif fault:
        ok = any(card.get("fault_id") == fault for card in content.get("fault_cards") or []) or any(
            step.get("linked_fault_id") == fault for step in steps)
    else:
        ok = steps
    if not ok:
        raise HTTPException(422, "当前批次没有该操作或故障，不能记录完成")
    return spec or None
