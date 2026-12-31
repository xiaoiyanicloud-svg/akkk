"""Unified authoritative official-state, scope isolation, public whitelist & live validity engine."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
import re
from typing import Any

from fastapi import HTTPException
from sqlalchemy import and_, or_, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import load_only

from app.models.db_models import (
    EvidenceLink,
    ItemRevision,
    Merchant,
    ProductEntry,
    ProductModel,
    ProfileItem,
    Publication,
    ReleaseMember,
    ReleaseSnapshot,
    ReviewDecision,
    RevisionRef,
    SourceBinding,
    SourceVersion,
)
from app.services.knowledge_studio_svc import DEFAULT_REQUIRED_DUTIES
from app.services.source_inbox_svc import normalize_token
from app.services import guide_directory as guides, guide_manifest

VALID_CHANNELS = frozenset({"STANDARD_DIRECT", "AMAZON_PURE_SUPPORT"})
VALID_LANGS = frozenset({"zh", "en", "de"})

AMAZON_FORBIDDEN_WORDS = re.compile(
    r"(好评|五星|返现|红包|礼品卡|coupon|cashback|gift\s*card|5[\s-]*star|free\s*gift)",
    re.I,
)
_URL_RE = re.compile(r"https?://[^\s'\"<>]+", re.I)

# Strict per-item_kind public field whitelist. Any unlisted key is dropped recursively.
PUBLIC_FIELD_WHITELIST: dict[str, frozenset[str]] = {
    "identity": frozenset({
        "model_name", "brand_name", "model_code", "variant_label", "visual_cue",
        "summary", "supported_langs", "product_photo_url", "variant_options",
        "title", "name", "feature", "media_ids",
    }),
    "variant": frozenset({
        "variant_key", "label", "title", "name", "feature", "visual_cue",
        "summary", "photo_url", "media_ids",
    }),
    "scope": frozenset({
        "label", "title", "summary", "channel", "locale", "variant", "pack", "region",
    }),
    "safety": frozenset({
        "title", "severity", "warning_text", "summary", "instruction", "do_not",
        "must_do", "hazard_tags", "applies_to_tasks", "mandatory", "scope", "media_ids",
    }),
    "task": frozenset({
        "title", "goal", "summary", "scene", "task_type", "estimated_minutes",
        "prerequisites", "tools_needed", "step_ids", "safety_ids", "box_items",
        "result_checks", "failure_exits", "handoff_hint", "check_criteria",
        "required_safety_ack", "media_ids", "maintenance_mode", "compatible_part", "compatibility_cue",
    }),
    "step": frozenset({
        "title", "instruction", "summary", "order", "tip", "pitfall_tip",
        "expected_result", "check_question", "media_ids", "safety_ids",
        "duration_sec", "action_type", "photo_check", "mandatory_visual", "success_check",
    }),
    "block": frozenset({
        "title", "content", "summary", "instruction", "order", "media_ids",
    }),
    "pack_line": frozenset({
        "name", "qty", "unit", "spec", "visual_hint", "media_ids", "part_ref",
    }),
    "box_item": frozenset({
        "name", "qty", "unit", "spec", "visual_hint", "media_ids", "part_ref",
    }),
    "fault": frozenset({
        "error_code", "led_pattern", "symptom_title", "symptom_desc",
        "possible_causes", "quick_checks", "target_task_id", "handoff_hint",
        "title", "summary", "media_ids",
    }),
    "service": frozenset({
        "support_channel", "support_hours", "contact_hint", "handoff_template",
        "policy_summary", "free_claim_allowed", "covered_part_refs", "claim_notice",
        "return_channel_guide", "channel", "title", "message", "summary",
        "collect_fields", "valid_until",
    }),
    "exit": frozenset({
        "title", "message", "support_channel", "contact_hint", "handoff_template",
        "collect_fields", "channel",
    }),
    "handoff": frozenset({
        "title", "message", "support_channel", "contact_hint", "handoff_template",
        "collect_fields", "channel",
    }),
    "media": frozenset({
        "title", "caption", "alt", "media_type", "public_url", "mime",
    }),
    "part": frozenset({
        "name", "part_ref", "spec", "cycle_note", "allow_free_claim", "media_ids", "summary",
    }),
    "spare": frozenset({
        "name", "part_ref", "spec", "cycle_note", "allow_free_claim", "media_ids", "summary",
    }),
    "claim_rule": frozenset({
        "title", "policy_summary", "free_claim_allowed", "covered_part_refs",
        "claim_notice", "return_channel_guide", "valid_until",
    }),
    "feature": frozenset({"title", "label", "summary", "description"}),
    "spec": frozenset({"label", "name", "value", "unit", "summary"}),
    "manual": frozenset({"title", "summary", "content", "order", "media_ids"}),
    "navigation": frozenset({"label", "entry_prompt", "target_task_id", "scene", "order"}),
    "presentation": frozenset({"title", "label", "summary", "order", "target_task_id", "media_ids"}),
    "translation": frozenset({"locale", "lang", "title", "label", "summary", "instruction", "message", "goal"}),
}

_NESTED_OBJECT_WHITELIST: dict[str, frozenset[str]] = {
    "variant_options": frozenset({"variant_key", "label", "feature", "visual_cue", "photo_url", "title"}),
    "photo_check": frozenset({"enabled", "difference_highlight", "physical_verify_tip", "pass_ref_media_id", "fail_ref_media_id"}),
    "box_items": frozenset({"name", "qty", "unit", "spec", "visual_hint", "media_ids", "part_ref"}),
    "result_checks": frozenset({"label", "key", "prompt", "outcome", "description"}),
    "failure_exits": frozenset({"target_id", "title", "message", "support_channel", "contact_hint"}),
    "quick_checks": frozenset({"label", "title", "instruction", "summary"}),
}

_FORBIDDEN_KEY_SUBSTRINGS = (
    "internal_", "private_", "secret", "password", "token", "storage_path",
    "blob_ref", "source_version", "binding_id", "grant_rev", "decision_id",
    "approver", "originator", "cost", "warehouse_code", "supplier",
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _parse_iso_dt(raw: Any) -> datetime | None:
    if isinstance(raw, datetime):
        return _ensure_aware(raw)
    if not isinstance(raw, str):
        return None
    s = raw.strip()
    if not s:
        return None
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        return _ensure_aware(dt)
    except ValueError:
        return None


def _is_batch_published(batch: dict[str, Any]) -> bool:
    return batch.get("is_active") is True and bool(str(batch.get("content_confirmed_at") or "").strip())


def _is_key_forbidden(key: str) -> bool:
    kl = key.strip().lower()
    if not kl or kl.startswith("_"):
        return True
    return any(sub in kl for sub in _FORBIDDEN_KEY_SUBSTRINGS)


def sanitize_amazon_text(text: str) -> str:
    cleaned = _URL_RE.sub("", text or "")
    cleaned = AMAZON_FORBIDDEN_WORDS.sub("", cleaned)
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def sanitize_public_value(val: Any, *, channel: str, key_hint: str = "") -> Any:
    if isinstance(val, str):
        if channel == "AMAZON_PURE_SUPPORT":
            return sanitize_amazon_text(val)
        return val
    if isinstance(val, (int, float, bool)) or val is None:
        return val
    if isinstance(val, list):
        out_list = []
        nested_allow = _NESTED_OBJECT_WHITELIST.get(key_hint)
        for elem in val:
            if isinstance(elem, dict):
                if nested_allow is not None:
                    clean_obj = {
                        k: sanitize_public_value(v, channel=channel, key_hint=k)
                        for k, v in elem.items()
                        if isinstance(k, str) and k in nested_allow and not _is_key_forbidden(k)
                    }
                    out_list.append(clean_obj)
                else:
                    # Drop unwhitelisted nested dict shapes except i18n maps {zh, en, de}
                    if elem and all(k in VALID_LANGS for k in elem.keys()):
                        out_list.append({
                            k: sanitize_public_value(v, channel=channel, key_hint=k)
                            for k, v in elem.items()
                            if isinstance(v, str)
                        })
            else:
                cleaned = sanitize_public_value(elem, channel=channel, key_hint=key_hint)
                if cleaned is not None:
                    out_list.append(cleaned)
        return out_list
    if isinstance(val, dict):
        nested_allow = _NESTED_OBJECT_WHITELIST.get(key_hint)
        if nested_allow is not None:
            return {
                k: sanitize_public_value(v, channel=channel, key_hint=k)
                for k, v in val.items()
                if isinstance(k, str) and k in nested_allow and not _is_key_forbidden(k)
            }
        # Permit plain i18n dictionaries {"zh": "...", "en": "...", "de": "..."}
        if val and all(isinstance(k, str) and k in VALID_LANGS for k in val.keys()):
            return {
                k: sanitize_public_value(v, channel=channel, key_hint=k)
                for k, v in val.items()
                if isinstance(v, str)
            }
        return {}
    return None


def sanitize_public_item(
    item_kind: str,
    payload: dict[str, Any] | None,
    *,
    model_id: str,
    channel: str,
    item_id: str,
    authorized_media_ids: set[str] | None = None,
    for_trial: bool = False,
    snapshot_id: str | None = None,
    media_query_params: dict[str, str] | None = None,
    trial_audience_key: str | None = None,
) -> dict[str, Any]:
    allowed = PUBLIC_FIELD_WHITELIST.get(item_kind)
    if not allowed or not isinstance(payload, dict):
        return {}
    out: dict[str, Any] = {}
    for k, v in payload.items():
        if not isinstance(k, str) or _is_key_forbidden(k):
            continue
        if k not in allowed:
            continue
        if k == "public_url":
            continue  # Server always synthesizes controlled URL for media items.
        if k == "media_ids" and isinstance(v, list):
            if authorized_media_ids is not None:
                out[k] = [str(mid) for mid in v if isinstance(mid, str) and mid in authorized_media_ids]
            else:
                out[k] = [str(mid) for mid in v if isinstance(mid, str)]
            continue
        if k == "return_channel_guide" and channel == "AMAZON_PURE_SUPPORT" and isinstance(v, str):
            out[k] = sanitize_amazon_text(v)
            continue
        cleaned = sanitize_public_value(v, channel=channel, key_hint=k)
        if cleaned is not None:
            out[k] = cleaned

    if item_kind == "media":
        if authorized_media_ids is None or item_id in authorized_media_ids:
            from urllib.parse import urlencode

            if for_trial and snapshot_id:
                base = f"/api/v1/merchant/products/{model_id}/candidates/{snapshot_id}/media/{item_id}"
                qp = {"audience_key": trial_audience_key} if trial_audience_key else {}
            else:
                base = f"/api/h5/models/{model_id}/media/{item_id}"
                qp = {
                    k: str(v).strip()
                    for k, v in (media_query_params or {}).items()
                    if k in ("entry", "lang", "variant", "pack", "spec") and v and str(v).strip()
                }
            out["public_url"] = f"{base}?{urlencode(qp)}" if qp else base
        else:
            return {}
    return out


def parse_audience_key(aud: str) -> dict[str, str]:
    """Parse canonical 5D slice key: CHANNEL|lang|variant|pack|spec."""
    parts = [p.strip() for p in (aud or "").split("|")]
    raw_ch = parts[0] if len(parts) > 0 else ""
    raw_lang = (parts[1] if len(parts) > 1 else "").lower()
    raw_variant = parts[2] if len(parts) > 2 else "default"
    raw_pack = parts[3] if len(parts) > 3 else "default"
    raw_spec = parts[4] if len(parts) > 4 else "default"
    return {
        "raw": aud,
        "channel": raw_ch if raw_ch in VALID_CHANNELS else (raw_ch or "UNKNOWN"),
        "lang": raw_lang if raw_lang in VALID_LANGS else (raw_lang or "default"),
        "variant": raw_variant or "default",
        "pack": raw_pack or "default",
        "spec": raw_spec or "default",
        "region": raw_spec or "default",
    }


def _default_channel_for_model(pm: ProductModel, merchant: Merchant) -> str:
    cfg = pm.config_json or {}
    explicit = cfg.get("channel_compliance_profile")
    if explicit in VALID_CHANNELS:
        return str(explicit)
    return "AMAZON_PURE_SUPPORT" if merchant.cross_border_mode else "STANDARD_DIRECT"


def resolve_safe_support_contact(
    pm: ProductModel,
    merchant: Merchant,
    *,
    channel: str | None = None,
    suspended: bool = True,
    lang: str | None = None,
) -> dict[str, Any]:
    """Build minimal verified human-handoff contact safe for live or suspended/blocked states."""
    eff_ch = channel or _default_channel_for_model(pm, merchant)
    is_en = (lang or "").strip().lower() == "en"
    cfg = pm.config_json or {}
    raw_deploy_cfg = getattr(merchant, "deploy_config_json", None)
    deploy_cfg = raw_deploy_cfg if isinstance(raw_deploy_cfg, dict) else {}
    merchant_name_en = str(deploy_cfg.get("merchant_name_en") or "").strip()
    from app.services.support_contact import safe_contact

    em = safe_contact(cfg.get("emergency_contact"), eff_ch)
    contact: dict[str, Any] = {
        "channel": eff_ch,
        "merchant_name": (merchant_name_en or merchant.name) if is_en else merchant.name,
        "model_code": pm.code,
    }
    if merchant_name_en:
        contact["merchant_name_en"] = merchant_name_en
    if eff_ch == "AMAZON_PURE_SUPPORT":
        contact["message"] = "Please contact official support via your Amazon order messages."
        contact["support_channel"] = "Amazon Order Messages"
    else:
        if is_en:
            contact["message"] = (
                "This product guide is paused or being updated. Please contact official support for assistance."
                if suspended
                else "For further assistance, please contact official support via your original purchase platform."
            )
            contact["support_channel"] = "Original Store Official Support"
        else:
            contact["message"] = (
                "该产品当前暂停或更新中，请通过官方客服渠道联系人工协助。"
                if suspended
                else "如需进一步协助，请通过原购买平台官方客服联系人工处理。"
            )
            contact["support_channel"] = "原购买平台官方客服"
        account = (merchant.contact_wechat or "").strip()
        if re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]{4,31}", account):
            contact["wechat"] = account
        contact.update(em)
    return contact


@dataclass
class OfficialProductState:
    status: str  # not_found | entry_retired | legacy_unpublished | legacy_published | v1_published | v1_suspended | v1_corrupted
    read_mode: str  # legacy | v1
    model: ProductModel | None = None
    merchant: Merchant | None = None
    entry: ProductEntry | None = None
    publication: Publication | None = None
    snapshot: ReleaseSnapshot | None = None
    http_status: int = 200
    detail: str = ""
    support_contact: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkspaceState:
    """仅供工作台列表标记，不能据此放行内容、试走或签发。"""
    status: str
    read_mode: str
    release_no: int | None = None


@dataclass
class _LoadedHead:
    publication: Publication | None = None
    snapshot: ReleaseSnapshot | None = None
    primaries: list[ProductEntry] = field(default_factory=list)


async def resolve_workspace_states(
    db: AsyncSession, *, merchant: Merchant, models: list[ProductModel]
) -> dict[str, WorkspaceState]:
    """只加载本次列表的当前版本，分批释放大快照。各款复用单件正式状态判断。"""
    if any(pm.merchant_id != merchant.id for pm in models):
        raise HTTPException(404, "产品不存在")
    out: dict[str, WorkspaceState] = {}
    batch_size = 25
    for start in range(0, len(models), batch_size):
        out.update(await _workspace_batch(db, merchant, models[start:start + batch_size]))
    return out


async def _workspace_batch(db: AsyncSession, merchant: Merchant, models: list[ProductModel]) -> dict[str, WorkspaceState]:
    heads = {pm.id: _LoadedHead() for pm in models}
    tokens = [normalize_token(pm.id) for pm in models]
    # 同名码即使登记在别款也不能被拿来显示别款的状态。只查归属、状态与渠道。
    entries = await db.scalars(
        select(ProductEntry).options(load_only(
            ProductEntry.token_key, ProductEntry.product_id, ProductEntry.merchant_id,
            ProductEntry.kind, ProductEntry.status, ProductEntry.channel_limit,
        )).where(or_(
            ProductEntry.token_key.in_(tokens),
            and_(ProductEntry.merchant_id == merchant.id, ProductEntry.product_id.in_(heads.keys()),
                 ProductEntry.kind == "primary", ProductEntry.status == "active"),
        ))
    )
    by_token = {}
    for ent in entries:
        by_token[ent.token_key] = ent
        if (ent.merchant_id == merchant.id and ent.product_id in heads
                and ent.kind == "primary" and ent.status == "active"):
            heads[ent.product_id].primaries.append(ent)

    events = [(pm.id, pm.state_event_id) for pm in models if pm.state_event_id]
    if events:
        rows = await db.execute(
            select(Publication, ReleaseSnapshot)
            .outerjoin(ReleaseSnapshot, and_(
                Publication.action != "suspend",
                ReleaseSnapshot.merchant_id == Publication.merchant_id,
                ReleaseSnapshot.product_id == Publication.product_id,
                ReleaseSnapshot.snapshot_id == Publication.snapshot_id,
            ))
            .where(Publication.merchant_id == merchant.id,
                   tuple_(Publication.product_id, Publication.event_id).in_(events))
            .options(
                load_only(Publication.product_id, Publication.action, Publication.agreed,
                          Publication.manifest_digest, Publication.release_no),
                load_only(ReleaseSnapshot.manifest_digest, ReleaseSnapshot.permit_manifest,
                          ReleaseSnapshot.public_bundle, ReleaseSnapshot.scope_plan),
            )
        )
        for pub, snap in rows:
            heads[pub.product_id].publication = pub
            heads[pub.product_id].snapshot = snap

    result = {}
    for pm in models:
        entry = by_token.get(normalize_token(pm.id))
        if entry is not None:
            if entry.merchant_id != merchant.id or entry.product_id != pm.id:
                result[pm.id] = WorkspaceState("v1_corrupted", "v1")
                continue
            if entry.status == "retired":
                result[pm.id] = WorkspaceState("draft", "v1")
                continue
        try:
            state = await _resolve_bound_state(db, pm, merchant, entry, loaded=heads[pm.id])
        except HTTPException as exc:
            # 本款授权不一致时停止显示可用版本，避免锁住同店的其他产品。
            if exc.status_code != 409:
                raise
            result[pm.id] = WorkspaceState("v1_corrupted", "v1")
            continue
        visible = state.status in ("v1_published", "v1_suspended", "v1_corrupted", "legacy_published")
        result[pm.id] = WorkspaceState(
            state.status if visible else "draft", state.read_mode,
            state.publication.release_no if state.publication is not None else None,
        )
    return result


async def resolve_official_product_state(
    db: AsyncSession,
    *,
    model_id_or_code: str,
    entry_code: str | None = None,
) -> OfficialProductState:
    """SINGLE authoritative resolver for every public and merchant read/write path."""
    needle = (entry_code or model_id_or_code or "").strip()
    if not needle:
        return OfficialProductState(status="not_found", read_mode="legacy", http_status=404, detail="产品不存在")

    entry: ProductEntry | None = None
    pm: ProductModel | None = None
    merchant: Merchant | None = None

    # 1. Try explicit entry_code first if provided (for trusted channel binding).
    if entry_code and entry_code.strip():
        ent_norm = normalize_token(entry_code)
        entry = (
            await db.execute(select(ProductEntry).where(ProductEntry.token_key == ent_norm))
        ).scalar_one_or_none()
        if entry is None:
            return OfficialProductState(status="not_found", read_mode="v1", http_status=404, detail="入口不存在")
        if entry is not None:
            if entry.status == "retired":
                return OfficialProductState(
                    status="entry_retired", read_mode="v1", entry=entry, http_status=410, detail="该二维码入口已停用"
                )
            pm = (
                await db.execute(select(ProductModel).where(ProductModel.id == entry.product_id))
            ).scalar_one_or_none()
            if pm is None:
                return OfficialProductState(status="not_found", read_mode="legacy", entry=entry, http_status=404, detail="入口关联机型不存在")
            # Guard against mismatched entry_code pointing to another product
            if model_id_or_code and model_id_or_code.strip():
                req_norm = normalize_token(model_id_or_code)
                if req_norm != normalize_token(pm.id):
                    # Allow alias entry belonging to same product
                    alias_ent = (
                        await db.execute(select(ProductEntry).where(ProductEntry.token_key == req_norm))
                    ).scalar_one_or_none()
                    if (alias_ent is None or alias_ent.product_id != pm.id or alias_ent.status != "active"
                            or (alias_ent.channel_limit and alias_ent.channel_limit != entry.channel_limit)):
                        return OfficialProductState(
                            status="not_found", read_mode="v1", http_status=403, detail="入口与目标机型不匹配"
                        )

    # 2. Otherwise resolve via model_id_or_code through T06 first.
    if pm is None:
        tok_norm = normalize_token(model_id_or_code)
        ent_match = (
            await db.execute(select(ProductEntry).where(ProductEntry.token_key == tok_norm))
        ).scalar_one_or_none()
        if ent_match is not None:
            entry = ent_match
            if entry.status == "retired":
                return OfficialProductState(
                    status="entry_retired", read_mode="v1", entry=entry, http_status=410, detail="该二维码入口已停用"
                )
            pm = (
                await db.execute(select(ProductModel).where(ProductModel.id == entry.product_id))
            ).scalar_one_or_none()

    # 3. Fallback direct ProductModel lookup (id / code / short_code) for legacy items.
    if pm is None:
        raw_need = model_id_or_code.strip()
        pm = (
            await db.execute(select(ProductModel).where(ProductModel.id == raw_need))
        ).scalar_one_or_none()
        if pm is None:
            all_models = list((await db.execute(select(ProductModel))).scalars().all())
            low = raw_need.lower()
            legacy = [
                m for m in all_models
                if (m.config_json or {}).get("entry_policy") != "explicit_tokens"
                and (m.code.lower() == low or str((m.config_json or {}).get("short_code") or "").strip().lower() == low)
            ]
            if len(legacy) == 1:
                pm = legacy[0]

    if pm is None:
        return OfficialProductState(status="not_found", read_mode="legacy", http_status=404, detail=f"Model '{model_id_or_code}' not found")

    merchant = (
        await db.execute(select(Merchant).where(Merchant.id == pm.merchant_id))
    ).scalar_one_or_none()
    if merchant is None:
        return OfficialProductState(status="not_found", read_mode="legacy", model=pm, http_status=404, detail="关联商家不存在")

    return await _resolve_bound_state(db, pm, merchant, entry)


async def _resolve_bound_state(
    db: AsyncSession, pm: ProductModel, merchant: Merchant, entry: ProductEntry | None,
    *, loaded: _LoadedHead | None = None,
) -> OfficialProductState:
    # Determine effective read_mode (defensive: non-empty state_event_id always enforces v1).
    effective_mode = "v1" if (getattr(pm, "read_mode", "legacy") == "v1" or bool(pm.state_event_id)) else "legacy"
    ch_hint = (
        entry.channel_limit
        if (entry is not None and entry.channel_limit in VALID_CHANNELS)
        else _default_channel_for_model(pm, merchant)
    )
    support = resolve_safe_support_contact(pm, merchant, channel=ch_hint)

    if effective_mode == "v1":
        if not pm.state_event_id:
            return OfficialProductState(
                status="v1_corrupted",
                read_mode="v1",
                model=pm,
                merchant=merchant,
                entry=entry,
                http_status=409,
                detail="正式发布状态异常，已停止分发，请联系官方客服",
                support_contact=support,
            )
        pub = loaded.publication if loaded is not None else (
            await db.execute(
                select(Publication).where(
                    Publication.merchant_id == merchant.id,
                    Publication.product_id == pm.id,
                    Publication.event_id == pm.state_event_id,
                )
            )
        ).scalar_one_or_none()
        if pub is None:
            return OfficialProductState(
                status="v1_corrupted",
                read_mode="v1",
                model=pm,
                merchant=merchant,
                entry=entry,
                http_status=409,
                detail="当前正式发布记录缺失，已保守停止分发",
                support_contact=support,
            )
        if pub.action == "suspend":
            return OfficialProductState(
                status="v1_suspended",
                read_mode="v1",
                model=pm,
                merchant=merchant,
                entry=entry,
                publication=pub,
                http_status=423,
                detail="该产品指南已暂停分发，请联系商家客服",
                support_contact=support,
            )
        snap = loaded.snapshot if loaded is not None else (
            await db.execute(
                select(ReleaseSnapshot).where(
                    ReleaseSnapshot.merchant_id == merchant.id,
                    ReleaseSnapshot.product_id == pm.id,
                    ReleaseSnapshot.snapshot_id == pub.snapshot_id,
                )
            )
        ).scalar_one_or_none()
        if snap is None:
            return OfficialProductState(
                status="v1_corrupted",
                read_mode="v1",
                model=pm,
                merchant=merchant,
                entry=entry,
                publication=pub,
                http_status=409,
                detail="当前正式快照缺失或损坏，已保守停止分发",
                support_contact=support,
            )
        if guides.is_guide_snapshot(snap):
            guides.require(pub.action == "publish" and pub.agreed and pub.manifest_digest == snap.manifest_digest,
                           "正式授权与冻结摘要不一致")
            # 直接 model_id 也只能走唯一有效的主入口。显式指定了入口时绝不替换。
            if entry is None:
                choices = loaded.primaries if loaded is not None else list((await db.scalars(select(ProductEntry).where(
                    ProductEntry.product_id == pm.id, ProductEntry.merchant_id == merchant.id,
                    ProductEntry.kind == "primary", ProductEntry.status == "active").limit(2))).all())
                guides.require(len(choices) == 1, "请从当前机型有效入口重新进入")
                entry = choices[0]
            guides.require(entry.status == "active" and entry.product_id == pm.id
                           and entry.merchant_id == merchant.id, "当前入口已失效")
        return OfficialProductState(
            status="v1_published",
            read_mode="v1",
            model=pm,
            merchant=merchant,
            entry=entry,
            publication=pub,
            snapshot=snap,
            http_status=200,
            support_contact=support,
        )

    # Legacy mode (never switched to V1)
    batches = (pm.config_json or {}).get("batches") or []
    has_published = any(_is_batch_published(b) for b in batches if isinstance(b, dict))
    if not has_published:
        return OfficialProductState(
            status="legacy_unpublished",
            read_mode="legacy",
            model=pm,
            merchant=merchant,
            entry=entry,
            http_status=403,
            detail="该机型说明书尚未完成厂家官方发布授权，公开扫码暂不可访问",
            support_contact=support,
        )
    return OfficialProductState(
        status="legacy_published",
        read_mode="legacy",
        model=pm,
        merchant=merchant,
        entry=entry,
        http_status=200,
        support_contact=support,
    )


def raise_for_unavailable_state(state: OfficialProductState) -> None:
    if state.status in ("not_found", "entry_retired", "legacy_unpublished", "v1_suspended", "v1_corrupted"):
        if state.status in ("v1_suspended", "v1_corrupted"):
            raise HTTPException(
                status_code=state.http_status,
                detail=state.detail,
                headers={"Cache-Control": "no-store"},
            )
        raise HTTPException(status_code=state.http_status, detail=state.detail)


@dataclass
class LiveValidityReport:
    valid_item_ids: set[str] = field(default_factory=set)
    invalid_items: dict[str, list[str]] = field(default_factory=dict)
    authorized_media_ids: set[str] = field(default_factory=set)
    expired_policy_ids: set[str] = field(default_factory=set)
    invalid_binding_ids: set[str] = field(default_factory=set)
    whole_product_blocked: bool = False
    block_reasons: list[str] = field(default_factory=list)
    media_binding_map: dict[str, tuple[str, int]] = field(default_factory=dict)
    by_audience: dict[str, "LiveValidityReport"] = field(default_factory=dict)

    def for_audience(self, audience_key: str) -> "LiveValidityReport":
        if self.whole_product_blocked:
            return self
        return self.by_audience.get(audience_key, LiveValidityReport(whole_product_blocked=True))



def _norm_channel_list(raw: Any) -> set[str] | None:
    if not raw or not isinstance(raw, list):
        return None
    vals = {str(x).strip() for x in raw if str(x).strip()}
    return vals or None


def _norm_locale_list(raw: Any) -> set[str] | None:
    if not raw or not isinstance(raw, list):
        return None
    vals = {str(x).strip().lower() for x in raw if str(x).strip()}
    return vals or None


async def evaluate_snapshot_live_validity(
    db: AsyncSession,
    *,
    merchant: Merchant,
    pm: ProductModel,
    snap: ReleaseSnapshot,
    target_channel: str | None = None,
    target_lang: str | None = None,
    now: datetime | None = None,
    require_all_members_valid: bool = False,
) -> LiveValidityReport:
    """Real-time verification of T14 decisions (+ carried_from_id chain), T08 bindings & T07 integrity."""
    ts = now or _now()
    report = LiveValidityReport()

    if int(snap.policy_epoch) != int(merchant.policy_epoch or 1):
        report.whole_product_blocked = True
        report.block_reasons.append("企业发布策略已变更，需重新授权发布")
        return report

    members = list(
        (
            await db.execute(
                select(ReleaseMember).where(
                    ReleaseMember.merchant_id == merchant.id,
                    ReleaseMember.product_id == pm.id,
                    ReleaseMember.snapshot_id == snap.snapshot_id,
                )
            )
        )
        .scalars()
        .all()
    )
    if not members:
        report.whole_product_blocked = True
        report.block_reasons.append("发布快照缺少成员记录")
        return report

    # Load all item revisions & profile items for this product referenced by snapshot
    pair_set = {(m.item_id, int(m.rev)) for m in members}
    item_ids = {m.item_id for m in members}
    p_items = {
        it.item_id: it
        for it in (
            await db.execute(
                select(ProfileItem).where(
                    ProfileItem.merchant_id == merchant.id,
                    ProfileItem.product_id == pm.id,
                    ProfileItem.item_id.in_(item_ids),
                )
            )
        )
        .scalars()
        .all()
    }
    rev_rows = {
        (ir.item_id, int(ir.rev)): ir
        for ir in (
            await db.execute(
                select(ItemRevision).where(
                    ItemRevision.merchant_id == merchant.id,
                    ItemRevision.product_id == pm.id,
                    ItemRevision.item_id.in_(item_ids),
                )
            )
        )
        .scalars()
        .all()
        if (ir.item_id, int(ir.rev)) in pair_set
    }

    # Load ALL review decisions for this product to evaluate overwrites & carried_from_id chains accurately.
    all_decisions = list(
        (
            await db.execute(
                select(ReviewDecision)
                .where(
                    ReviewDecision.merchant_id == merchant.id,
                    ReviewDecision.product_id == pm.id,
                )
                .order_by(ReviewDecision.round_no.asc(), ReviewDecision.decision_at.asc(), ReviewDecision.decision_id.asc())
            )
        )
        .scalars()
        .all()
    )
    dec_by_id: dict[str, ReviewDecision] = {d.decision_id: d for d in all_decisions}
    decs_by_key: dict[tuple[str, int, str, str, str], list[ReviewDecision]] = {}
    latest_by_key: dict[tuple[str, int, str, str, str], ReviewDecision] = {}
    snap_created_at = _ensure_aware(snap.created_at)
    for d in all_decisions:
        key = (d.item_id, int(d.rev), d.field_code, d.member_key, d.duty)
        decs_by_key.setdefault(key, []).append(d)
        prev = latest_by_key.get(key)
        if prev is None or int(d.round_no) >= int(prev.round_no):
            latest_by_key[key] = d

    dec_cache: dict[str, bool] = {}

    def _is_decision_valid(dec_id: str, visiting: frozenset[str] = frozenset()) -> bool:
        """Monotonic validity check: once withdrawn/rejected/conflicted AFTER frozen round,
        a frozen decision NEVER auto-resurrects even if later re-approved without republishing."""
        if dec_id in dec_cache:
            return dec_cache[dec_id]
        if dec_id in visiting:
            return False
        d = dec_by_id.get(dec_id)
        if d is None or d.action != "approve":
            dec_cache[dec_id] = False
            return False
        key = (d.item_id, int(d.rev), d.field_code, d.member_key, d.duty)
        hist = decs_by_key.get(key) or []
        for h in hist:
            if int(h.round_no) > int(d.round_no) and h.action in ("withdraw", "reject", "conflict"):
                dec_cache[dec_id] = False
                return False
        latest = latest_by_key.get(key)
        if latest is None or latest.action != "approve":
            dec_cache[dec_id] = False
            return False
        # Recursively propagate monotonic invalidation from carried_from_id ancestor chain.
        if d.carried_from_id:
            if not _is_decision_valid(d.carried_from_id, visiting | {dec_id}):
                dec_cache[dec_id] = False
                return False
        dec_cache[dec_id] = True
        return True

    # Load ALL T08 bindings & T07 source versions for bindings referenced by this snapshot
    all_binding_ids: set[str] = set()
    for m in members:
        for br in (m.binding_refs or []):
            bid = str(br.get("binding_id") or "").strip()
            if bid:
                all_binding_ids.add(bid)
    for ir in rev_rows.values():
        if ir.origin_binding_id:
            all_binding_ids.add(ir.origin_binding_id)
        if ir.copy_binding_id:
            all_binding_ids.add(ir.copy_binding_id)

    bindings_by_id: dict[str, list[SourceBinding]] = {}
    sv_by_key: dict[tuple[str, int], SourceVersion] = {}
    if all_binding_ids:
        b_rows = list(
            (
                await db.execute(
                    select(SourceBinding)
                    .where(
                        SourceBinding.merchant_id == merchant.id,
                        SourceBinding.binding_id.in_(all_binding_ids),
                    )
                    .order_by(SourceBinding.grant_rev.asc())
                )
            )
            .scalars()
            .all()
        )
        src_pairs: set[tuple[str, int]] = set()
        for b in b_rows:
            bindings_by_id.setdefault(b.binding_id, []).append(b)
            src_pairs.add((b.source_id, int(b.version_no)))
        if src_pairs:
            src_ids = {s for s, _ in src_pairs}
            sv_rows = list(
                (
                    await db.execute(
                        select(SourceVersion).where(
                            SourceVersion.merchant_id == merchant.id,
                            SourceVersion.source_id.in_(src_ids),
                        )
                    )
                )
                .scalars()
                .all()
            )
            for sv in sv_rows:
                sv_by_key[(sv.source_id, int(sv.version_no))] = sv

    def _check_binding(bid: str, frozen_gr: int, usage_mode: str, channel: str, lang: str) -> str | None:
        """Monotonic T08/T07 check across ALL revisions [frozen_gr .. latest].
        Any intervening revoke, right removal, redaction_pending, channel/locale narrowing,
        or real expiry gap permanently invalidates THIS frozen snapshot (no auto-resurrection)."""
        hist = bindings_by_id.get(bid) or []
        if not hist:
            return f"原件许可 {bid} 已不存在"
        frozen = next((b for b in hist if int(b.grant_rev) == int(frozen_gr)), None)
        if frozen is None:
            return f"原件许可 {bid}@r{frozen_gr} 已不存在"
        later = [b for b in hist if int(b.grant_rev) >= int(frozen_gr)]
        sv = sv_by_key.get((frozen.source_id, int(frozen.version_no)))
        if sv is None or sv.ingest_state != "ready":
            return f"原件版本 {frozen.source_id}@v{frozen.version_no} 已被隔离或损坏"
        sv_blocked_at = _ensure_aware(sv.blocked_at)
        if sv_blocked_at is not None and snap_created_at is not None and sv_blocked_at >= snap_created_at:
            return f"原件版本 {frozen.source_id}@v{frozen.version_no} 曾发生隔离，需重新发布"

        eff_ch: set[str] | None = None
        eff_lo: set[str] | None = None
        for idx, b in enumerate(later):
            if b.decision == "revoke":
                return f"原件许可 {bid} 已被撤销"
            if b.redaction_state == "pending":
                return f"原件许可 {bid} 曾处于待脱敏状态"

            # Purpose-specific monotonic rights check (revoking ONLY ai_extract NEVER harms approved facts!)
            r_set = {str(r).strip().lower() for r in (b.rights or []) if str(r).strip()}
            if usage_mode == "public_media":
                if "display_copy" not in r_set or "public_display" not in r_set:
                    return f"媒体许可 {bid} 曾撤回对外展示授权 (display_copy/public_display)"
            else:
                if r_set and "internal_read" not in r_set:
                    return f"原件许可 {bid} 曾撤回内部核验读取授权 (internal_read)"

            # Cumulative channel/locale narrowing intersection (narrow -> widen never resurrects!)
            b_ch = _norm_channel_list(b.allowed_channels)
            if b_ch is not None:
                eff_ch = (eff_ch & b_ch) if eff_ch is not None else b_ch
            b_lo = _norm_locale_list(b.allowed_locales)
            if b_lo is not None:
                eff_lo = (eff_lo & b_lo) if eff_lo is not None else b_lo

            # Detect real expiry gap between adjacent revisions (expired -> extended MUST NOT auto-revive!)
            b_vu = _ensure_aware(b.valid_until)
            b_ca = _ensure_aware(b.created_at)
            b_vf = _ensure_aware(b.valid_from)
            if idx > 0 and b_vf is not None and b_ca is not None and b_vf > b_ca:
                return f"原件许可 {bid}@r{b.grant_rev} 曾中断生效，需重新发布"
            if b_vu is not None:
                if b_ca is not None and b_vu <= b_ca:
                    return f"原件许可 {bid}@r{b.grant_rev} 曾经实际过期，需重新发布"
                if idx + 1 < len(later):
                    nxt_ca = _ensure_aware(later[idx + 1].created_at)
                    if nxt_ca is not None and nxt_ca > b_vu:
                        return f"原件许可 {bid}@r{b.grant_rev} 到期后才续期，需重新发布"
                else:
                    if ts > b_vu:
                        return f"原件许可 {bid} 已过期"

        latest = later[-1]
        vf = _ensure_aware(latest.valid_from)
        if vf is not None and ts < vf:
            return f"原件许可 {bid} 尚未生效"
        if eff_ch is not None and channel not in eff_ch:
            return f"原件许可 {bid} 不允许渠道 {channel}"
        if eff_lo is not None and lang != "default" and lang.lower() not in eff_lo:
            return f"原件许可 {bid} 不允许语言 {lang}"
        return None

    # Load refs & evidence links for exact dependency graph propagation
    ref_rows = list(
        (
            await db.execute(
                select(RevisionRef).where(
                    RevisionRef.merchant_id == merchant.id,
                    RevisionRef.product_id == pm.id,
                    RevisionRef.from_id.in_(item_ids),
                )
            )
        )
        .scalars()
        .all()
    )
    ev_rows = list(
        (
            await db.execute(
                select(EvidenceLink).where(
                    EvidenceLink.merchant_id == merchant.id,
                    EvidenceLink.product_id == pm.id,
                    EvidenceLink.item_id.in_(item_ids),
                )
            )
        )
        .scalars()
        .all()
    )
    evs_by_pair: dict[tuple[str, int], list[EvidenceLink]] = {}
    for ev in ev_rows:
        p = (ev.item_id, int(ev.rev))
        if p in pair_set:
            evs_by_pair.setdefault(p, []).append(ev)

    denied = {}
    if guide_manifest.verify(snap, members, p_items, rev_rows, ref_rows, evs_by_pair):
        # 延迟导入，避免向导的原件核对模块反向导入当前模块。
        from app.services.guide_rights import invalid_guide_members
        denied = await invalid_guide_members(
            db, merchant=merchant, pm=pm, snap=snap, members=members, rev_rows=rev_rows,
            lock=require_all_members_valid)

    def evaluate_slice(audience: str, slice_members: list[ReleaseMember]) -> LiveValidityReport:
        report = LiveValidityReport()
        scope = parse_audience_key(audience)
        channel, lang = scope["channel"], scope["lang"]
        slice_ids = {m.item_id for m in slice_members}
        slice_pairs = {(m.item_id, int(m.rev)) for m in slice_members}
        item_kind_map: dict[str, str] = {}
        item_payload_map: dict[str, dict[str, Any]] = {}
        for m in slice_members:
            iid = m.item_id
            rev_no = int(m.rev)
            it = p_items.get(iid)
            ir = rev_rows.get((iid, rev_no))
            if it is None or ir is None:
                report.invalid_items.setdefault(iid, []).append("对象修订已缺失")
                continue
            item_kind_map[iid] = it.item_kind
            item_payload_map[iid] = ir.payload or {}
            reasons: list[str] = []

            # 1) Check frozen decision_ids (+ recursive carried_from_id chain)
            for did in (m.decision_ids or []):
                if not _is_decision_valid(str(did)):
                    reasons.append(f"核准记录 {did} 已失效或被撤回")

            # 2) Monotonic check: ANY withdraw/reject/conflict recorded at or after snapshot build
            # on this (item_id, rev) permanently invalidates the member for this frozen snapshot!
            for d_row in all_decisions:
                if d_row.item_id == iid and int(d_row.rev) == rev_no and d_row.action in ("withdraw", "reject", "conflict"):
                    d_ts = _ensure_aware(d_row.created_at)
                    if snap_created_at is None or d_ts is None or d_ts >= snap_created_at:
                        reasons.append(f"职责 {d_row.duty} 曾发生 {d_row.action}，旧正式版不可自动恢复")

            # 3) Check mandatory duties using ONLY the decision_ids frozen into this snapshot
            frozen_dec_set = {str(did) for did in (m.decision_ids or []) if str(did).strip()}
            req_duties = DEFAULT_REQUIRED_DUTIES.get(it.item_kind, ("tech",))
            for duty in req_duties:
                matched_frozen = [
                    dec_by_id[did]
                    for did in frozen_dec_set
                    if did in dec_by_id and dec_by_id[did].item_id == iid and int(dec_by_id[did].rev) == rev_no and dec_by_id[did].duty == duty
                ]
                if not matched_frozen or not any(_is_decision_valid(fd.decision_id) for fd in matched_frozen):
                    reasons.append(f"冻结的 {duty} 核准已失效，需重新发布")

            # 4) Check T08/T07 bindings by exact usage mode using the FROZEN grant_rev from member.binding_refs
            frozen_ref_map: dict[str, int] = {}
            for br in (m.binding_refs or []):
                bid = str(br.get("binding_id") or "").strip()
                gr = br.get("grant_rev")
                if bid and gr is not None:
                    frozen_ref_map[bid] = max(int(gr), frozen_ref_map.get(bid, int(gr)))

            if it.item_kind == "media":
                media_bid = ir.copy_binding_id or ir.origin_binding_id
                media_gr = frozen_ref_map.get(media_bid, int(ir.copy_grant_rev if ir.copy_binding_id else (ir.origin_grant_rev or 1))) if media_bid else None
                if media_bid and media_gr is not None:
                    report.media_binding_map[iid] = (media_bid, int(media_gr))
                    err = _check_binding(media_bid, int(media_gr), "public_media", channel, lang)
                    if err:
                        reasons.append(err)
                        report.invalid_binding_ids.add(media_bid)
            else:
                checked_pairs: set[tuple[str, int]] = set()
                for br in (m.binding_refs or []):
                    bid = str(br.get("binding_id") or "").strip()
                    gr = br.get("grant_rev")
                    if not bid or gr is None:
                        continue
                    if ir.copy_binding_id and bid == ir.copy_binding_id and int(gr) == int(ir.copy_grant_rev or -1):
                        continue
                    p_k = (bid, int(gr))
                    if p_k in checked_pairs:
                        continue
                    checked_pairs.add(p_k)
                    err = _check_binding(bid, int(gr), "evidence", channel, lang)
                    if err:
                        reasons.append(err)
                        report.invalid_binding_ids.add(bid)
                for ev in evs_by_pair.get((iid, rev_no), []):
                    if ev.binding_id and ev.grant_rev is not None:
                        use_gr = frozen_ref_map.get(ev.binding_id, int(ev.grant_rev))
                        p_k = (ev.binding_id, use_gr)
                        if p_k in checked_pairs:
                            continue
                        checked_pairs.add(p_k)
                        err = _check_binding(ev.binding_id, use_gr, "evidence", channel, lang)
                        if err:
                            reasons.append(err)
                            report.invalid_binding_ids.add(ev.binding_id)
                if ir.origin_binding_id and ir.origin_grant_rev is not None:
                    use_gr = frozen_ref_map.get(ir.origin_binding_id, int(ir.origin_grant_rev))
                    p_k = (ir.origin_binding_id, use_gr)
                    if p_k not in checked_pairs:
                        err = _check_binding(ir.origin_binding_id, use_gr, "evidence", channel, lang)
                        if err:
                            reasons.append(err)
                            report.invalid_binding_ids.add(ir.origin_binding_id)

            # 5) Check service/claim policy expiry independently
            if it.item_kind in ("service", "claim_rule"):
                v_until = _parse_iso_dt((ir.payload or {}).get("valid_until"))
                if v_until is not None and ts > v_until:
                    report.expired_policy_ids.add(iid)

            if reasons:
                report.invalid_items.setdefault(iid, []).extend(dict.fromkeys(reasons))
            else:
                report.valid_item_ids.add(iid)
                if it.item_kind == "media":
                    report.authorized_media_ids.add(iid)

        # Check mandatory propagation along dependency/navigation refs
        # Build reverse graph: target_id -> list[(source_id, slot)]
        reverse_deps: dict[str, list[tuple[str, str]]] = {}
        for r in ref_rows:
            if (r.from_id, int(r.from_rev)) in slice_pairs and r.target_id in slice_ids:
                reverse_deps.setdefault(r.target_id, []).append((r.from_id, r.slot))

        # Also detect media references inside step/safety payloads
        for iid, pl in item_payload_map.items():
            if iid in report.invalid_items:
                continue
            mids = pl.get("media_ids") if isinstance(pl.get("media_ids"), list) else []
            if pl.get("mandatory_visual") is True:
                for mid in mids:
                    if mid not in report.authorized_media_ids:
                        report.invalid_items.setdefault(iid, []).append(f"必需图示 {mid} 已失效")
                        report.valid_item_ids.discard(iid)
                        report.authorized_media_ids.discard(iid)

        # Propagate invalid items upward to dependent parents (except optional non-mandatory media)
        queue: deque[str] = deque(report.invalid_items.keys())
        seen_prop: set[str] = set()
        while queue:
            bad_id = queue.popleft()
            if bad_id in seen_prop:
                continue
            seen_prop.add(bad_id)
            bad_kind = item_kind_map.get(bad_id, "")
            for parent_id, slot in reverse_deps.get(bad_id, []):
                p_kind = item_kind_map.get(parent_id, "")
                # Non-mandatory media loss strips the media without killing valid text steps.
                if bad_kind == "media" and slot in ("media", "optional_media"):
                    p_pl = item_payload_map.get(parent_id) or {}
                    if p_pl.get("mandatory_visual") is not True:
                        continue
                # Expired claim policy only stops claim eligibility, never unrelated tasks unless failure_exit itself is revoked
                if parent_id not in report.invalid_items:
                    report.invalid_items[parent_id] = [f"依赖对象 {bad_id} 已失效"]
                    report.valid_item_ids.discard(parent_id)
                    report.authorized_media_ids.discard(parent_id)
                    queue.append(parent_id)
                elif p_kind and bad_id not in str(report.invalid_items[parent_id]):
                    report.invalid_items[parent_id].append(f"依赖对象 {bad_id} 已失效")

        raw_slice = snap.public_bundle.get(audience, {})
        guide_ids = guides.member_ids(raw_slice)
        guides.invalidate_groups(raw_slice, report, {
            iid: reason for (key, iid), reason in denied.items() if key == audience
        })
        # Determine conservative whole-product block conditions
        if require_all_members_valid and report.invalid_items:
            report.whole_product_blocked = True
            for iid, rs in report.invalid_items.items():
                report.block_reasons.append(f"{iid}: {'; '.join(rs)}")
            return report

        for bad_id, rs in report.invalid_items.items():
            b_kind = item_kind_map.get(bad_id, "")
            b_pl = item_payload_map.get(bad_id) or {}
            if b_kind == "identity":
                report.whole_product_blocked = True
                report.block_reasons.append(f"产品核心身份 {bad_id} 已失效")
            elif b_kind == "safety" and bad_id not in guide_ids and b_pl.get("mandatory", True) is True and not b_pl.get("applies_to_tasks"):
                report.whole_product_blocked = True
                report.block_reasons.append(f"全局必读安全警示 {bad_id} 已失效")
            elif not b_kind:
                report.whole_product_blocked = True
                report.block_reasons.append(f"未知对象 {bad_id}: {'; '.join(rs)}")

        return report

    members_by_audience: dict[str, list[ReleaseMember]] = {}
    for member in members:
        members_by_audience.setdefault(member.audience_key, []).append(member)
    for audience, slice_members in members_by_audience.items():
        scope = parse_audience_key(audience)
        if target_channel and scope["channel"] != target_channel:
            continue
        if target_lang and scope["lang"] not in (target_lang, "default"):
            continue
        local = evaluate_slice(audience, slice_members)
        report.by_audience[audience] = local
        report.invalid_binding_ids.update(local.invalid_binding_ids)
        for item_id, reasons in local.invalid_items.items():
            report.invalid_items.setdefault(item_id, []).extend(reasons)
        report.block_reasons.extend(local.block_reasons)
    blocked = [local.whole_product_blocked for local in report.by_audience.values()]
    report.whole_product_blocked = bool(blocked) and (
        any(blocked) if require_all_members_valid else all(blocked)
    )
    return report


def _build_clean_slice_content(
    *,
    raw_slice: dict[str, Any],
    pm: ProductModel,
    snap: ReleaseSnapshot,
    locked_channel: str,
    validity: LiveValidityReport,
    for_trial: bool,
    media_query_params: dict[str, str] | None = None,
    trial_audience_key: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    raw_items = raw_slice.get("items") or {}
    if validity.whole_product_blocked:
        return [], {}
    clean_items: dict[str, dict[str, Any]] = {}
    guide_ids = guides.member_ids(raw_slice)
    for iid, raw_it in raw_items.items():
        if not isinstance(raw_it, dict) or iid not in validity.valid_item_ids:
            continue
        ik = str(raw_it.get("item_kind") or "")
        sanitized_pl = sanitize_public_item(
            ik,
            raw_it.get("payload") or {},
            model_id=pm.id,
            channel=locked_channel,
            item_id=iid,
            authorized_media_ids=validity.authorized_media_ids,
            for_trial=for_trial,
            snapshot_id=snap.snapshot_id,
            media_query_params=media_query_params,
            trial_audience_key=trial_audience_key,
        )
        if iid in guide_ids:
            # 仅由已验冻结图恢复标记。防止标题通过普通任务或成效事件回流。
            sanitized_pl["guide_kind"] = "root" if ik in ("manual", "task") else ik
            if ik == "media" and sanitized_pl and not for_trial:
                from urllib.parse import urlencode
                if not pm.state_event_id:
                    continue
                sep = "&" if "?" in sanitized_pl["public_url"] else "?"
                sanitized_pl["public_url"] += sep + urlencode({"event": pm.state_event_id})
        if ik == "media" and not sanitized_pl:
            continue
        clean_refs = [
            {
                "slot": str(r.get("slot") or ""),
                "target_id": str(r.get("target_id") or ""),
                "position": int(r.get("position") or 0),
            }
            for r in (raw_it.get("refs") or [])
            if isinstance(r, dict) and str(r.get("target_id") or "") in validity.valid_item_ids
        ]
        if ik in ("fault", "navigation"):
            tgt = sanitized_pl.get("target_task_id")
            if tgt and tgt not in validity.valid_item_ids:
                continue
        clean_it = {
            "item_id": iid,
            "item_kind": ik,
            "rev": int(raw_it.get("rev") or 1),
            "payload": sanitized_pl,
            "refs": clean_refs,
        }
        clean_items[iid] = clean_it
    _remove_incomplete_items(clean_items, raw_items)
    clean_tasks = [it for it in clean_items.values() if it["item_kind"] == "task"]
    return clean_tasks, clean_items


def _remove_incomplete_items(items: dict[str, dict], original: dict[str, dict]) -> None:
    """Keep complete dependency graphs, including the original ordered task steps."""
    while True:
        incomplete = []
        for iid, it in items.items():
            source = original[iid]
            payload = source.get("payload") or {}
            required = [
                ref["target_id"] for ref in (source.get("refs") or [])
                if ref.get("target_id") and ref.get("slot") not in ("media", "optional_media")
            ]
            if payload.get("mandatory_visual"):
                required.extend(payload.get("media_ids") or [])
            if it["item_kind"] == "task":
                required.extend(payload.get("step_ids") or [])
                required.extend(payload.get("safety_ids") or [])
                refs = source.get("refs") or []
                has_steps = any(ref.get("slot") == "steps" for ref in refs)
                professional = payload.get("maintenance_mode") == "professional"
                has_exit = any(ref.get("slot") == "failure_exit" for ref in refs)
                if not has_exit or has_steps == professional:
                    incomplete.append(iid)
                    continue
            if any(target not in items for target in required):
                incomplete.append(iid)
        if not incomplete:
            return
        for iid in incomplete:
            del items[iid]


_DIM_PROMPTS = {
    "variant": "请选择你手里的硬件款式",
    "pack": "请选择你收到的出厂包装",
    "spec": "请选择你的安装规格",
}

_DIM_PROMPTS_EN = {
    "variant": "Select your hardware variant",
    "pack": "Select your factory packaging",
    "spec": "Select your installation spec",
}


def resolve_trusted_channel_and_slice(
    *,
    pm: ProductModel,
    merchant: Merchant,
    entry: ProductEntry | None,
    snap: ReleaseSnapshot,
    validity: LiveValidityReport,
    entry_code: str | None = None,
    requested_lang: str | None = None,
    requested_variant: str | None = None,
    requested_pack: str | None = None,
    requested_spec: str | None = None,
    requested_audience_key: str | None = None,
    for_trial: bool = False,
) -> dict[str, Any]:
    """Enforce server-trusted channel locking, 5D scope narrowing without guessing, & strict whitelist."""
    import json as _json

    raw_bundle = snap.public_bundle or {}
    all_slice_keys = sorted(k for k in raw_bundle.keys() if isinstance(raw_bundle.get(k), dict))
    if not all_slice_keys:
        raise HTTPException(status_code=409, detail="当前发布快照无可用内容切片")

    parsed_slices = {k: parse_audience_key(k) for k in all_slice_keys}

    # 1. Server-side trusted channel lock (consumer NEVER picks another channel)
    entry_limit = (entry.channel_limit or "").strip() if entry is not None else ""
    unknown_channel = False
    if entry_limit:
        if entry_limit in VALID_CHANNELS:
            locked_channel = entry_limit
        else:
            locked_channel = "AMAZON_PURE_SUPPORT"
            unknown_channel = True
    else:
        default_ch = _default_channel_for_model(pm, merchant)
        present_channels = {p["channel"] for p in parsed_slices.values() if p["channel"] in VALID_CHANNELS}
        if default_ch in present_channels:
            locked_channel = default_ch
        elif len(present_channels) == 1:
            locked_channel = next(iter(present_channels))
        elif len(present_channels) > 1:
            locked_channel = "AMAZON_PURE_SUPPORT"
            unknown_channel = True
        else:
            locked_channel = "AMAZON_PURE_SUPPORT"
            unknown_channel = True

    if requested_audience_key and requested_audience_key.strip():
        req_parsed = parse_audience_key(requested_audience_key.strip())
        if req_parsed["channel"] != locked_channel:
            raise HTTPException(status_code=403, detail="当前入口无权访问该渠道内容")

    if unknown_channel:
        raise HTTPException(
            status_code=409,
            detail="入口渠道归属未确认，已保守停止分发专属内容，请联系官方客服",
            headers={"Cache-Control": "no-store"},
        )

    channel_slices = [k for k in all_slice_keys if parsed_slices[k]["channel"] == locked_channel]
    if not channel_slices:
        raise HTTPException(
            status_code=409,
            detail="当前入口渠道暂无有效发布内容",
            headers={"Cache-Control": "no-store"},
        )

    # Resolve one effective locale before asking any physical-scope question.
    channel_languages = {parsed_slices[k]["lang"] for k in channel_slices}
    requested_locale = (requested_lang or "").strip().lower()
    fallback = ("en", "zh", "de", "default") if locked_channel == "AMAZON_PURE_SUPPORT" else ("zh", "en", "de", "default")
    effective_lang = next(lang for lang in (requested_locale, *fallback, *sorted(channel_languages)) if lang in channel_languages)
    remaining = [k for k in channel_slices if parsed_slices[k]["lang"] == effective_lang]

    # 3. Apply explicit 5D scope filters (variant, pack, spec) — NEVER guess matches[0]!
    selected_scope = {
        "variant": (requested_variant or "").strip() or None,
        "pack": (requested_pack or "").strip() or None,
        "spec": (requested_spec or "").strip() or None,
    }
    scope_matched = True
    conflict_dim = None
    for dim, val in selected_scope.items():
        if not val:
            continue
        matched = [k for k in remaining if parsed_slices[k][dim] == val]
        if not matched or val.lower() == "unknown":
            scope_matched = False
            conflict_dim = dim
            break
        remaining = matched
    if scope_matched and requested_audience_key and requested_audience_key not in remaining:
        raise HTTPException(status_code=409, detail="提交的范围与当前入口、语言或已辨识范围不一致")

    # 同款可同时签发整机通用指南和单独的多款适配表。只有其余切片完全由
    # 适配表占用时，未选款的读者才可单独读取明确的默认指南。适配仍须选款。
    if (not for_trial and not requested_audience_key and not any(selected_scope.values())
            and scope_matched and len(remaining) > 1):
        defaults = [k for k in remaining if raw_bundle[k].get("guide_targets")
                    and all(parsed_slices[k][d] == "default" for d in selected_scope)]
        if len(defaults) == 1 and all(
                raw_bundle[k].get("lookup") and not raw_bundle[k].get("guide_targets")
                and set(raw_bundle[k]["items"]) == set(raw_bundle[k]["lookup"]["members"])
                for k in remaining if k != defaults[0]):
            remaining = defaults

    eff_entry = entry_code or (entry.token_key if entry is not None else None)
    mqp_base: dict[str, str] = {"lang": effective_lang}
    if eff_entry:
        mqp_base["entry"] = eff_entry

    support_contact = resolve_safe_support_contact(
        pm, merchant, channel=locked_channel, suspended=False, lang=effective_lang
    )
    supported_langs = sorted({parsed_slices[k]["lang"] for k in channel_slices if parsed_slices[k]["lang"] in VALID_LANGS})

    # Pre-clean each remaining slice to compare ACTUAL consumer guidance equality (no fake disambiguation!)
    cleaned_map: dict[str, tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]] = {}
    fps_map: dict[str, str] = {}
    fps_items: dict[str, dict] = {}
    for k in remaining:
        p = parsed_slices[k]
        mqp = {**mqp_base}
        mqp.update({dim: p[dim] for dim in selected_scope})
        ct, ci = _build_clean_slice_content(
            raw_slice=raw_bundle[k],
            pm=pm,
            snap=snap,
            locked_channel=locked_channel,
            validity=validity.for_audience(k),
            for_trial=for_trial,
            media_query_params=mqp,
            trial_audience_key=k if for_trial else None,
        )
        if raw_bundle[k].get("guide_targets"):
            # 显式语种不回落、单切片也不自动选择非默认款式。L07 当前只产默认三维。
            if (not scope_matched or (requested_locale and requested_locale != p["lang"])
                    or any((value or "default") != p[dim] for dim, value in selected_scope.items())
                    or (not entry_limit and _default_channel_for_model(pm, merchant) != locked_channel)):
                hidden = guides.member_ids(raw_bundle[k])
                ci = {iid: item for iid, item in ci.items() if iid not in hidden}
                ct = [t for t in ct if t["item_id"] not in hidden]
        cleaned_map[k] = (ct, ci)
        # Fingerprint based on actual guidance content (excluding URL query params)
        fp_obj = {
            iid: {"k": it["item_kind"], "r": it["rev"], "p": {pk: pv for pk, pv in (it["payload"] or {}).items() if pk != "public_url"}, "refs": it["refs"]}
            for iid, it in sorted(ci.items())
        }
        # Media at the same item revision can still have a different frozen permit.
        for iid, fingerprint in fp_obj.items():
            if fingerprint["k"] == "media":
                fingerprint["binding"] = validity.for_audience(k).media_binding_map.get(iid)
        fps_items[k] = fp_obj
        fps_map[k] = _json.dumps(fp_obj, ensure_ascii=False, sort_keys=True)

    # Check if ALL remaining slices have identical effective guidance
    all_identical = len(set(fps_map.values())) <= 1

    if not scope_matched or (len(remaining) > 1 and not all_identical):
        # Determine the minimal distinguishing dimension (variant -> pack -> spec)
        chosen_dim = conflict_dim or next(
            dim for dim in selected_scope
            if len({parsed_slices[k][dim] for k in remaining}) > 1
        )

        common_items: dict[str, dict[str, Any]] = {}
        if scope_matched:
            first_items = cleaned_map[remaining[0]][1]
            for iid, item in first_items.items():
                if all(
                    fps_items[key].get(iid) == fps_items[remaining[0]][iid]
                    for key in remaining[1:]
                ):
                    common_items[iid] = item
            _remove_incomplete_items(common_items, first_items)
        common_tasks = [it for it in common_items.values() if it["item_kind"] == "task"]
        # 同一目录可能同时包含通用任务、按范围选择的任务和只读适配。
        # 仅比较该入口和语言下已经通过实时授权及完整性检查的任务。
        has_scoped_tasks = any(
            task["item_id"] not in common_items
            for tasks, _ in cleaned_map.values() for task in tasks
        )

        # Build human-readable scope options (never expose raw pipe-delimited keys!)
        scope_options: list[dict[str, Any]] = []
        seen_vals: set[str] = set()
        for k in remaining:
            p = parsed_slices[k]
            opt_val = p[chosen_dim]
            if opt_val in seen_vals:
                continue
            seen_vals.add(opt_val)
            local = validity.for_audience(k)
            raw_items = cleaned_map[k][1]
            # Look for identity / variant / scope label & visual cue
            meta_it = next(
                (
                    it for it in raw_items.values()
                    if isinstance(it, dict)
                    and it.get("item_kind") in (chosen_dim, "identity", "scope")
                    and it.get("item_id") in local.valid_item_ids
                ),
                None,
            )
            meta_pl = sanitize_public_item(
                str(meta_it.get("item_kind") or "identity"),
                meta_it.get("payload") if meta_it else {},
                model_id=pm.id,
                channel=locked_channel,
                item_id=str(meta_it.get("item_id") or "") if meta_it else "",
                authorized_media_ids=local.authorized_media_ids,
                for_trial=for_trial,
                snapshot_id=snap.snapshot_id,
            ) if meta_it else {}
            mids = meta_pl.get("media_ids") if isinstance(meta_pl.get("media_ids"), list) else []
            photo_url = str(meta_pl.get("product_photo_url") or meta_pl.get("photo_url") or "")
            if not photo_url and mids:
                mid0 = str(mids[0])
                if mid0 in local.authorized_media_ids:
                    opt_mqp = {**mqp_base, **{dim: p[dim] for dim in selected_scope}}
                    photo_url = sanitize_public_item(
                        "media", {}, model_id=pm.id, channel=locked_channel, item_id=mid0,
                        authorized_media_ids=local.authorized_media_ids,
                        for_trial=for_trial, snapshot_id=snap.snapshot_id,
                        media_query_params=opt_mqp, trial_audience_key=k if for_trial else None,
                    ).get("public_url", "")
            scope_options.append({
                "dimension": chosen_dim,
                "value": opt_val,
                "variant_key": opt_val,
                "label": str(meta_pl.get("label") or meta_pl.get("variant_label") or meta_pl.get("model_name") or opt_val),
                "visual_cue": str(meta_pl.get("visual_cue") or meta_pl.get("summary") or ""),
                "photo_url": photo_url,
            })

        return {
            "product_id": pm.id,
            "model_code": pm.code,
            "locked_channel": locked_channel,
            "audience_key": None,
            "lang": parsed_slices[remaining[0]]["lang"] if remaining else None,
            "variant": selected_scope["variant"],
            "pack": selected_scope["pack"],
            "spec": selected_scope["spec"],
            "supported_langs": supported_langs,
            "needs_scope_selection": True,
            "needs_variant_selection": True,
            "scope_dimension": chosen_dim,
            "scope_prompt": (_DIM_PROMPTS_EN if effective_lang == "en" else _DIM_PROMPTS).get(
                chosen_dim,
                "Select your product version" if effective_lang == "en" else "请选择你手里的产品版本",
            ),
            "scope_options": scope_options,
            "variant_options": scope_options,
            "scope_matched": scope_matched,
            "variant_matched": scope_matched,
            "common_media_audiences": {
                iid: remaining[0] for iid, it in common_items.items() if it["item_kind"] == "media"
            },
            "tasks": common_tasks,
            "has_scoped_tasks": has_scoped_tasks,
            "items": common_items,
            "support_contact": support_contact,
            "expired_policy_ids": sorted(validity.expired_policy_ids),
        }

    # Resolved cleanly to a single slice (or identical common slices)
    selected_slice_key = remaining[0]
    clean_tasks, clean_items = cleaned_map[selected_slice_key]
    raw_items = (raw_bundle.get(selected_slice_key) or {}).get("items") or {}

    guide_slice = bool(raw_bundle[selected_slice_key].get("guide_targets"))
    if validity.for_audience(selected_slice_key).whole_product_blocked or (not guide_slice and not clean_tasks and any(
        isinstance(v, dict) and v.get("item_kind") == "task" for v in raw_items.values()
    )):
        raise HTTPException(
            status_code=409,
            detail="该渠道下任务核准或授权已失效，已保守停止分发，请联系官方客服",
            headers={"Cache-Control": "no-store"},
        )

    sp = parsed_slices[selected_slice_key]
    return {
        "product_id": pm.id,
        "model_code": pm.code,
        "locked_channel": locked_channel,
        "audience_key": selected_slice_key,
        "lang": sp["lang"],
        "variant": sp["variant"],
        "pack": sp["pack"],
        "spec": sp["spec"],
        "supported_langs": supported_langs,
        "needs_scope_selection": False,
        "needs_variant_selection": False,
        "scope_dimension": None,
        "scope_prompt": "",
        "scope_options": [],
        "variant_options": [],
        "scope_matched": True,
        "variant_matched": True,
        "option_media_ids": [],
        "tasks": clean_tasks,
        "items": clean_items,
        "support_contact": support_contact,
        "expired_policy_ids": sorted(validity.expired_policy_ids),
    }
