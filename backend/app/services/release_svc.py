"""E3 Frozen Release Snapshots (T15), Members (T16), Checks (T17) & Publications (T18)."""
from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
from typing import Any
import uuid

from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.db_models import (
    EvidenceLink,
    ItemRevision,
    Merchant,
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
)
from app.services.knowledge_studio_svc import (
    DEFAULT_REQUIRED_DUTIES,
    _latest_decisions_map,
)
from app.services.official_state_svc import (
    VALID_CHANNELS,
    evaluate_snapshot_live_validity,
    parse_audience_key,
    raise_for_unavailable_state,
    resolve_official_product_state,
    resolve_trusted_channel_and_slice,
    sanitize_public_item,
)
from app.services.source_inbox_svc import activate_reserved_entries, read_private_source_bytes, resolve_entry_to_model
from app.services.lookup_release_svc import active_lookup, advance_lookup, freeze_lookup, lookup_trials, lookup_view

from app.services import guide_directory as guides, guide_manifest
from app.services.guide_trials import advance_guide, guide_pass, guide_trials

RULES_VERSION = 1
RENDERER_VERSION = "v1"
DEFAULT_AUDIENCE_KEY = "STANDARD_DIRECT|zh|default|default|default"
SNAPSHOT_TTL_HOURS = 72
ALLOWED_HUMAN_CHECK_KINDS = frozenset({"human_trial", "sample_sticker"})
ALLOWED_CHECK_RESULTS = frozenset({"pass", "fail", "blocked"})
DISALLOWED_DECISION_ACTIONS = frozenset({"conflict", "reject", "withdraw"})


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _ensure_aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _digest(data: Any) -> str:
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


async def _require_owned_product_and_merchant(
    db: AsyncSession, merchant_id: str, product_id: str
) -> tuple[Merchant, ProductModel]:
    merchant = (
        await db.execute(select(Merchant).where(Merchant.id == merchant_id))
    ).scalar_one_or_none()
    pm = (
        await db.execute(
            select(ProductModel).where(ProductModel.id == product_id, ProductModel.merchant_id == merchant_id)
        )
    ).scalar_one_or_none()
    if merchant is None or pm is None:
        raise HTTPException(status_code=404, detail="机型不存在或无权访问")
    return merchant, pm


async def _check_bindings_still_valid(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    binding_refs: list[dict[str, Any]],
) -> None:
    """Verify every referenced T08 binding is unrevoked and its T07 version is ready."""
    seen: set[tuple[str, int]] = set()
    for br in binding_refs:
        bid = str(br.get("binding_id") or "").strip()
        gr = br.get("grant_rev")
        if not bid or gr is None:
            continue
        key = (bid, int(gr))
        if key in seen:
            continue
        seen.add(key)

        bnd = (
            await db.execute(
                select(SourceBinding).where(
                    SourceBinding.merchant_id == merchant_id,
                    SourceBinding.product_id == product_id,
                    SourceBinding.binding_id == bid,
                    SourceBinding.grant_rev == int(gr),
                )
            )
        ).scalar_one_or_none()
        if bnd is None:
            raise HTTPException(status_code=409, detail=f"引用的原件许可 {bid}@r{gr} 已不存在")
        # Check the LATEST grant_rev for this binding_id as well (revocation on newer rev blocks old grants!)
        latest_bnd = (
            await db.execute(
                select(SourceBinding)
                .where(
                    SourceBinding.merchant_id == merchant_id,
                    SourceBinding.binding_id == bid,
                )
                .order_by(SourceBinding.grant_rev.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if latest_bnd is None or latest_bnd.decision == "revoke":
            raise HTTPException(status_code=409, detail=f"原件许可 {bid} 已被撤销，停止相关候选或正式分发")
        sv = (
            await db.execute(
                select(SourceVersion).where(
                    SourceVersion.merchant_id == merchant_id,
                    SourceVersion.source_id == bnd.source_id,
                    SourceVersion.version_no == bnd.version_no,
                )
            )
        ).scalar_one_or_none()
        if sv is None or sv.ingest_state != "ready":
            raise HTTPException(status_code=409, detail=f"原件版本 {bnd.source_id}@v{bnd.version_no} 已被隔离或不可用")


async def _check_decisions_still_valid(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    decision_ids: list[str],
) -> None:
    """Verify none of the frozen T14 approvals were later withdrawn, rejected, or marked conflicting."""
    clean_ids = [str(d).strip() for d in decision_ids if str(d).strip()]
    if not clean_ids:
        return
    rows = list(
        (
            await db.execute(
                select(ReviewDecision).where(
                    ReviewDecision.merchant_id == merchant_id,
                    ReviewDecision.product_id == product_id,
                    ReviewDecision.decision_id.in_(clean_ids),
                )
            )
        )
        .scalars()
        .all()
    )
    if len(rows) != len(set(clean_ids)):
        raise HTTPException(status_code=409, detail="冻结的核准记录已不完整，请重新构建候选")
    for d in rows:
        latest = (
            await db.execute(
                select(ReviewDecision)
                .where(
                    ReviewDecision.merchant_id == merchant_id,
                    ReviewDecision.product_id == product_id,
                    ReviewDecision.item_id == d.item_id,
                    ReviewDecision.rev == d.rev,
                    ReviewDecision.field_code == d.field_code,
                    ReviewDecision.member_key == d.member_key,
                    ReviewDecision.duty == d.duty,
                )
                .order_by(ReviewDecision.round_no.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if latest is None or latest.action != "approve":
            raise HTTPException(
                status_code=409,
                detail=f"对象 {d.item_id}@r{d.rev} 的 {d.duty} 核准已失效（当前：{latest.action if latest else 'missing'}）",
            )


def _build_required_trials(
    *,
    public_bundle: dict[str, Any],
    slice_keys: list[str],
) -> list[dict[str, Any]]:
    """Generate deterministic mandatory trial checklist per slice/task/path & 5D scope disambiguation."""
    required = lookup_trials(public_bundle, slice_keys)
    required.extend(guide_trials(public_bundle, slice_keys))
    scopes = {key: parse_audience_key(key) for key in slice_keys}
    unknown_case_added: set[tuple[str, ...]] = set()
    for aud in slice_keys:
        parsed = parse_audience_key(aud)
        ch = parsed["channel"]
        sl = public_bundle.get(aud) or {}
        items = sl.get("items") or {}
        guide_ids = guides.member_ids(sl)
        tasks = [it for it in (sl.get("tasks") or [])
                 if isinstance(it, dict) and it.get("item_id") not in guide_ids]
        for task in tasks:
            tid = str(task.get("item_id") or "")
            refs = task.get("refs") or []
            step_ids = [
                str(r["target_id"])
                for r in sorted(refs, key=lambda x: int(x.get("position") or 0))
                if r.get("slot") == "steps" and r.get("target_id") in items
            ]
            safety_ids = [
                str(r["target_id"])
                for r in refs
                if r.get("slot") in ("safety", "safety_warnings") and r.get("target_id") in items
            ]
            payload = task.get("payload") or {}
            task_title = str(payload.get("title") or tid)
            maintenance_mode = payload.get("maintenance_mode")
            if maintenance_mode != "professional":
                required.append({
                    "audience_key": aud,
                    "case_key": f"task:{tid}:success",
                    "path_kind": "success",
                    "task_id": tid,
                    "task_title": task_title,
                    "required_step_ids": step_ids,
                    "requires_safety_ack": bool(safety_ids),
                    "requires_fit_check": maintenance_mode == "self_service",
                    "expected_terminal": "completed",
                    "enforce_zero_external_links": ch == "AMAZON_PURE_SUPPORT",
                })
            required.append({
                "audience_key": aud,
                "case_key": f"task:{tid}:handoff",
                "path_kind": "handoff",
                "task_id": tid,
                "task_title": task_title,
                "required_step_ids": step_ids,
                "min_visited_steps": 1 if step_ids and not maintenance_mode else 0,
                "requires_fit_check": maintenance_mode == "self_service",
                "expected_terminal": "handoff",
                "enforce_zero_external_links": ch == "AMAZON_PURE_SUPPORT",
            })

        if not tasks and not guide_ids and sl.get("lookup"):
            continue
        dimensions = ("variant", "pack", "spec")
        for index, dim in enumerate(dimensions):
            prefix = dimensions[:index]
            group = [
                key for key in slice_keys
                if all(scopes[key][field] == parsed[field] for field in ("channel", "lang", *prefix))
            ]
            if len({scopes[key][dim] for key in group}) <= 1:
                continue
            fingerprints = {
                _digest({
                    iid: {**item, "payload": {k: v for k, v in (item.get("payload") or {}).items() if k != "public_url"}}
                    for iid, item in ((public_bundle.get(key) or {}).get("items") or {}).items()
                })
                for key in group
            }
            if len(fingerprints) <= 1:
                continue
            case_identity = (ch, parsed["lang"], dim, *(parsed[field] for field in prefix))
            if case_identity in unknown_case_added:
                continue
            unknown_case_added.add(case_identity)
            label = {"variant": "款式", "pack": "包装", "spec": "规格"}[dim]
            required.append({
                "audience_key": aud,
                "case_key": "variant:unknown" if dim == "variant" else f"scope:{dim}:unknown",
                "path_kind": "unknown_variant",
                "scope_dimension": dim,
                "task_id": None,
                "task_title": f"未知{label}辨识回退",
                "required_step_ids": [],
                "expected_terminal": "variant_picker",
                "enforce_zero_external_links": ch == "AMAZON_PURE_SUPPORT",
            })
    return required


def _sign_trial_token(
    *, merchant_id: str, product_id: str, snapshot_id: str, manifest_digest: str
) -> str:
    msg = f"{merchant_id}|{product_id}|{snapshot_id}|{manifest_digest}".encode("utf-8")
    key = (settings.app_secret or "akkk-dev-secret").encode("utf-8")
    return hmac.new(key, msg, hashlib.sha256).hexdigest()


def _latest_human_trial_map(checks: list[ReleaseCheck]) -> dict[tuple[str, str], ReleaseCheck]:
    ordered = sorted(checks, key=lambda c: (_ensure_aware(c.checked_at), c.check_id))
    out: dict[tuple[str, str], ReleaseCheck] = {}
    for c in ordered:
        if c.executor_kind == "human_trial":
            out[(c.audience_key, c.case_key)] = c
    return out


async def _find_drifted_selected_heads(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    snap: ReleaseSnapshot,
) -> list[dict[str, Any]]:
    sp = snap.scope_plan or {}
    # Prefer exact per-(audience_key, item_id) selected entries (P0-R7); fallback to selected_dep_heads
    entries = sp.get("selected_dep_entries")
    check_pairs: list[tuple[str | None, str, int]] = []
    if isinstance(entries, list) and entries:
        for e in entries:
            if isinstance(e, dict) and e.get("item_id") and e.get("rev") is not None:
                check_pairs.append((str(e.get("audience_key") or "") or None, str(e["item_id"]), int(e["rev"])))
    else:
        sel_heads = sp.get("selected_dep_heads")
        if not isinstance(sel_heads, dict) or not sel_heads:
            sel_heads = {}
            for s in (sp.get("selected") or []):
                if isinstance(s, dict) and s.get("item_id") and s.get("rev") is not None:
                    sel_heads[str(s["item_id"])] = int(s["rev"])
        for iid, frev in sorted(sel_heads.items()):
            check_pairs.append((None, str(iid), int(frev)))

    if not check_pairs:
        return []
    all_ids = list({iid for _, iid, _ in check_pairs})
    rows = {
        it.item_id: it
        for it in (
            await db.execute(
                select(ProfileItem).where(
                    ProfileItem.merchant_id == merchant_id,
                    ProfileItem.product_id == product_id,
                    ProfileItem.item_id.in_(all_ids),
                )
            )
        )
        .scalars()
        .all()
    }
    drifted: list[dict[str, Any]] = []
    seen_drift: set[tuple[str, int]] = set()
    for aud_k, iid, frozen_rev in check_pairs:
        it = rows.get(iid)
        dk = (iid, frozen_rev)
        if it is None:
            if dk not in seen_drift:
                seen_drift.add(dk)
                drifted.append({"audience_key": aud_k, "item_id": iid, "frozen_rev": frozen_rev, "current_rev": None, "reason": "missing"})
        elif it.archived_at is not None:
            if dk not in seen_drift:
                seen_drift.add(dk)
                drifted.append({"audience_key": aud_k, "item_id": iid, "frozen_rev": frozen_rev, "current_rev": int(it.head_rev), "reason": "archived"})
        elif int(it.head_rev) != frozen_rev:
            if dk not in seen_drift:
                seen_drift.add(dk)
                drifted.append({"audience_key": aud_k, "item_id": iid, "frozen_rev": frozen_rev, "current_rev": int(it.head_rev), "reason": "head_changed"})
    return drifted


def _snapshot_to_dict(snap: ReleaseSnapshot, *, members_count: int = 0, checks: list[ReleaseCheck] | None = None) -> dict[str, Any]:
    return {
        "snapshot_id": snap.snapshot_id,
        "product_id": snap.product_id,
        "base_event_id": snap.base_event_id,
        "base_release_id": snap.base_release_id,
        "built_at_revision": int(snap.built_at_revision),
        "scope_plan": snap.scope_plan or {},
        "policy_epoch": int(snap.policy_epoch),
        "rules_version": int(snap.rules_version),
        "renderer_version": snap.renderer_version,
        "manifest_digest": snap.manifest_digest,
        "members_count": members_count,
        "created_by": snap.created_by,
        "created_at": _iso(snap.created_at),
        "expires_at": _iso(snap.expires_at),
        "expired": _ensure_aware(snap.expires_at) <= _now(),
        "checks": [
            {
                "check_id": c.check_id,
                "audience_key": c.audience_key,
                "case_key": c.case_key,
                "executor_kind": c.executor_kind,
                "actor_id": c.actor_id,
                "result": c.result,
                "observed": c.observed or {},
                "checked_at": _iso(c.checked_at),
            }
            for c in (checks or [])
        ],
    }


def _publication_to_dict(pub: Publication) -> dict[str, Any]:
    return {
        "event_id": pub.event_id,
        "product_id": pub.product_id,
        "action": pub.action,
        "release_no": int(pub.release_no) if pub.release_no is not None else None,
        "snapshot_id": pub.snapshot_id,
        "previous_event_id": pub.previous_event_id,
        "previous_release_id": pub.previous_release_id,
        "operator_id": pub.operator_id,
        "authorized_name": pub.authorized_name,
        "authorization_ref": pub.authorization_ref,
        "statement_version": pub.statement_version,
        "agreed": bool(pub.agreed),
        "manifest_digest": pub.manifest_digest,
        "check_ids": list(pub.check_ids or []),
        "occurred_at": _iso(pub.occurred_at),
        "reason": pub.reason,
        "request_key": pub.request_key,
    }


# =============================================================================
# 1. Build Frozen Candidate Snapshot (T15 + T16 + auto T17)
# =============================================================================


async def create_candidate_snapshot(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    actor_id: str,
    request_key: str,
    base_event_id: str | None,
    selected_items: list[dict[str, Any]],
    audience_keys: list[str] | None = None,
    retain_from_base: bool = True,
    remove_items: list[dict[str, str]] | None = None,
    ttl_hours: int = SNAPSHOT_TTL_HOURS,
) -> dict[str, Any]:
    cleaned_key = (request_key or "").strip()
    if not cleaned_key or len(cleaned_key) > 128:
        raise HTTPException(status_code=400, detail="缺少有效的 request_key")

    merchant, pm = await _require_owned_product_and_merchant(db, merchant_id, product_id)
    req_digest = _digest({
        "product_id": product_id,
        "base_event_id": base_event_id,
        "selected_items": selected_items,
        "audience_keys": audience_keys,
        "retain_from_base": bool(retain_from_base),
        "remove_items": remove_items or [],
    })

    # Idempotency check
    existing = (
        await db.execute(
            select(ReleaseSnapshot).where(
                ReleaseSnapshot.merchant_id == merchant_id,
                ReleaseSnapshot.product_id == product_id,
                ReleaseSnapshot.request_key == cleaned_key,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        if existing.request_digest != req_digest:
            raise HTTPException(status_code=409, detail="同一 request_key 已用于不同的候选构建参数")
        if guides.is_guide_snapshot(existing):
            await _guide_current(db, pm, existing)
            _guide_live(existing, await evaluate_snapshot_live_validity(db, merchant=merchant, pm=pm, snap=existing))
        mc = int(
            (
                await db.execute(
                    select(func.count(ReleaseMember.id)).where(
                        ReleaseMember.merchant_id == merchant_id,
                        ReleaseMember.product_id == product_id,
                        ReleaseMember.snapshot_id == existing.snapshot_id,
                    )
                )
            ).scalar_one()
            or 0
        )
        chk_rows = list(
            (
                await db.execute(
                    select(ReleaseCheck).where(
                        ReleaseCheck.merchant_id == merchant_id,
                        ReleaseCheck.product_id == product_id,
                        ReleaseCheck.snapshot_id == existing.snapshot_id,
                    )
                )
            )
            .scalars()
            .all()
        )
        return {"snapshot": _snapshot_to_dict(existing, members_count=mc, checks=chk_rows), "idempotent_replay": True}

    # Verify base_event_id matches current product pointer
    actual_base = pm.state_event_id
    if (base_event_id or None) != (actual_base or None):
        raise HTTPException(
            status_code=409,
            detail=f"发布基线已变化：当前事件为 {actual_base or '从未发布'}，预期 {base_event_id or '从未发布'}",
        )

    # Find last publish event (for retaining unchanged slices)
    base_pub: Publication | None = None
    if actual_base:
        base_ev = (
            await db.execute(
                select(Publication).where(
                    Publication.merchant_id == merchant_id,
                    Publication.product_id == product_id,
                    Publication.event_id == actual_base,
                )
            )
        ).scalar_one_or_none()
        if base_ev and base_ev.action == "publish":
            base_pub = base_ev

    # Load all items, revisions, refs, evidence, decisions for this product
    items_map = {
        it.item_id: it
        for it in (
            await db.execute(
                select(ProfileItem).where(ProfileItem.merchant_id == merchant_id, ProfileItem.product_id == product_id)
            )
        )
        .scalars()
        .all()
    }
    revs_map = {
        (r.item_id, int(r.rev)): r
        for r in (
            await db.execute(
                select(ItemRevision).where(ItemRevision.merchant_id == merchant_id, ItemRevision.product_id == product_id)
            )
        )
        .scalars()
        .all()
    }
    refs_by_ir: dict[tuple[str, int], list[RevisionRef]] = {}
    for rf in (
        await db.execute(
            select(RevisionRef).where(RevisionRef.merchant_id == merchant_id, RevisionRef.product_id == product_id)
        )
    ).scalars().all():
        refs_by_ir.setdefault((rf.from_id, int(rf.from_rev)), []).append(rf)

    ev_by_ir: dict[tuple[str, int], list[EvidenceLink]] = {}
    for ev in (
        await db.execute(
            select(EvidenceLink).where(EvidenceLink.merchant_id == merchant_id, EvidenceLink.product_id == product_id)
        )
    ).scalars().all():
        ev_by_ir.setdefault((ev.item_id, int(ev.rev)), []).append(ev)

    dec_all = list(
        (
            await db.execute(
                select(ReviewDecision).where(
                    ReviewDecision.merchant_id == merchant_id, ReviewDecision.product_id == product_id
                )
            )
        )
        .scalars()
        .all()
    )
    latest_dec = _latest_decisions_map(dec_all)

    default_slices = [s.strip() for s in (audience_keys or [DEFAULT_AUDIENCE_KEY]) if s and s.strip()]
    if not default_slices:
        default_slices = [DEFAULT_AUDIENCE_KEY]

    # Track current row_revision before computing graph snapshot
    base_row_revision = int(pm.row_revision or 0)

    # Map: audience_key -> {item_id: {"rev": int, "from_selected": bool, "from_retained": bool}}
    slice_members: dict[str, dict[str, dict[str, Any]]] = {}
    retained_members: dict[tuple[str, str], ReleaseMember] = {}
    removed_set = {
        (str(r.get("audience_key") or "").strip(), str(r.get("item_id") or "").strip())
        for r in (remove_items or [])
    }

    # 1) Retain previous published slice members if requested (NEVER pull unrelated drafts!)
    if retain_from_base and base_pub and base_pub.snapshot_id:
        previous = await db.scalar(select(ReleaseSnapshot).where(
            ReleaseSnapshot.merchant_id == merchant_id, ReleaseSnapshot.product_id == product_id,
            ReleaseSnapshot.snapshot_id == base_pub.snapshot_id))
        guides.require(previous is not None, "沿用的基线快照已缺失")
        if guides.is_guide_snapshot(previous):
            guides.require(base_pub.agreed and base_pub.manifest_digest == previous.manifest_digest,
                           "旧版成员来源不可确认")
            # 允许在新选择中剔除撤权根。禁止拿损坏或被篡改的快照作为保留来源。
            base_report = await evaluate_snapshot_live_validity(db, merchant=merchant, pm=pm, snap=previous)
            guides.require(base_report.by_audience, "旧版成员清单不可确认")
        prev_members = list(
            (
                await db.execute(
                    select(ReleaseMember).where(
                        ReleaseMember.merchant_id == merchant_id,
                        ReleaseMember.product_id == product_id,
                        ReleaseMember.snapshot_id == base_pub.snapshot_id,
                    )
                )
            )
            .scalars()
            .all()
        )
        for pmember in prev_members:
            if (pmember.audience_key, pmember.item_id) in removed_set:
                continue
            retained_members[(pmember.audience_key, pmember.item_id)] = pmember
            slice_members.setdefault(pmember.audience_key, {})[pmember.item_id] = {
                "rev": int(pmember.rev),
                "from_selected": False,
                "from_retained": True,
            }

    def _assign_slice_member(aud: str, iid: str, rev_no: int, *, src_is_selected: bool) -> None:
        m = slice_members.setdefault(aud, {})
        existing_entry = m.get(iid)
        if existing_entry is not None:
            ex_rev = int(existing_entry["rev"])
            if ex_rev != rev_no:
                raise HTTPException(
                    status_code=422,
                    detail=f"切片 {aud} 内共享对象 {iid} 引用了冲突修订：r{ex_rev} 与 r{rev_no}，已阻止构建",
                )
            if src_is_selected:
                existing_entry["from_selected"] = True
            else:
                existing_entry["from_retained"] = True
            return
        m[iid] = {
            "rev": rev_no,
            "from_selected": bool(src_is_selected),
            "from_retained": not bool(src_is_selected),
        }

    # 2) Place explicitly selected items into their slices (allow overriding retained items!)
    explicit_pairs: list[tuple[str, str, int]] = []
    for sel in selected_items:
        iid = str(sel.get("item_id") or "").strip()
        if iid not in items_map:
            raise HTTPException(status_code=422, detail=f"所选对象 {iid} 不存在或不属于当前机型")
        rev_no = int(sel.get("rev") if sel.get("rev") is not None else items_map[iid].head_rev)
        if (iid, rev_no) not in revs_map:
            raise HTTPException(status_code=422, detail=f"所选对象修订 {iid}@r{rev_no} 不存在")
        targets = [s.strip() for s in (sel.get("audience_keys") or default_slices) if s and s.strip()]
        if guides.meta(revs_map[iid, rev_no]):
            if (not sel.get("audience_keys") or len(targets) != 1 or type(sel.get("rev")) is not int
                    or any(i == iid for _, i, _ in explicit_pairs)):
                raise HTTPException(422, "请选择唯一指南及核准修订和范围")
        for aud in targets:
            prev = slice_members.get(aud, {}).get(iid)
            if prev is not None and not prev["from_selected"] and int(prev["rev"]) != rev_no:
                # Replacing retained revision with explicitly selected revision
                slice_members[aud][iid] = {"rev": rev_no, "from_selected": True, "from_retained": False}
            elif prev is not None and prev["from_selected"] and int(prev["rev"]) != rev_no:
                raise HTTPException(
                    status_code=422,
                    detail=f"切片 {aud} 内重复选择对象 {iid} 的不同修订：r{prev['rev']} 与 r{rev_no}",
                )
            else:
                slice_members.setdefault(aud, {})[iid] = {
                    "rev": rev_no,
                    "from_selected": True,
                    "from_retained": bool(prev["from_retained"]) if prev is not None else False,
                }
            explicit_pairs.append((aud, iid, rev_no))

    # 从已发布的同一查询切换时，旧的私有依赖不作为独立入口保留。
    for aud, members in list(slice_members.items()):
        for iid, info in list(members.items()):
            ir = revs_map[iid, info["rev"]]
            info_g = guides.meta(ir)
            if info_g:
                if info["from_selected"] and (iid != info_g.get("root") or ir.rev != items_map[iid].head_rev
                                              or (aud, iid) in removed_set):
                    raise HTTPException(422, "只能按当前根修订选择整项指南，不能单选步骤或重复移除")
                if iid != info_g.get("root"):
                    # 移除、替换或保留根，都从其 T12 精确引用重建，旧子件不作为独立内容。
                    del members[iid]
                elif info_g.get("scope") != aud:
                    raise HTTPException(422, "指南范围与原件、核准范围不一致")
                continue
            if not ir.payload.get("lookup_kind"):
                continue
            if items_map[iid].item_kind != "presentation":
                if not info["from_selected"]:
                    del members[iid]
            elif info["from_selected"]:
                if ir.payload.get("audience_key") != aud:
                    raise HTTPException(422, "适配入口与原表核准范围不符")
                for ref in refs_by_ir.get((iid, ir.rev), []):
                    if (aud, ref.target_id) in removed_set:
                        raise HTTPException(422, "不可移除适配查询的必要依赖")
        if not members:
            del slice_members[aud]
    if not slice_members:
        raise HTTPException(status_code=422, detail="候选快照不能为空，请至少选择一个已核准对象")

    from app.services.merchant_svc import check_channel_ceiling
    for aud in slice_members:
        check_channel_ceiling(merchant, aud.split("|", 1)[0])

    # 3) Expand all dependency & navigation refs preserving ROOT provenance (P0-R7)!
    # Selected roots run with src_is_selected=True; retained-only roots stay pinned to old published revisions!
    for aud in sorted(slice_members.keys()):
        queue = deque([
            (iid, int(info["rev"]), bool(info["from_selected"]))
            for iid, info in slice_members[aud].items()
        ])
        seen_expanded: set[tuple[str, int, bool]] = set()
        while queue:
            iid, rev_no, src_is_selected = queue.popleft()
            if (iid, rev_no, src_is_selected) in seen_expanded:
                continue
            seen_expanded.add((iid, rev_no, src_is_selected))
            for rf in refs_by_ir.get((iid, rev_no), []):
                tid = rf.target_id
                if tid not in items_map:
                    raise HTTPException(status_code=422, detail=f"切片 {aud} 中 {iid}@r{rev_no} 引用了不存在的目标 {tid}")
                if src_is_selected:
                    trev = int(rf.target_rev) if rf.target_rev is not None else int(items_map[tid].head_rev)
                else:
                    # Retained-only root: pin to previously published revision first, NEVER pull newer draft head!
                    if (aud, tid) in retained_members:
                        trev = int(retained_members[(aud, tid)].rev)
                    elif rf.target_rev is not None:
                        trev = int(rf.target_rev)
                    else:
                        trev = int(items_map[tid].head_rev)
                if trev <= 0 or (tid, trev) not in revs_map:
                    raise HTTPException(status_code=422, detail=f"切片 {aud} 引用目标 {tid}@r{trev} 不存在")
                if guides.meta(revs_map[iid, rev_no]) or guides.meta(revs_map[tid, trev]):
                    if (rf.target_rev != trev or (aud, tid) in removed_set
                            or (src_is_selected and trev != items_map[tid].head_rev)
                            or (not src_is_selected and (aud, tid) not in retained_members)):
                        raise HTTPException(409, "指南依赖已被移除、替换或不属于原发布版本")
                prev_info = slice_members[aud].get(tid)
                enqueue = prev_info is None or (src_is_selected and not prev_info["from_selected"])
                _assign_slice_member(aud, tid, trev, src_is_selected=src_is_selected)
                if enqueue:
                    queue.append((tid, trev, src_is_selected))

    # 4) Validate approvals, task completeness, and source bindings for every member
    all_binding_refs: list[dict[str, Any]] = []
    all_decision_ids: list[str] = []
    blockers: list[dict[str, Any]] = []
    public_bundle: dict[str, Any] = {}
    routing_bundle: dict[str, Any] = {}
    media_manifest: dict[str, Any] = {"items": []}
    member_rows_to_insert: list[dict[str, Any]] = []

    # Load latest grant_rev per binding_id so NEW candidates freeze current valid grant baseline (P0-R3)
    all_b_rows = list(
        (
            await db.execute(
                select(SourceBinding).where(SourceBinding.merchant_id == merchant_id).order_by(SourceBinding.grant_rev.asc())
            )
        )
        .scalars()
        .all()
    )
    latest_grant_rev_by_bid: dict[str, int] = {}
    for br_row in all_b_rows:
        latest_grant_rev_by_bid[br_row.binding_id] = max(
            int(br_row.grant_rev), latest_grant_rev_by_bid.get(br_row.binding_id, 0)
        )

    for aud in sorted(slice_members.keys()):
        members = slice_members[aud]
        aud_items_out: dict[str, Any] = {}
        aud_tasks_out: list[dict[str, Any]] = []
        aud_routes_out: list[dict[str, Any]] = []

        for iid in sorted(members.keys()):
            mem_info = members[iid]
            rev_no = int(mem_info["rev"])
            from_sel = bool(mem_info["from_selected"])
            from_ret = bool(mem_info["from_retained"])
            origin = "updated" if (from_sel and from_ret) else ("new" if from_sel else "retained")
            it = items_map[iid]
            ir = revs_map[(iid, rev_no)]
            # 通用冻结路径同样受新版指南写权限约束，包括沿用旧版的成员。
            if "gi1" in (ir.field_state or {}) and not guides.release_enabled():
                raise HTTPException(422, "该指南仍为私稿，当前版本尚不支持新版指南试走与签发")
            ir_refs = sorted(refs_by_ir.get((iid, rev_no), []), key=lambda r: (r.slot, int(r.position)))
            ir_evs = ev_by_ir.get((iid, rev_no), [])
            retained = retained_members.get((aud, iid)) if origin == "retained" else None

            # Check mandatory duties on T14 for this exact (iid, rev_no)
            req_duties = list(DEFAULT_REQUIRED_DUTIES.get(it.item_kind, ("tech",)))
            item_decs = [
                d for (di, dr, _fc, _mk, _dt), d in latest_dec.items()
                if di == iid and dr == rev_no
            ]
            by_duty: dict[str, list[ReviewDecision]] = {}
            for d in item_decs:
                by_duty.setdefault(d.duty, []).append(d)

            item_dec_ids: list[str] = []
            missing_duties: list[str] = []
            bad_duties: list[str] = []
            for duty in req_duties:
                dlist = sorted(by_duty.get(duty, []), key=lambda x: x.created_at, reverse=True)
                if not dlist:
                    missing_duties.append(duty)
                    continue
                top = dlist[0]
                if top.action in DISALLOWED_DECISION_ACTIONS:
                    bad_duties.append(f"{duty}:{top.action}")
                elif top.action == "approve":
                    item_dec_ids.append(top.decision_id)
                else:
                    missing_duties.append(duty)

            if missing_duties or bad_duties:
                blockers.append({
                    "audience_key": aud,
                    "item_id": iid,
                    "rev": rev_no,
                    "item_kind": it.item_kind,
                    "missing_duties": missing_duties,
                    "invalid_duties": bad_duties,
                })

            # Task completeness check
            if it.item_kind == "task":
                step_refs = [r for r in ir_refs if r.slot == "steps"]
                exit_refs = [r for r in ir_refs if r.slot == "failure_exit"]
                if not step_refs and ir.payload.get("maintenance_mode") != "professional":
                    blockers.append({"audience_key": aud, "item_id": iid, "rev": rev_no, "reason": "任务缺少操作步骤"})
                if not exit_refs:
                    blockers.append({"audience_key": aud, "item_id": iid, "rev": rev_no, "reason": "任务缺少失败交接出口"})

            # Collect binding refs from evidence and media revisions, pinning LATEST valid grant_rev (P0-R3)
            item_binding_refs: list[dict[str, Any]] = []
            def grant_rev(binding_id: str, original: int) -> int:
                if guides.meta(ir):
                    return original
                if retained:
                    return next(
                        (int(ref["grant_rev"]) for ref in (retained.binding_refs or []) if ref["binding_id"] == binding_id),
                        original,
                    )
                return latest_grant_rev_by_bid.get(binding_id, original)

            seen_item_bids: set[str] = set()
            for ev in ir_evs:
                if ev.binding_id and ev.grant_rev is not None and ev.binding_id not in seen_item_bids:
                    seen_item_bids.add(ev.binding_id)
                    eff_gr = grant_rev(ev.binding_id, int(ev.grant_rev))
                    item_binding_refs.append({"binding_id": ev.binding_id, "grant_rev": eff_gr})
            if ir.origin_binding_id and ir.origin_grant_rev is not None and ir.origin_binding_id not in seen_item_bids:
                seen_item_bids.add(ir.origin_binding_id)
                eff_gr = grant_rev(ir.origin_binding_id, int(ir.origin_grant_rev))
                item_binding_refs.append({"binding_id": ir.origin_binding_id, "grant_rev": eff_gr})
            if ir.copy_binding_id and ir.copy_grant_rev is not None:
                eff_gr = grant_rev(ir.copy_binding_id, int(ir.copy_grant_rev))
                if ir.copy_binding_id not in seen_item_bids:
                    seen_item_bids.add(ir.copy_binding_id)
                    item_binding_refs.append({"binding_id": ir.copy_binding_id, "grant_rev": eff_gr})
                media_manifest["items"].append({
                    "item_id": iid,
                    "rev": rev_no,
                    "copy_binding_id": ir.copy_binding_id,
                    "copy_grant_rev": eff_gr,
                })

            if retained:
                item_dec_ids = list(retained.decision_ids or [])

            all_binding_refs.extend(item_binding_refs)
            all_decision_ids.extend(item_dec_ids)

            basis_digest = _digest({
                "item_id": iid,
                "rev": rev_no,
                "payload": ir.payload,
                "refs": [(r.slot, r.target_id, r.target_rev, r.position) for r in ir_refs],
                "decisions": sorted(item_dec_ids),
            })

            member_rows_to_insert.append({
                "audience_key": aud,
                "item_id": iid,
                "rev": rev_no,
                "origin": origin,
                "decision_ids": sorted(set(item_dec_ids)),
                "binding_refs": item_binding_refs,
                "basis_digest": basis_digest,
                "interaction_key": iid if it.item_kind in ("task", "fault") else None,
            })

            # Store strictly whitelisted public payload (never leak internal_note / private keys!)
            aud_parsed = parse_audience_key(aud)
            eff_ch = aud_parsed["channel"] if aud_parsed["channel"] in VALID_CHANNELS else "STANDARD_DIRECT"
            clean_pl = sanitize_public_item(
                it.item_kind,
                ir.payload or {},
                model_id=product_id,
                channel=eff_ch,
                item_id=iid,
            )
            if it.item_kind == "task":
                # Guarantee step_ids / safety_ids are exposed consistently on task payload
                step_order = [
                    r.target_id for r in ir_refs if r.slot == "steps"
                ]
                safety_order = [
                    r.target_id for r in ir_refs if r.slot in ("safety", "safety_warnings")
                ]
                if step_order:
                    clean_pl["step_ids"] = step_order
                if safety_order:
                    clean_pl["safety_ids"] = safety_order
                if "scene" not in clean_pl:
                    clean_pl["scene"] = str((ir.payload or {}).get("scene") or "operation")

            if guides.meta(ir):
                clean_pl["guide_kind"] = ir.payload["guide_kind"]
            item_public = {
                "item_id": iid,
                "item_kind": it.item_kind,
                "rev": rev_no,
                "payload": clean_pl,
                "refs": [
                    {"slot": r.slot, "target_id": r.target_id, "target_rev": r.target_rev, "role": r.role, "position": int(r.position)}
                    for r in ir_refs
                ],
            }
            aud_items_out[iid] = item_public
            if it.item_kind == "task":
                aud_tasks_out.append(item_public)
                aud_routes_out.append({"target_id": iid, "title": clean_pl.get("title") or it.stable_key})

        public_bundle[aud] = {
            "audience_key": aud,
            "tasks": aud_tasks_out,
            "items": aud_items_out,
        }
        targets = guides.freeze_guides(aud, members, items_map, revs_map, refs_by_ir, ev_by_ir)
        if targets:
            public_bundle[aud]["guide_targets"] = targets
        lookup = freeze_lookup(aud, members, items_map, revs_map, refs_by_ir)
        if lookup:
            public_bundle[aud]["lookup"] = lookup
            aud_routes_out.append({"target_id": lookup["item_id"], "title": lookup["title"], "kind": "lookup"})
        routing_bundle[aud] = {"routes": aud_routes_out}

    if blockers:
        raise HTTPException(
            status_code=422,
            detail=f"候选快照存在 {len(blockers)} 项阻断缺口（未核准或任务不完整），请补齐后再冻结",
        )

    # Verify all referenced T08 bindings are currently usable & unrevoked
    await _check_bindings_still_valid(
        db, merchant_id=merchant_id, product_id=product_id, binding_refs=all_binding_refs
    )

    sorted_slices = sorted(slice_members.keys())
    required_trials = _build_required_trials(public_bundle=public_bundle, slice_keys=sorted_slices)

    # Separate selected+dependency entries from retained-only entries per (audience_key, item_id) (P0-R7)!
    selected_dep_entries: list[dict[str, Any]] = []
    selected_dep_heads: dict[str, int] = {}
    retained_heads: dict[str, int] = {}
    for m in member_rows_to_insert:
        if m["origin"] == "retained":
            retained_heads.setdefault(m["item_id"], int(m["rev"]))
        else:
            selected_dep_entries.append({
                "audience_key": m["audience_key"],
                "item_id": m["item_id"],
                "rev": int(m["rev"]),
            })
            selected_dep_heads[m["item_id"]] = int(m["rev"])

    permit_manifest = {
        "policy_epoch": int(merchant.policy_epoch or 1),
        "binding_refs": all_binding_refs,
        "decision_ids": sorted(set(all_decision_ids)),
    }
    manifest_digest = _digest({
        "product_id": product_id,
        "base_event_id": actual_base,
        "rules_version": RULES_VERSION,
        "policy_epoch": int(merchant.policy_epoch or 1),
        "public_bundle": public_bundle,
        "routing_bundle": routing_bundle,
        "media_manifest": media_manifest,
        "permit_manifest": permit_manifest,
        "required_trials": required_trials,
    })

    snap_id = f"snp_{uuid.uuid4().hex[:16]}"
    now = _now()
    expires_at = now + timedelta(hours=max(1, ttl_hours))
    scope_plan = {
        "slices": sorted_slices,
        "selected": [{"audience_key": a, "item_id": i, "rev": r} for a, i, r in explicit_pairs],
        "removed": [{"audience_key": a, "item_id": i} for a, i in sorted(removed_set)],
        "retained_from_event_id": base_pub.event_id if (retain_from_base and base_pub) else None,
        "selected_dep_entries": selected_dep_entries,
        "selected_dep_heads": selected_dep_heads,
        "retained_heads": retained_heads,
        "required_trials": required_trials,
        "base_row_revision": base_row_revision,
    }
    expected_heads = {
        f"{m['audience_key']}:{m['item_id']}": m["rev"] for m in member_rows_to_insert
    }

    try:
        snap = ReleaseSnapshot(
            snapshot_id=snap_id,
            merchant_id=merchant_id,
            product_id=product_id,
            base_event_id=actual_base,
            base_release_id=base_pub.event_id if base_pub else None,
            built_at_revision=int(pm.draft_revision or 0),
            scope_plan=scope_plan,
            expected_heads=expected_heads,
            policy_epoch=int(merchant.policy_epoch or 1),
            rules_version=RULES_VERSION,
            renderer_version=RENDERER_VERSION,
            manifest_digest=manifest_digest,
            public_bundle=public_bundle,
            routing_bundle=routing_bundle,
            media_manifest=media_manifest,
            permit_manifest=permit_manifest,
            created_by=actor_id,
            created_at=now,
            expires_at=expires_at,
            request_key=cleaned_key,
            request_digest=req_digest,
        )
        if guides.is_guide_snapshot(snap):
            manifest_digest = guide_manifest.seal(snap, member_rows_to_insert, items_map, revs_map, refs_by_ir, ev_by_ir)
        db.add(snap)
        await db.flush()

        for m in member_rows_to_insert:
            db.add(
                ReleaseMember(
                    id=f"rm_{uuid.uuid4().hex[:20]}",
                    merchant_id=merchant_id,
                    product_id=product_id,
                    snapshot_id=snap_id,
                    audience_key=m["audience_key"],
                    item_id=m["item_id"],
                    rev=m["rev"],
                    use_mask="public_view",
                    origin=m["origin"],
                    decision_ids=m["decision_ids"],
                    binding_refs=m["binding_refs"],
                    basis_digest=m["basis_digest"],
                    interaction_key=m["interaction_key"],
                )
            )

        auto_checks: list[ReleaseCheck] = []
        for aud in sorted(slice_members.keys()):
            chk = ReleaseCheck(
                check_id=f"chk_{uuid.uuid4().hex[:16]}",
                merchant_id=merchant_id,
                product_id=product_id,
                snapshot_id=snap_id,
                manifest_digest=manifest_digest,
                audience_key=aud,
                case_key="auto_integrity_and_approvals",
                executor_kind="system_auto",
                actor_id="system",
                result="pass",
                observed={"members_checked": len(slice_members[aud]), "policy_epoch": int(merchant.policy_epoch or 1)},
                checked_at=now,
                rules_version=RULES_VERSION,
                request_key=f"auto:{snap_id}:{aud}",
                request_digest=_digest({"snap": snap_id, "aud": aud, "auto": True}),
            )
            db.add(chk)
            auto_checks.append(chk)

        if guides.is_guide_snapshot(snap) or any(sl.get("lookup") for sl in public_bundle.values()):
            await db.flush()
            report = await evaluate_snapshot_live_validity(db, merchant=merchant, pm=pm, snap=snap)
            if guides.is_guide_snapshot(snap):
                _guide_live(snap, report)
            for aud, sl in public_bundle.items():
                if sl.get("lookup") and not active_lookup(sl["lookup"], report.for_audience(aud)):
                    raise HTTPException(422, "识别图展示许可、适配依据或回执已失效，不能生成试走版本")
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="候选构建并发冲突，请查询原请求键或重试") from exc
    except Exception:
        await db.rollback()
        raise

    return {
        "snapshot": _snapshot_to_dict(snap, members_count=len(member_rows_to_insert), checks=auto_checks),
        "idempotent_replay": False,
    }


# =============================================================================
# 2. Read Candidates, Preview & Record Human/Sample Checks (T17)
# =============================================================================


async def list_candidates(
    db: AsyncSession, *, merchant_id: str, product_id: str
) -> list[dict[str, Any]]:
    await _require_owned_product_and_merchant(db, merchant_id, product_id)
    snaps = list(
        (
            await db.execute(
                select(ReleaseSnapshot)
                .where(ReleaseSnapshot.merchant_id == merchant_id, ReleaseSnapshot.product_id == product_id)
                .order_by(ReleaseSnapshot.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    if not snaps:
        return []
    # 按本店本机型聚合，历史越长也无需逐个候选再查两次。
    counts = dict((await db.execute(
        select(ReleaseMember.snapshot_id, func.count(ReleaseMember.id))
        .where(ReleaseMember.merchant_id == merchant_id, ReleaseMember.product_id == product_id)
        .group_by(ReleaseMember.snapshot_id)
    )).all())
    grouped: dict[str, list[ReleaseCheck]] = {}
    for check in (await db.scalars(
        select(ReleaseCheck).where(ReleaseCheck.merchant_id == merchant_id, ReleaseCheck.product_id == product_id)
        .order_by(ReleaseCheck.checked_at, ReleaseCheck.check_id)
    )).all():
        grouped.setdefault(check.snapshot_id, []).append(check)
    out: list[dict[str, Any]] = []
    for sn in snaps:
        summary = _snapshot_to_dict(sn, members_count=counts.get(sn.snapshot_id, 0), checks=grouped.get(sn.snapshot_id))
        if guides.is_guide_snapshot(sn):
            # 历史列表不执行正文回放。真实试走内容必须重新调用受控 preview。
            summary["scope_plan"] = {"slices": list((sn.scope_plan or {}).get("slices", []))}
            summary["checks"] = [{**c, "observed": {}} for c in summary["checks"]]
        out.append(summary)
    return out


async def _guide_current(db, pm, snap, *, serial=False):
    if not guides.is_guide_snapshot(snap):
        return
    guides.require(guides.release_enabled(), "新版指南尚未开放试走与签发")
    if serial:
        # 按候选串行化事件、登记和签发。SQLite 使用同值 UPDATE 取得写锁。
        where = (ReleaseSnapshot.merchant_id == pm.merchant_id, ReleaseSnapshot.product_id == pm.id,
                 ReleaseSnapshot.snapshot_id == snap.snapshot_id,
                 ReleaseSnapshot.manifest_digest == snap.manifest_digest)
        if db.get_bind().dialect.name == "sqlite":
            await db.execute(update(ReleaseSnapshot).where(*where).values(
                manifest_digest=ReleaseSnapshot.manifest_digest).execution_options(synchronize_session=False))
        locked = await db.scalar(select(ReleaseSnapshot).where(*where).with_for_update()
                                 .execution_options(populate_existing=True))
        guides.require(locked is not None, "试走候选已经改变")
        await db.refresh(pm)
    guides.require(_ensure_aware(snap.expires_at) > _now() and snap.rules_version == RULES_VERSION
                   and snap.renderer_version == RENDERER_VERSION
                   and (pm.state_event_id or None) == (snap.base_event_id or None),
                   "试走候选已过期、换版或基线改变")
    drift = await _find_drifted_selected_heads(db, merchant_id=pm.merchant_id, product_id=pm.id, snap=snap)
    guides.require(not drift, "选中对象或引用修订已变化，请重新冻结")
    try:
        cases = _build_required_trials(public_bundle=snap.public_bundle, slice_keys=sorted(snap.public_bundle))
        guides.require(cases and any(c["path_kind"].startswith("guide_") for c in cases)
                       and cases == snap.scope_plan.get("required_trials"), "指南必测项不匹配")
    except (KeyError, TypeError, AttributeError, IndexError, ValueError) as exc:
        raise HTTPException(409, "指南必测项损坏") from exc


def _guide_live(snap, validity):
    if guides.is_guide_snapshot(snap):
        guides.require(not validity.whole_product_blocked and not validity.invalid_items
                       and set(snap.public_bundle) == set(validity.by_audience),
                       "候选有成员失效，请重新核对选择范围及许可")


def _check_session_deadline(session, *, at=None):
    try:
        end = datetime.fromisoformat(session.observed["expires_at"].replace("Z", "+00:00"))
        start = datetime.fromisoformat(session.observed["events"][0]["at"].replace("Z", "+00:00"))
        return (start.tzinfo is not None and end.tzinfo is not None
                and start <= (at or _now()) < end <= start + timedelta(hours=TRIAL_SESSION_TTL_HOURS))
    except (KeyError, TypeError, ValueError, IndexError, AttributeError, OverflowError):
        return False


async def pending_guide_trial(db: AsyncSession, merchant: Merchant, pm: ProductModel, actor_id: str):
    """只提示本人本版最近一次冻结。打开时仍须走完整的 preview 实时门禁。"""
    if not guides.release_enabled():
        return None
    snap = await db.scalar(
        select(ReleaseSnapshot).where(
            ReleaseSnapshot.merchant_id == merchant.id, ReleaseSnapshot.product_id == pm.id,
            ReleaseSnapshot.created_by == actor_id, ReleaseSnapshot.base_event_id == pm.state_event_id,
            ReleaseSnapshot.built_at_revision == pm.draft_revision,
            ReleaseSnapshot.policy_epoch == int(merchant.policy_epoch or 1),
            ReleaseSnapshot.expires_at > _now(), ReleaseSnapshot.rules_version == RULES_VERSION,
            ReleaseSnapshot.renderer_version == RENDERER_VERSION,
        ).order_by(ReleaseSnapshot.created_at.desc(), ReleaseSnapshot.snapshot_id.desc()).limit(1)
    )
    if not snap or not guides.is_guide_snapshot(snap):
        return None
    try:
        await _guide_current(db, pm, snap)
        validity = await evaluate_snapshot_live_validity(
            db, merchant=merchant, pm=pm, snap=snap, require_all_members_valid=False)
        _guide_live(snap, validity)
    except HTTPException as exc:
        if exc.status_code not in (403, 404, 409, 410, 422, 423):
            raise
        return None
    cases = snap.scope_plan["required_trials"]
    checks = (await db.scalars(select(ReleaseCheck).where(
        ReleaseCheck.merchant_id == merchant.id, ReleaseCheck.product_id == pm.id,
        ReleaseCheck.snapshot_id == snap.snapshot_id, ReleaseCheck.executor_kind == "human_trial"
    ))).all()
    latest = _latest_human_trial_map(checks)
    passed = sum(1 for c in cases if (row := latest.get((c["audience_key"], c["case_key"])))
                 and row.result == "pass")
    return {"snapshot_id": snap.snapshot_id, "total": len(cases), "passed": passed,
            "created_at": _iso(snap.created_at), "expires_at": _iso(snap.expires_at)}


async def preview_candidate(
    db: AsyncSession, *, merchant_id: str, product_id: str, snapshot_id: str, compact: bool = False
) -> dict[str, Any]:
    merchant, pm = await _require_owned_product_and_merchant(db, merchant_id, product_id)
    snap = (
        await db.execute(
            select(ReleaseSnapshot).where(
                ReleaseSnapshot.merchant_id == merchant_id,
                ReleaseSnapshot.product_id == product_id,
                ReleaseSnapshot.snapshot_id == snapshot_id,
            )
        )
    ).scalar_one_or_none()
    if snap is None:
        raise HTTPException(status_code=404, detail="候选快照不存在或无权访问")
    await _guide_current(db, pm, snap)
    # 向导每完成一次检查会重读清单。精简模式只取人工结果，场景视图在启动试走会话时再生成。
    chks = list(
        (
            await db.execute(
                select(ReleaseCheck)
                .where(
                    ReleaseCheck.merchant_id == merchant_id,
                    ReleaseCheck.product_id == product_id,
                    ReleaseCheck.snapshot_id == snapshot_id,
                    ReleaseCheck.executor_kind == "human_trial" if compact else True,
                )
                .order_by(ReleaseCheck.checked_at.asc(), ReleaseCheck.check_id.asc())
            )
        )
        .scalars()
        .all()
    )
    sp = snap.scope_plan or {}
    req_trials = sp.get("required_trials")
    if not isinstance(req_trials, list) or not req_trials:
        req_trials = _build_required_trials(
            public_bundle=snap.public_bundle or {},
            slice_keys=sorted((snap.public_bundle or {}).keys()),
        )
    latest_human = _latest_human_trial_map(chks)
    trials_with_status: list[dict[str, Any]] = []
    for rc in req_trials:
        key = (str(rc.get("audience_key") or ""), str(rc.get("case_key") or ""))
        chk = latest_human.get(key)
        trials_with_status.append({
            **rc,
            "latest_result": chk.result if chk else "missing",
            "latest_check_id": chk.check_id if chk else None,
            "latest_checked_at": _iso(chk.checked_at) if chk else None,
        })

    stale_items = await _find_drifted_selected_heads(
        db, merchant_id=merchant_id, product_id=product_id, snap=snap
    )
    validity = await evaluate_snapshot_live_validity(
        db, merchant=merchant, pm=pm, snap=snap, require_all_members_valid=False
    )

    _guide_live(snap, validity)
    # Render each slice using the exact same whitelist sanitizer used for real consumers.
    trial_slices: dict[str, Any] = {}
    for aud in sorted((snap.public_bundle or {}).keys()):
        if guides.is_guide_snapshot(snap):
            view = _build_case_trial_view(pm=pm, merchant=merchant, snap=snap, validity=validity,
                                          req_case={"audience_key": aud, "path_kind": "preview"})
            trial_slices[aud] = {**view, "channel": view["locked_channel"]}
            continue
        raw_sl = (snap.public_bundle or {}).get(aud) or {}
        parsed = parse_audience_key(aud)
        eff_ch = parsed["channel"] if parsed["channel"] in VALID_CHANNELS else "STANDARD_DIRECT"
        raw_items = raw_sl.get("items") or {}
        clean_items: dict[str, Any] = {}
        clean_tasks: list[dict[str, Any]] = []
        for iid, raw_it in raw_items.items():
            if not isinstance(raw_it, dict):
                continue
            ik = str(raw_it.get("item_kind") or "")
            pl = sanitize_public_item(
                ik,
                raw_it.get("payload") or {},
                model_id=product_id,
                channel=eff_ch,
                item_id=iid,
                authorized_media_ids=validity.for_audience(aud).authorized_media_ids,
                for_trial=True,
                snapshot_id=snapshot_id,
                trial_audience_key=aud,
            )
            if ik == "media" and not pl:
                continue
            entry = {
                "item_id": iid,
                "item_kind": ik,
                "rev": int(raw_it.get("rev") or 1),
                "payload": pl,
                "refs": [
                    {"slot": str(r.get("slot") or ""), "target_id": str(r.get("target_id") or ""), "position": int(r.get("position") or 0)}
                    for r in (raw_it.get("refs") or [])
                    if isinstance(r, dict)
                ],
            }
            clean_items[iid] = entry
            if ik == "task":
                clean_tasks.append(entry)
        trial_slices[aud] = {
            "audience_key": aud,
            "channel": eff_ch,
            "lang": parsed["lang"],
            "variant": parsed["variant"],
            "pack": parsed["pack"],
            "spec": parsed["spec"],
            "tasks": clean_tasks,
            "items": clean_items,
        }

    case_views: dict[str, Any] = {}
    for rc in ([] if compact else trials_with_status):
        key = f"{rc['audience_key']}::{rc['case_key']}"
        try:
            case_views[key] = _build_case_trial_view(
                pm=pm, merchant=merchant, snap=snap, validity=validity, req_case=rc
            )
        except HTTPException as exc:
            case_views[key] = {"error": str(exc.detail), "status": exc.status_code}

    return {
        "preview_mode": "FROZEN_CANDIDATE_TRIAL",
        "side_effects": False,
        "snapshot": _snapshot_to_dict(snap, checks=[] if compact else chks),
        "trial_token": _sign_trial_token(
            merchant_id=merchant_id,
            product_id=product_id,
            snapshot_id=snapshot_id,
            manifest_digest=snap.manifest_digest,
        ),
        "required_trials": trials_with_status,
        "stale_items": stale_items,
        "invalid_items": validity.invalid_items,
        "slices": trial_slices,
        "case_views": case_views,
        "public_bundle": {} if compact else {
            aud: {"audience_key": aud, "tasks": sl["tasks"], "items": sl["items"],
                  **({"directory": sl["directory"]} if "directory" in sl else {})}
            for aud, sl in trial_slices.items()
        },
    }


# =============================================================================
# 2b. Server-Persisted Trial Session State Machine (T17 executor_kind="trial_session")
# =============================================================================

TRIAL_SESSION_TTL_HOURS = 2


def _build_case_trial_view(
    *,
    pm: ProductModel,
    merchant: Merchant,
    snap: ReleaseSnapshot,
    validity: Any,
    req_case: dict[str, Any],
    scope_choices: dict[str, str] | None = None,
) -> dict[str, Any]:
    c_aud = str(req_case.get("audience_key") or "")
    parsed = parse_audience_key(c_aud)
    eff_ch = parsed["channel"] if parsed["channel"] in VALID_CHANNELS else "STANDARD_DIRECT"
    is_unknown_case = req_case.get("path_kind") == "unknown_variant"
    if req_case.get("path_kind", "").startswith("lookup_"):
        row = snap.public_bundle[c_aud].get("lookup")
        if not row or not active_lookup(row, validity.for_audience(c_aud)):
            raise HTTPException(409, "适配试走依据已失效")
        if req_case["path_kind"] != "lookup_answer":
            # 未识别和已试失败按同一渠道、语言的整组面板试走。
            for aud, data in snap.public_bundle.items():
                scope = parse_audience_key(aud)
                if (data.get("lookup") and scope["channel"] == eff_ch and scope["lang"] == parsed["lang"]
                        and not active_lookup(data["lookup"], validity.for_audience(aud))):
                    raise HTTPException(409, "面板目录的核准或许可已变化，请重新生成候选")
        view = lookup_view(
            pm=pm, merchant=merchant, snap=snap, validity=validity, channel=eff_ch,
            lang=parsed["lang"], trial=True, pack=parsed["pack"], spec=parsed["spec"],
            variant=parsed["variant"] if req_case["path_kind"] == "lookup_answer" else None,
        )
        if not view or not view["panels"]:
            raise HTTPException(409, "当前没有有效的面板识别图")
        return {
            "lookup": view, "product_id": pm.id, "model_code": pm.code, "lang": parsed["lang"],
            "read_mode": "v1", "locked_channel": eff_ch, "audience_key": c_aud,
            "tasks": [], "items": {}, "scope_options": [], "support_contact": {},
        }
    dim_name = str(req_case.get("scope_dimension") or "variant")
    syn_entry = ProductEntry(
        token_key=f"__trial_{eff_ch.lower()}",
        merchant_id=merchant.id,
        product_id=pm.id,
        channel_limit=eff_ch,
        status="active",
    )
    dimensions = ("variant", "pack", "spec")
    if is_unknown_case:
        prefix = dimensions[:dimensions.index(dim_name)]
        selected = {dim: parsed[dim] for dim in prefix}
        selected.update(scope_choices or {})
    else:
        selected = {dim: parsed[dim] for dim in dimensions}

    narrowed = resolve_trusted_channel_and_slice(
        pm=pm,
        merchant=merchant,
        entry=syn_entry,
        snap=snap,
        validity=validity,
        requested_lang=parsed["lang"] if parsed["lang"] != "default" else None,
        requested_variant=selected.get("variant"),
        requested_pack=selected.get("pack"),
        requested_spec=selected.get("spec"),
        requested_audience_key=None if is_unknown_case else c_aud,
        for_trial=True,
    )
    directory = guides.projection(snap, narrowed)
    if guides.is_guide_snapshot(snap):
        hidden = {iid for sl in snap.public_bundle.values() for iid in (sl.get("lookup") or {}).get("members", {})}
        narrowed["items"] = {iid: it for iid, it in narrowed["items"].items() if iid not in hidden}
        lookup = lookup_view(pm=pm, merchant=merchant, snap=snap, validity=validity, channel=eff_ch,
                             lang=narrowed.get("lang"), trial=True, matched=narrowed.get("scope_matched", True),
                             pack=narrowed.get("pack"), spec=narrowed.get("spec"))
        if lookup:
            directory["lookup"] = lookup
    task_id = req_case.get("task_id")
    if req_case.get("path_kind", "").startswith("guide_"):
        targets = directory.get("directory", {}).get("targets", [])
        guides.require(targets and (not task_id or any(
            t["item_id"] == task_id and t["rev"] == req_case["task_rev"] for t in targets)),
            "该试走范围内已无对应指南")
    if task_id and task_id not in (narrowed.get("items") or {}):
        raise HTTPException(status_code=409, detail="试走任务的核准或依赖已失效")
    return {
        **directory,
        "read_mode": "v1",
        "product_id": pm.id,
        "model_code": pm.code,
        "locked_channel": narrowed["locked_channel"],
        "audience_key": narrowed.get("audience_key"),
        "lang": narrowed.get("lang"),
        "variant": narrowed.get("variant"),
        "pack": narrowed.get("pack"),
        "spec": narrowed.get("spec"),
        "supported_langs": narrowed.get("supported_langs") or [],
        "needs_scope_selection": bool(narrowed.get("needs_scope_selection")),
        "needs_variant_selection": bool(narrowed.get("needs_variant_selection")),
        "scope_dimension": narrowed.get("scope_dimension"),
        "scope_prompt": narrowed.get("scope_prompt") or "",
        "scope_options": narrowed.get("scope_options") or [],
        "variant_options": narrowed.get("variant_options") or [],
        "scope_matched": bool(narrowed.get("scope_matched", True)),
        "tasks": narrowed.get("tasks") or [],
        "items": narrowed.get("items") or {},
        "support_contact": narrowed.get("support_contact") or {},
    }


def _compute_session_progress(state: dict[str, Any], req_case: dict[str, Any]) -> dict[str, Any]:
    path_kind = str(req_case.get("path_kind") or "")
    req_steps = [str(s) for s in (req_case.get("required_step_ids") or [])]
    visited = [str(s) for s in (state.get("visited_steps") or [])]
    pos = 0
    for sid in visited:
        if pos < len(req_steps) and sid == req_steps[pos]:
            pos += 1
    all_steps_seen = pos == len(req_steps)
    safety_ok = (not req_case.get("requires_safety_ack")) or (state.get("safety_acknowledged") is True)
    handoff_ok = state.get("handoff_opened") is True
    min_steps = int(req_case.get("min_visited_steps") or 0)
    valid_step_set = set(req_steps)
    min_steps_ok = (min_steps <= 0) or any(s in valid_step_set for s in visited)
    scope_seen_ok = state.get("scope_options_seen") is True
    expected_term = str(req_case.get("expected_terminal") or "")
    term_ok = state.get("terminal_state") == expected_term

    can_pass = False
    if path_kind.startswith("guide_"):
        can_pass = guide_pass(state, req_case)
    elif path_kind.startswith("lookup_"):
        can_pass = term_ok and state.get("verified_lookup") == req_case["case_key"]
    elif path_kind == "success":
        can_pass = all_steps_seen and safety_ok and term_ok and state.get("result_choice") in ("completed", "solved")
    elif path_kind == "handoff":
        can_pass = min_steps_ok and handoff_ok and term_ok
    elif path_kind == "unknown_variant":
        can_pass = scope_seen_ok and term_ok
    return {
        "all_steps_seen": all_steps_seen,
        "safety_acknowledged": bool(state.get("safety_acknowledged")),
        "handoff_opened": bool(state.get("handoff_opened")),
        "scope_options_seen": bool(state.get("scope_options_seen")),
        "scope_choices_tested": list(state.get("scope_choices_tested") or []),
        "visited_steps": visited,
        "terminal_state": state.get("terminal_state"),
        "expected_terminal": expected_term,
        "can_pass": can_pass,
    }


async def start_trial_session(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    snapshot_id: str,
    actor_id: str,
    request_key: str,
    manifest_digest: str,
    audience_key: str,
    case_key: str,
) -> dict[str, Any]:
    """Create a persistent server-side trial session in T17 (executor_kind='trial_session')."""
    cleaned_key = (request_key or "").strip()
    if not cleaned_key:
        raise HTTPException(status_code=400, detail="缺少有效的 request_key")
    merchant, pm = await _require_owned_product_and_merchant(db, merchant_id, product_id)
    snap = (
        await db.execute(
            select(ReleaseSnapshot).where(
                ReleaseSnapshot.merchant_id == merchant_id,
                ReleaseSnapshot.product_id == product_id,
                ReleaseSnapshot.snapshot_id == snapshot_id,
            )
        )
    ).scalar_one_or_none()
    if snap is None:
        raise HTTPException(status_code=404, detail="候选快照不存在或无权访问")
    if manifest_digest != snap.manifest_digest:
        raise HTTPException(status_code=409, detail="候选摘要不匹配，请重新加载候选")
    if _ensure_aware(snap.expires_at) <= _now():
        raise HTTPException(status_code=409, detail="候选快照已过期，请重新构建")

    await _guide_current(db, pm, snap, serial=True)
    sp = snap.scope_plan or {}
    valid_slices = set(sp.get("slices") or (snap.public_bundle or {}).keys())
    clean_aud = (audience_key or "").strip()
    clean_case = (case_key or "").strip()
    if clean_aud not in valid_slices:
        raise HTTPException(status_code=422, detail=f"试走范围 {clean_aud} 不属于该候选快照")
    req_trials = sp.get("required_trials") or _build_required_trials(
        public_bundle=snap.public_bundle or {}, slice_keys=sorted(valid_slices)
    )
    req_case = next(
        (rc for rc in req_trials if rc.get("audience_key") == clean_aud and rc.get("case_key") == clean_case),
        None,
    )
    if req_case is None:
        raise HTTPException(status_code=422, detail=f"试走用例 {clean_case} 不在该范围的必测清单中")

    validity = await evaluate_snapshot_live_validity(
        db, merchant=merchant, pm=pm, snap=snap, require_all_members_valid=False
    )
    _guide_live(snap, validity)
    trial_view = _build_case_trial_view(
        pm=pm, merchant=merchant, snap=snap, validity=validity, req_case=req_case
    )

    req_digest = _digest({
        "session_start": True,
        "snapshot_id": snapshot_id,
        "manifest_digest": manifest_digest,
        "audience_key": clean_aud,
        "case_key": clean_case,
        "actor_id": actor_id,
    })
    dup = (
        await db.execute(
            select(ReleaseCheck).where(
                ReleaseCheck.merchant_id == merchant_id,
                ReleaseCheck.product_id == product_id,
                ReleaseCheck.snapshot_id == snapshot_id,
                ReleaseCheck.request_key == cleaned_key,
            )
        )
    ).scalar_one_or_none()
    if dup is not None and dup.executor_kind == "trial_session":
        if dup.request_digest != req_digest:
            raise HTTPException(status_code=409, detail="同一 request_key 已用于不同试走会话")
        if guides.is_guide_snapshot(snap):
            guides.require(dup.result == "active" and _check_session_deadline(dup)
                           and dup.actor_id == actor_id and dup.manifest_digest == manifest_digest,
                           "该会话已被消费或已过期，请重新开始")
        st = dict(dup.observed or {})
        return {
            "session_id": dup.check_id,
            "status": dup.result,
            "expires_at": st.get("expires_at"),
            "req_case": req_case,
            "trial_view": trial_view,
            "progress": _compute_session_progress(st, req_case),
            "idempotent_replay": True,
        }

    now = _now()
    expires_at = _iso(now + timedelta(hours=TRIAL_SESSION_TTL_HOURS))
    req_steps = [str(s) for s in (req_case.get("required_step_ids") or [])]
    # Initial state: unknown_variant cases automatically see scope options once server delivers real options
    init_state: dict[str, Any] = {
        "session_kind": "interactive_v2",
        "expires_at": expires_at,
        "task_id": req_case.get("task_id"),
        "path_kind": req_case.get("path_kind"),
        "required_step_ids": req_steps,
        "visited_steps": [],
        "safety_acknowledged": False,
        "handoff_opened": False,
        "scope_options_seen": bool(
            req_case.get("path_kind") == "unknown_variant"
            and trial_view.get("needs_scope_selection")
            and len(trial_view.get("scope_options") or []) >= 2
        ),
        "scope_choices_tested": [],
        "result_choice": None,
        "terminal_state": None,
        "events": [{"type": "session_started", "at": _iso(now)}],
    }
    sess = ReleaseCheck(
        check_id=f"trs_{uuid.uuid4().hex[:16]}",
        merchant_id=merchant_id,
        product_id=product_id,
        snapshot_id=snapshot_id,
        manifest_digest=manifest_digest,
        audience_key=clean_aud,
        case_key=clean_case,
        executor_kind="trial_session",
        actor_id=actor_id,
        result="active",
        observed=init_state,
        checked_at=now,
        rules_version=RULES_VERSION,
        request_key=cleaned_key,
        request_digest=req_digest,
    )
    db.add(sess)
    await db.commit()
    return {
        "session_id": sess.check_id,
        "status": sess.result,
        "expires_at": expires_at,
        "req_case": req_case,
        "trial_view": trial_view,
        "progress": _compute_session_progress(init_state, req_case),
        "idempotent_replay": False,
    }


async def record_trial_session_event(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    snapshot_id: str,
    session_id: str,
    actor_id: str,
    event_type: str,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate and persist one legal walkthrough state transition inside a server trial session."""
    merchant, pm = await _require_owned_product_and_merchant(db, merchant_id, product_id)
    snap = (
        await db.execute(
            select(ReleaseSnapshot).where(
                ReleaseSnapshot.merchant_id == merchant_id,
                ReleaseSnapshot.product_id == product_id,
                ReleaseSnapshot.snapshot_id == snapshot_id,
            )
        )
    ).scalar_one_or_none()
    if snap is None:
        raise HTTPException(status_code=404, detail="候选快照不存在")
    await _guide_current(db, pm, snap, serial=True)
    sess = (
        await db.execute(
            select(ReleaseCheck).where(
                ReleaseCheck.merchant_id == merchant_id,
                ReleaseCheck.product_id == product_id,
                ReleaseCheck.snapshot_id == snapshot_id,
                ReleaseCheck.check_id == session_id,
                ReleaseCheck.executor_kind == "trial_session",
            )
        )
    ).scalar_one_or_none()
    if sess is None:
        raise HTTPException(status_code=404, detail="试走会话不存在")
    if sess.actor_id != actor_id:
        raise HTTPException(status_code=403, detail="不能操作其他账号发起的试走会话")
    if sess.manifest_digest != snap.manifest_digest:
        raise HTTPException(status_code=409, detail="试走会话对应的候选已变更")
    if guides.is_guide_snapshot(snap):
        guides.require(sess.result == "active" and _check_session_deadline(sess), "会话不可继续")
    st = dict(sess.observed or {})
    exp_raw = st.get("expires_at")
    if exp_raw:
        try:
            exp_dt = datetime.fromisoformat(str(exp_raw).replace("Z", "+00:00"))
            if _ensure_aware(exp_dt) <= _now():
                raise HTTPException(status_code=409, detail="试走会话已过期，请重新开始试走")
        except ValueError:
            pass
    if sess.result == "completed":
        raise HTTPException(status_code=409, detail="该试走会话已用于登记结果，不能再修改轨迹")

    sp = snap.scope_plan or {}
    valid_slices = set(sp.get("slices") or (snap.public_bundle or {}).keys())
    req_trials = sp.get("required_trials") or _build_required_trials(
        public_bundle=snap.public_bundle or {}, slice_keys=sorted(valid_slices)
    )
    req_case = next(
        (rc for rc in req_trials if rc.get("audience_key") == sess.audience_key and rc.get("case_key") == sess.case_key),
        None,
    )
    if req_case is None:
        raise HTTPException(status_code=422, detail="试走用例定义已失效")

    validity = await evaluate_snapshot_live_validity(db, merchant=merchant, pm=pm, snap=snap)
    _guide_live(snap, validity)
    choices = dict(st.get("scope_choices") or {})
    trial_view = _build_case_trial_view(
        pm=pm, merchant=merchant, snap=snap, validity=validity, req_case=req_case,
        scope_choices=choices,
    )
    if validity.whole_product_blocked:
        raise HTTPException(status_code=409, detail="候选的授权已失效，请退出试走并重新冻结")

    data = payload if isinstance(payload, dict) else {}
    req_steps = [str(s) for s in (req_case.get("required_step_ids") or [])]
    visited = [str(s) for s in (st.get("visited_steps") or [])]
    events = list(st.get("events") or [])
    ev_t = (event_type or "").strip()
    now_iso = _iso(_now())

    trial_view_override: dict[str, Any] | None = None

    answer = None
    guide_case = req_case["path_kind"].startswith("guide_")
    if guide_case:
        answer = advance_guide(st, req_case, trial_view, ev_t, data)
    elif ev_t.startswith("guide_"):
        raise HTTPException(422, "该事件与试走类型不匹配")
    elif req_case["path_kind"].startswith("lookup_"):
        advance_lookup(st, req_case, trial_view["lookup"], ev_t, data)
        events.append({"type": ev_t, "at": now_iso})
    elif ev_t == "ack_safety":
        st["safety_acknowledged"] = True
        events.append({"type": ev_t, "at": now_iso})
    elif ev_t == "confirm_fit":
        if not req_case.get("requires_fit_check"):
            raise HTTPException(status_code=422, detail="当前案例无需确认耗材适配")
        st["fit_confirmed"] = True
        events.append({"type": ev_t, "at": now_iso})
    elif ev_t == "advance_step":
        if req_case.get("requires_fit_check") and st.get("fit_confirmed") is not True:
            raise HTTPException(status_code=422, detail="请先核对耗材适配")
        step_id = str(data.get("step_id") or "").strip()
        if not step_id or step_id not in req_steps:
            raise HTTPException(status_code=422, detail="步骤不在该任务的合法步骤清单中")
        if req_case.get("requires_safety_ack") and st.get("safety_acknowledged") is not True:
            raise HTTPException(status_code=422, detail="请先确认已阅读安全提示再进入步骤")
        # Enforce strict sequential order (allow revisiting earlier steps)
        idx_target = req_steps.index(step_id)
        if idx_target > 0:
            prev_step = req_steps[idx_target - 1]
            if prev_step not in visited:
                raise HTTPException(status_code=422, detail=f"不能跳过前置步骤 {prev_step}")
        if not visited or visited[-1] != step_id:
            visited.append(step_id)
        st["visited_steps"] = visited
        events.append({"type": ev_t, "step_id": step_id, "at": now_iso})
    elif ev_t == "open_handoff":
        task = (trial_view["items"].get(req_case.get("task_id")) or {}).get("payload") or {}
        if task.get("maintenance_mode") and not st.get("fit_confirmed") and data.get("fit_choice") not in (
            "mismatch", "unclear", "professional", "already_tried"
        ):
            raise HTTPException(status_code=422, detail="请选择买家在耗材核对页实际遇到的情况")
        min_steps = int(req_case.get("min_visited_steps") or 0)
        if min_steps > 0 and not any(s in set(req_steps) for s in visited):
            raise HTTPException(status_code=422, detail="请至少浏览 1 个任务步骤后再打开人工交接")
        st["handoff_opened"] = True
        st["terminal_state"] = "handoff"
        events.append({"type": ev_t, "at": now_iso})
    elif ev_t == "confirm_result":
        if req_case.get("path_kind") != "success":
            raise HTTPException(status_code=422, detail="仅成功路径用例可提交完成核对")
        choice = str(data.get("result_choice") or "").strip()
        if choice not in ("completed", "solved"):
            raise HTTPException(status_code=422, detail="无效的完成核对结果")
        if req_case.get("requires_safety_ack") and st.get("safety_acknowledged") is not True:
            raise HTTPException(status_code=422, detail="请先确认已阅读安全提示")
        pos = 0
        for sid in visited:
            if pos < len(req_steps) and sid == req_steps[pos]:
                pos += 1
        if pos != len(req_steps):
            raise HTTPException(status_code=422, detail="请按顺序走完所有必经步骤后再确认完成")
        st["result_choice"] = choice
        st["terminal_state"] = "completed"
        events.append({"type": ev_t, "result_choice": choice, "at": now_iso})
    elif ev_t == "view_scope_options":
        st["scope_choices"] = {}
        tv = _build_case_trial_view(pm=pm, merchant=merchant, snap=snap, validity=validity, req_case=req_case)
        if not tv.get("needs_scope_selection") or len(tv.get("scope_options") or []) < 2:
            raise HTTPException(status_code=422, detail="当前候选用例未呈现多范围辨识选项")
        st["scope_options_seen"] = True
        st["terminal_state"] = "variant_picker"
        events.append({"type": ev_t, "options_count": len(tv.get("scope_options") or []), "at": now_iso})
        trial_view_override = tv
    elif ev_t == "test_scope_choice":
        dim = str(data.get("dimension") or req_case.get("scope_dimension") or "variant").strip()
        val = str(data.get("value") or "").strip()
        if not any(o["dimension"] == dim and o["value"] == val for o in trial_view["scope_options"]):
            raise HTTPException(status_code=422, detail="请选择当前页面实际呈现的辨识选项")
        choices[dim] = val
        tv = _build_case_trial_view(
            pm=pm, merchant=merchant, snap=snap, validity=validity, req_case=req_case,
            scope_choices=choices,
        )
        st["scope_choices"] = choices
        st["scope_options_seen"] = True
        tested = list(st.get("scope_choices_tested") or [])
        tag = f"{dim}:{val}"
        if tag not in tested:
            tested.append(tag)
        st["scope_choices_tested"] = tested
        events.append({"type": ev_t, "dimension": dim, "value": val, "at": now_iso})
        trial_view_override = tv
    elif ev_t == "confirm_scope_picker":
        if req_case.get("path_kind") != "unknown_variant":
            raise HTTPException(status_code=422, detail="仅未知范围辨识用例可确认辨识终点")
        if st.get("scope_options_seen") is not True:
            raise HTTPException(status_code=422, detail="请先查看真实的范围辨识选项")
        st["terminal_state"] = "variant_picker"
        events.append({"type": ev_t, "at": now_iso})
    else:
        raise HTTPException(status_code=422, detail=f"不支持的试走事件类型: {ev_t}")

    if not guide_case:
        st["events"] = events[-100:]
    sess.observed = st
    from sqlalchemy.orm.attributes import flag_modified
    flag_modified(sess, "observed")
    await db.commit()

    out: dict[str, Any] = {
        "session_id": sess.check_id,
        "status": sess.result,
        "progress": _compute_session_progress(st, req_case),
    }
    if answer is not None:
        out["answer"] = answer
    if trial_view_override is not None:
        out["trial_view"] = trial_view_override
    return out


async def _verify_and_consume_trial_session(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    snapshot_id: str,
    manifest_digest: str,
    actor_id: str,
    audience_key: str,
    case_key: str,
    req_case: dict[str, Any],
    trial_session_id: str,
    observed: dict[str, Any],
) -> ReleaseCheck:
    """Strictly validate a human_trial pass against a real server-persisted trial session."""
    sess = (
        await db.execute(
            select(ReleaseCheck).where(
                ReleaseCheck.merchant_id == merchant_id,
                ReleaseCheck.product_id == product_id,
                ReleaseCheck.snapshot_id == snapshot_id,
                ReleaseCheck.check_id == trial_session_id,
                ReleaseCheck.executor_kind == "trial_session",
            )
        )
    ).scalar_one_or_none()
    if sess is None:
        raise HTTPException(status_code=422, detail="未找到有效的服务端试走会话，禁止凭前端摘要直接登记通过")
    if sess.actor_id != actor_id:
        raise HTTPException(status_code=403, detail="不能复用其他账号的试走会话")
    if sess.manifest_digest != manifest_digest:
        raise HTTPException(status_code=409, detail="试走会话对应的候选摘要已失效，请重新试走")
    if sess.audience_key != audience_key or sess.case_key != case_key:
        raise HTTPException(status_code=422, detail="试走会话范围或用例与当前登记项不匹配")
    if sess.result != "active":
        raise HTTPException(status_code=409, detail="该试走会话已失效或已消费，请重新开始试走")
    st = dict(sess.observed or {})
    exp_raw = st.get("expires_at")
    if exp_raw:
        try:
            exp_dt = datetime.fromisoformat(str(exp_raw).replace("Z", "+00:00"))
            if _ensure_aware(exp_dt) <= _now():
                raise HTTPException(status_code=409, detail="试走会话已过期，请重新试走")
        except ValueError:
            pass

    if req_case["path_kind"].startswith("guide_"):
        guides.require(_check_session_deadline(sess), "会话已过期或期限异常")
        if type(observed.get("external_links_count", 0)) is not int or observed.get("external_links_count", 0):
            raise HTTPException(422, "指南试走不允许外链")
    progress = _compute_session_progress(st, req_case)
    if not progress["can_pass"]:
        raise HTTPException(
            status_code=422,
            detail=f"服务端试走会话尚未完成所有必经状态（当前进度：{progress}）",
        )
    if req_case.get("enforce_zero_external_links") and int(observed.get("external_links_count") or 0) != 0:
        raise HTTPException(status_code=422, detail="亚马逊渠道试走检测到外链，已阻断通过")
    return sess


async def record_release_check(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    snapshot_id: str,
    actor_id: str,
    request_key: str,
    manifest_digest: str,
    audience_key: str,
    case_key: str,
    executor_kind: str,
    result: str,
    observed: dict[str, Any] | None = None,
    trial_session_id: str | None = None,
    verified_design: bool = False,
) -> dict[str, Any]:
    cleaned_key = (request_key or "").strip()
    if not cleaned_key:
        raise HTTPException(status_code=400, detail="缺少有效的 request_key")
    if executor_kind not in ALLOWED_HUMAN_CHECK_KINDS:
        raise HTTPException(status_code=422, detail="客户端仅允许记录 human_trial 或 sample_sticker，禁止伪造系统自动检查")
    if result not in ALLOWED_CHECK_RESULTS:
        raise HTTPException(status_code=422, detail="检查结果仅支持 pass / fail / blocked")

    merchant, pm = await _require_owned_product_and_merchant(db, merchant_id, product_id)
    snap = (
        await db.execute(
            select(ReleaseSnapshot).where(
                ReleaseSnapshot.merchant_id == merchant_id,
                ReleaseSnapshot.product_id == product_id,
                ReleaseSnapshot.snapshot_id == snapshot_id,
            )
        )
    ).scalar_one_or_none()
    if snap is None:
        raise HTTPException(status_code=404, detail="候选快照不存在或无权访问")
    if manifest_digest != snap.manifest_digest:
        raise HTTPException(status_code=409, detail="候选摘要不匹配，请重新加载最新候选后再试走")

    # 样贴对应已签发的当前正式版，不能用签发前的候选基线校验替代。
    if verified_design:
        if executor_kind != "sample_sticker" or not pm.state_event_id or (observed or {}).get("publication_id") != pm.state_event_id:
            raise HTTPException(409, "样贴版本已改变")
    else:
        await _guide_current(db, pm, snap, serial=True)
    sp = snap.scope_plan or {}
    valid_slices = set(sp.get("slices") or (snap.public_bundle or {}).keys())
    clean_aud = (audience_key or "").strip()
    clean_case = (case_key or "").strip()
    if clean_case.startswith("sticker:") and not verified_design:
        raise HTTPException(422, "批印用的样贴复核只能经当前版实扫入口登记")
    obs_dict = dict(observed) if isinstance(observed, dict) else {}
    eff_session_id = (trial_session_id or obs_dict.get("trial_session_id") or "").strip() or None

    req_digest = _digest({
        "snapshot_id": snapshot_id,
        "manifest_digest": manifest_digest,
        "audience_key": clean_aud,
        "case_key": clean_case,
        "executor_kind": executor_kind,
        "result": result,
        "trial_session_id": eff_session_id,
        "observed": obs_dict,
    })
    # Check idempotency BEFORE consuming session
    dup = (
        await db.execute(
            select(ReleaseCheck).where(
                ReleaseCheck.merchant_id == merchant_id,
                ReleaseCheck.product_id == product_id,
                ReleaseCheck.snapshot_id == snapshot_id,
                ReleaseCheck.request_key == cleaned_key,
            )
        )
    ).scalar_one_or_none()
    if dup is not None:
        if guides.is_guide_snapshot(snap):
            guides.require(dup.actor_id == actor_id and dup.manifest_digest == manifest_digest,
                           "该请求键不属于本次检查")
            _guide_live(snap, await evaluate_snapshot_live_validity(db, merchant=merchant, pm=pm, snap=snap))
        if dup.request_digest != req_digest:
            raise HTTPException(status_code=409, detail="同一 request_key 已提交不同检查记录")
        return {
            "check_id": dup.check_id,
            "result": dup.result,
            "executor_kind": dup.executor_kind,
            "idempotent_replay": True,
        }

    consumed_session: ReleaseCheck | None = None
    if not verified_design and guides.is_guide_snapshot(snap) and (executor_kind != "human_trial" or result != "pass"):
        # 允许记录失败说明，丢弃客户端提交的任何伪造轨迹和证明字段。
        obs_dict = {"reason": str(obs_dict.get("reason") or obs_dict.get("note") or "")[:300]}
    if executor_kind == "human_trial":
        if clean_aud not in valid_slices:
            raise HTTPException(status_code=422, detail=f"试走范围 {clean_aud or '(空)'} 不属于该候选快照")
        req_trials = sp.get("required_trials") or _build_required_trials(
            public_bundle=snap.public_bundle or {}, slice_keys=sorted(valid_slices)
        )
        req_case = next(
            (rc for rc in req_trials if rc.get("audience_key") == clean_aud and rc.get("case_key") == clean_case),
            None,
        )
        if req_case is None:
            raise HTTPException(status_code=422, detail=f"试走用例 {clean_case or '(空)'} 不在该范围的必测清单中")
        if result == "pass":
            if not eff_session_id:
                raise HTTPException(
                    status_code=422,
                    detail="必须先通过真实交互试走会话 (trial_session_id) 完成全部必经步骤，禁止仅提交摘要或 pass",
                )
            validity = await evaluate_snapshot_live_validity(db, merchant=merchant, pm=pm, snap=snap)
            _guide_live(snap, validity)
            _build_case_trial_view(pm=pm, merchant=merchant, snap=snap, validity=validity, req_case=req_case)
            if validity.whole_product_blocked or validity.for_audience(clean_aud).invalid_items:
                raise HTTPException(status_code=409, detail="候选范围的核准或原件许可已失效，无法登记通过")
            consumed_session = await _verify_and_consume_trial_session(
                db,
                merchant_id=merchant_id,
                product_id=product_id,
                snapshot_id=snapshot_id,
                manifest_digest=manifest_digest,
                actor_id=actor_id,
                audience_key=clean_aud,
                case_key=clean_case,
                req_case=req_case,
                trial_session_id=eff_session_id,
                observed=obs_dict,
            )
            # Server records authoritative verified trace from DB session, never trusting client's visited_steps
            st = dict(consumed_session.observed or {})
            obs_dict = {
                "trial_mode": "private_interactive",
                "verified_by_server_session": True,
                "trial_session_id": consumed_session.check_id,
                "verified_lookup": st.get("verified_lookup"),
                **({"verified_guide": st["verified_guide"], "guide_trace": st["guide_trace"]}
                   if req_case["path_kind"].startswith("guide_") else {}),
                "visited_steps": list(st.get("visited_steps") or []),
                "safety_acknowledged": bool(st.get("safety_acknowledged")),
                "handoff_checked": bool(st.get("handoff_opened")),
                "scope_options_seen": bool(st.get("scope_options_seen")),
                "scope_choices_tested": list(st.get("scope_choices_tested") or []),
                "result_choice": st.get("result_choice"),
                "terminal_state": st.get("terminal_state"),
                "external_links_count": int(obs_dict.get("external_links_count") or 0),
                "note": str(obs_dict.get("note") or "")[:300],
            }
        else:
            # fail / blocked allowed honestly with note
            if not isinstance(obs_dict, dict):
                obs_dict = {}
    else:
        if clean_aud not in valid_slices and clean_aud != "*":
            raise HTTPException(status_code=422, detail=f"样贴检查范围 {clean_aud or '(空)'} 不属于该候选快照")

    chk = ReleaseCheck(
        check_id=f"chk_{uuid.uuid4().hex[:16]}",
        merchant_id=merchant_id,
        product_id=product_id,
        snapshot_id=snapshot_id,
        manifest_digest=manifest_digest,
        audience_key=clean_aud,
        case_key=clean_case or "sample_sticker",
        executor_kind=executor_kind,
        actor_id=actor_id,
        result=result,
        observed=obs_dict,
        reused_check_id=consumed_session.check_id if consumed_session is not None else None,
        checked_at=_now(),
        rules_version=RULES_VERSION,
        request_key=cleaned_key,
        request_digest=req_digest,
    )
    if consumed_session is not None:
        consumed = await db.execute(
            update(ReleaseCheck).where(
                ReleaseCheck.check_id == consumed_session.check_id,
                ReleaseCheck.result == consumed_session.result,
                ReleaseCheck.executor_kind == "trial_session",
            ).values(result="completed")
        )
        if consumed.rowcount != 1:
            raise HTTPException(409, "该试走会话已登记，请刷新确认结果")
    db.add(chk)
    await db.commit()
    return {
        "check_id": chk.check_id,
        "result": chk.result,
        "executor_kind": chk.executor_kind,
        "trial_session_id": consumed_session.check_id if consumed_session is not None else None,
        "idempotent_replay": False,
    }


# =============================================================================
# 3. Single Atomic Publication Commit (T18) & Emergency Suspend
# =============================================================================


async def publish_candidate(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    operator_id: str,
    request_key: str,
    snapshot_id: str,
    manifest_digest: str,
    base_event_id: str | None,
    authorized_name: str,
    authorization_ref: str,
    statement_version: str,
    agreed: bool,
) -> dict[str, Any]:
    cleaned_key = (request_key or "").strip()
    if not cleaned_key:
        raise HTTPException(status_code=400, detail="缺少有效的 request_key")

    merchant, pm = await _require_owned_product_and_merchant(db, merchant_id, product_id)
    req_digest = _digest({
        "product_id": product_id,
        "snapshot_id": snapshot_id,
        "manifest_digest": manifest_digest,
        "base_event_id": base_event_id,
        "authorized_name": (authorized_name or "").strip(),
        "authorization_ref": (authorization_ref or "").strip(),
        "statement_version": (statement_version or "").strip(),
        "agreed": bool(agreed),
    })

    # Always check idempotent receipt FIRST (even if snapshot later expired!)
    existing_pub = (
        await db.execute(
            select(Publication).where(
                Publication.merchant_id == merchant_id,
                Publication.product_id == product_id,
                Publication.request_key == cleaned_key,
            )
        )
    ).scalar_one_or_none()
    if existing_pub is not None:
        if existing_pub.request_digest != req_digest:
            raise HTTPException(status_code=409, detail="同一 request_key 已用于不同的发布授权请求")
        return {"publication": _publication_to_dict(existing_pub), "idempotent_replay": True}

    if agreed is not True:
        raise HTTPException(status_code=422, detail="必须明确勾选授权声明 (agreed=true) 才能正式发布")
    if not (authorized_name or "").strip():
        raise HTTPException(status_code=422, detail="必须填写厂家授权人姓名")
    if not (statement_version or "").strip():
        raise HTTPException(status_code=422, detail="缺少授权声明版本 statement_version")

    snap = (
        await db.execute(
            select(ReleaseSnapshot).where(
                ReleaseSnapshot.merchant_id == merchant_id,
                ReleaseSnapshot.product_id == product_id,
                ReleaseSnapshot.snapshot_id == snapshot_id,
            )
        )
    ).scalar_one_or_none()
    if snap is None:
        raise HTTPException(status_code=404, detail="候选快照不存在或无权访问")
    if manifest_digest != snap.manifest_digest:
        raise HTTPException(status_code=409, detail="候选摘要不匹配，请重新加载候选后授权")
    if _ensure_aware(snap.expires_at) <= _now():
        raise HTTPException(status_code=409, detail="候选快照已过期，请重新构建并试走")
    if int(snap.policy_epoch) != int(merchant.policy_epoch or 1):
        raise HTTPException(status_code=409, detail="企业发布策略已变更，请重新构建候选")
    if (base_event_id or None) != (pm.state_event_id or None):
        raise HTTPException(
            status_code=409,
            detail=f"正式版本已发生切换（当前事件：{pm.state_event_id or '无'}），请基于最新版重新比较构建",
        )
    if (snap.base_event_id or None) != (pm.state_event_id or None):
        raise HTTPException(status_code=409, detail="该候选基于旧正式版构建，已过期，请重新构建")

    await _guide_current(db, pm, snap, serial=True)
    # Capture optimistic concurrency tokens BEFORE validity checks
    expected_row_rev = int(pm.row_revision or 0)
    expected_policy_epoch = int(merchant.policy_epoch or 1)

    # 1. Require ALL mandatory trial checklist cases to have latest human_trial == pass
    chks = list(
        (
            await db.execute(
                select(ReleaseCheck)
                .where(
                    ReleaseCheck.merchant_id == merchant_id,
                    ReleaseCheck.product_id == product_id,
                    ReleaseCheck.snapshot_id == snapshot_id,
                    ReleaseCheck.manifest_digest == manifest_digest,
                )
                .order_by(ReleaseCheck.checked_at.asc(), ReleaseCheck.check_id.asc())
            )
        )
        .scalars()
        .all()
    )
    latest_human = _latest_human_trial_map(chks)
    sessions = {c.check_id: c for c in chks if c.executor_kind == "trial_session" and c.result == "completed"}
    sp = snap.scope_plan or {}
    req_trials = sp.get("required_trials") or _build_required_trials(
        public_bundle=snap.public_bundle or {},
        slice_keys=sorted((snap.public_bundle or {}).keys()),
    )
    if guides.is_guide_snapshot(snap) or any(sl.get("lookup") for sl in snap.public_bundle.values()):
        computed = _build_required_trials(public_bundle=snap.public_bundle, slice_keys=sorted(snap.public_bundle))
        if not computed or sp.get("required_trials") != computed:
            raise HTTPException(422, "适配试走清单缺失或已过期，请重新生成候选")
        req_trials = computed
    missing_cases: list[dict[str, str]] = []
    failed_cases: list[dict[str, str]] = []
    for rc in req_trials:
        aud_k = str(rc.get("audience_key") or "")
        case_k = str(rc.get("case_key") or "")
        chk = latest_human.get((aud_k, case_k))
        if chk is None:
            missing_cases.append({"audience_key": aud_k, "case_key": case_k})
            continue
        if chk.result != "pass":
            failed_cases.append({"audience_key": aud_k, "case_key": case_k, "result": chk.result})
            continue
        if rc["path_kind"].startswith("guide_"):
            session = sessions.get(chk.reused_check_id)
            trace = chk.observed or {}
            state = (session.observed or {}) if session else {}
            if (not session or session.actor_id != chk.actor_id or session.audience_key != aud_k
                    or session.case_key != case_k or session.rules_version != snap.rules_version
                    or chk.rules_version != snap.rules_version or chk.manifest_digest != snap.manifest_digest
                    or session.manifest_digest != snap.manifest_digest
                    or trace.get("trial_session_id") != session.check_id
                    or session.request_digest != _digest({
                        "session_start": True, "snapshot_id": snapshot_id, "manifest_digest": manifest_digest,
                        "audience_key": aud_k, "case_key": case_k, "actor_id": session.actor_id,
                    })
                    or trace.get("verified_by_server_session") is not True
                    or trace.get("verified_guide") != case_k or trace.get("guide_trace") != state.get("guide_trace")
                    or trace.get("terminal_state") != rc["expected_terminal"]
                    or trace.get("visited_steps") != state.get("visited_steps")
                    or trace.get("external_links_count") != 0
                    or _ensure_aware(chk.checked_at) < _ensure_aware(session.checked_at)
                    or not _check_session_deadline(session, at=_ensure_aware(chk.checked_at))
                    or not guide_pass(state, rc)):
                failed_cases.append({"audience_key": aud_k, "case_key": case_k, "result": "invalid_session"})
        elif rc["path_kind"].startswith("lookup_"):
            session = sessions.get(chk.reused_check_id)
            trace = chk.observed or {}
            if (not session or session.actor_id != chk.actor_id
                    or session.audience_key != aud_k or session.case_key != case_k
                    or session.check_id != trace.get("trial_session_id")
                    or trace.get("verified_lookup") != case_k
                    or not trace.get("verified_by_server_session")
                    or trace.get("terminal_state") != rc["expected_terminal"]
                    or not _compute_session_progress(session.observed or {}, rc)["can_pass"]):
                failed_cases.append({"audience_key": aud_k, "case_key": case_k, "result": "invalid_session"})
    if missing_cases or failed_cases:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "存在未完成或未通过的必测试走项，禁止发布",
                "missing_cases": missing_cases,
                "failed_cases": failed_cases,
            },
        )

    # 2. Check selected+dependency heads did NOT drift since candidate freeze
    # (unrelated private drafts NOT in selected_dep_heads NEVER block publishing!)
    drifted = await _find_drifted_selected_heads(
        db, merchant_id=merchant_id, product_id=product_id, snap=snap
    )
    if drifted:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "候选内关键对象在冻结后已发生修订，旧候选已失效，请重新构建并试走",
                "drifted_items": drifted,
            },
        )

    # 3. Real-time full re-validation of T14 approvals (+ carried_from_id), T08 bindings & T07 integrity
    validity = await evaluate_snapshot_live_validity(
        db,
        merchant=merchant,
        pm=pm,
        snap=snap,
        require_all_members_valid=True,
    )
    _guide_live(snap, validity)
    if validity.whole_product_blocked or validity.invalid_items:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "发布前实时复核发现失效的核准、原件或授权，已阻止上线",
                "reasons": validity.block_reasons,
            },
        )

    max_rel = int(
        (
            await db.execute(
                select(func.max(Publication.release_no)).where(
                    Publication.merchant_id == merchant_id,
                    Publication.product_id == product_id,
                )
            )
        ).scalar_one()
        or 0
    )
    if guides.is_guide_snapshot(snap):
        guides.require(_ensure_aware(snap.expires_at) > _now(), "候选已过期")
    prev_pub_id = snap.base_release_id
    event_id = f"pub_{uuid.uuid4().hex[:16]}"
    now = _now()

    try:
        pub = Publication(
            event_id=event_id,
            merchant_id=merchant_id,
            product_id=product_id,
            action="publish",
            release_no=max_rel + 1,
            snapshot_id=snapshot_id,
            previous_event_id=pm.state_event_id,
            previous_release_id=prev_pub_id,
            operator_id=operator_id,
            authorized_name=authorized_name.strip()[:128],
            authorization_ref=(authorization_ref or "").strip()[:256] or None,
            statement_version=statement_version.strip()[:64],
            agreed=True,
            manifest_digest=manifest_digest,
            check_ids=[c.check_id for c in latest_human.values()],
            occurred_at=now,
            reason=None,
            request_key=cleaned_key,
            request_digest=req_digest,
        )
        db.add(pub)
        await db.flush()

        # Conditional CAS update prevents concurrent double-publish AND publish-vs-revoke races!
        upd_res = await db.execute(
            update(ProductModel)
            .where(
                ProductModel.merchant_id == merchant_id,
                ProductModel.id == product_id,
                ProductModel.row_revision == expected_row_rev,
                ProductModel.state_event_id == (pm.state_event_id if pm.state_event_id is not None else None),
            )
            .values(
                state_event_id=event_id,
                read_mode="v1",
                row_revision=expected_row_rev + 1,
            )
        )
        if upd_res.rowcount != 1:
            await db.rollback()
            raise HTTPException(status_code=409, detail="并发发布、撤回或暂停冲突，请刷新当前状态后重试")

        # Re-verify merchant policy_epoch did not advance concurrently
        cur_epoch = int(
            (await db.execute(select(Merchant.policy_epoch).where(Merchant.id == merchant_id))).scalar_one() or 1
        )
        if cur_epoch != expected_policy_epoch:
            await db.rollback()
            raise HTTPException(status_code=409, detail="企业发布策略在提交瞬间变更，请重新构建候选")

        await activate_reserved_entries(db, merchant_id=merchant_id, product_id=product_id, now=now)
        await db.commit()
    except HTTPException:
        raise
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="并发发布冲突，请刷新当前正式版后重试") from exc
    except Exception:
        await db.rollback()
        raise

    return {"publication": _publication_to_dict(pub), "idempotent_replay": False}


async def suspend_product(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    operator_id: str,
    request_key: str,
    expected_event_id: str | None,
    reason: str,
) -> dict[str, Any]:
    cleaned_key = (request_key or "").strip()
    if not cleaned_key or not (reason or "").strip():
        raise HTTPException(status_code=400, detail="暂停操作必须填写 request_key 与原因 reason")
    _merchant, pm = await _require_owned_product_and_merchant(db, merchant_id, product_id)

    req_digest = _digest({
        "product_id": product_id,
        "action": "suspend",
        "expected_event_id": expected_event_id,
        "reason": reason.strip(),
    })
    dup = (
        await db.execute(
            select(Publication).where(
                Publication.merchant_id == merchant_id,
                Publication.product_id == product_id,
                Publication.request_key == cleaned_key,
            )
        )
    ).scalar_one_or_none()
    if dup is not None:
        if dup.request_digest != req_digest:
            raise HTTPException(status_code=409, detail="同一 request_key 已用于不同暂停请求")
        return {"publication": _publication_to_dict(dup), "idempotent_replay": True}

    if (expected_event_id or None) != (pm.state_event_id or None):
        raise HTTPException(status_code=409, detail="当前正式状态已变更，请刷新后再执行暂停")

    last_pub = (
        await db.execute(
            select(Publication)
            .where(
                Publication.merchant_id == merchant_id,
                Publication.product_id == product_id,
                Publication.action == "publish",
            )
            .order_by(Publication.release_no.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    event_id = f"sus_{uuid.uuid4().hex[:16]}"
    now = _now()
    pub = Publication(
        event_id=event_id,
        merchant_id=merchant_id,
        product_id=product_id,
        action="suspend",
        release_no=None,
        snapshot_id=None,
        previous_event_id=pm.state_event_id,
        previous_release_id=last_pub.event_id if last_pub else None,
        operator_id=operator_id,
        authorized_name=None,
        authorization_ref=None,
        statement_version=None,
        agreed=False,
        manifest_digest=None,
        check_ids=[],
        occurred_at=now,
        reason=reason.strip()[:500],
        request_key=cleaned_key,
        request_digest=req_digest,
    )
    db.add(pub)
    await db.flush()
    expected_row_rev = int(pm.row_revision or 0)
    upd_res = await db.execute(
        update(ProductModel)
        .where(
            ProductModel.merchant_id == merchant_id,
            ProductModel.id == product_id,
            ProductModel.row_revision == expected_row_rev,
        )
        .values(
            state_event_id=event_id,
            read_mode="v1",
            row_revision=expected_row_rev + 1,
        )
    )
    if upd_res.rowcount != 1:
        await db.rollback()
        raise HTTPException(status_code=409, detail="并发状态冲突，请刷新后再执行暂停")
    await db.commit()
    return {"publication": _publication_to_dict(pub), "idempotent_replay": False}


async def restore_publication_to_draft(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    actor_id: str,
    event_id: str,
    request_key: str,
) -> dict[str, Any]:
    """Copy a historical published version's objects into NEW private draft revisions without switching live pointer."""
    from app.services.knowledge_studio_svc import apply_product_changes

    await _require_owned_product_and_merchant(db, merchant_id, product_id)
    pub = (
        await db.execute(
            select(Publication).where(
                Publication.merchant_id == merchant_id,
                Publication.product_id == product_id,
                Publication.event_id == event_id,
                Publication.action == "publish",
            )
        )
    ).scalar_one_or_none()
    if pub is None or not pub.snapshot_id:
        raise HTTPException(status_code=404, detail="指定的历史发布版本不存在")

    snap = await db.scalar(select(ReleaseSnapshot).where(
        ReleaseSnapshot.merchant_id == merchant_id, ReleaseSnapshot.product_id == product_id,
        ReleaseSnapshot.snapshot_id == pub.snapshot_id))
    if snap and guides.is_guide_snapshot(snap):
        from app.models.db_models import MerchantUser
        from app.services.guide_intake_svc import GuideIntake
        merchant, pm = await _require_owned_product_and_merchant(db, merchant_id, product_id)
        actor = await db.scalar(select(MerchantUser).where(
            MerchantUser.merchant_id == merchant_id, MerchantUser.id == actor_id))
        guides.require(actor and pub.manifest_digest == snap.manifest_digest, "历史发布依据已变化")
        return await GuideIntake(db, actor, merchant).write(
            "restore", pm.id, {"request_key": request_key, "event_id": event_id,
                               "snapshot_id": snap.snapshot_id})
    members = list(
        (
            await db.execute(
                select(ReleaseMember).where(
                    ReleaseMember.merchant_id == merchant_id,
                    ReleaseMember.product_id == product_id,
                    ReleaseMember.snapshot_id == pub.snapshot_id,
                )
            )
        )
        .scalars()
        .all()
    )
    unique_pairs: dict[str, int] = {}
    for m in members:
        unique_pairs[m.item_id] = int(m.rev)

    operations: list[dict[str, Any]] = []
    for iid, rev_no in sorted(unique_pairs.items()):
        it = (
            await db.execute(
                select(ProfileItem).where(
                    ProfileItem.merchant_id == merchant_id,
                    ProfileItem.product_id == product_id,
                    ProfileItem.item_id == iid,
                )
            )
        ).scalar_one()
        ir = (
            await db.execute(
                select(ItemRevision).where(
                    ItemRevision.merchant_id == merchant_id,
                    ItemRevision.product_id == product_id,
                    ItemRevision.item_id == iid,
                    ItemRevision.rev == rev_no,
                )
            )
        ).scalar_one()
        ir_refs = list(
            (
                await db.execute(
                    select(RevisionRef).where(
                        RevisionRef.merchant_id == merchant_id,
                        RevisionRef.product_id == product_id,
                        RevisionRef.from_id == iid,
                        RevisionRef.from_rev == rev_no,
                    )
                )
            )
            .scalars()
            .all()
        )
        operations.append({
            "item_id": iid,
            "item_kind": it.item_kind,
            "expected_rev": int(it.head_rev),
            "origin": "restoration",
            "payload": ir.payload or {},
            "field_state": ir.field_state or {},
            "refs": [
                {
                    "slot": r.slot,
                    "target_id": r.target_id,
                    "target_rev": int(r.target_rev) if r.target_rev is not None else None,
                    "role": r.role,
                    "position": int(r.position),
                    "attrs": r.attrs or {},
                    "used_fields": list(r.used_fields or []),
                }
                for r in ir_refs
            ],
        })

    return await apply_product_changes(
        db,
        merchant_id=merchant_id,
        product_id=product_id,
        actor_id=actor_id,
        request_key=request_key,
        operations=operations,
        reason=f"从历史正式版 #{pub.release_no} ({pub.event_id}) 恢复为新私稿，需重新核准试用授权",
    )


async def list_publications(
    db: AsyncSession, *, merchant_id: str, product_id: str
) -> dict[str, Any]:
    _merchant, pm = await _require_owned_product_and_merchant(db, merchant_id, product_id)
    rows = list(
        (
            await db.execute(
                select(Publication)
                .where(Publication.merchant_id == merchant_id, Publication.product_id == product_id)
                .order_by(Publication.occurred_at.desc())
            )
        )
        .scalars()
        .all()
    )
    return {
        "product_id": product_id,
        "state_event_id": pm.state_event_id,
        "items": [_publication_to_dict(r) for r in rows],
    }


async def get_publication_receipt(
    db: AsyncSession, *, merchant_id: str, product_id: str, request_key: str
) -> dict[str, Any]:
    await _require_owned_product_and_merchant(db, merchant_id, product_id)
    row = (
        await db.execute(
            select(Publication).where(
                Publication.merchant_id == merchant_id,
                Publication.product_id == product_id,
                Publication.request_key == request_key.strip(),
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="未找到该发布回执")
    return _publication_to_dict(row)


# =============================================================================
# 4. Public Readback & Controlled Media (Unified Official State + P0-02/P0-04)
# =============================================================================


async def read_public_published_bundle(
    db: AsyncSession,
    *,
    token_or_id: str,
    target: str | None = None,
    entry_code: str | None = None,
    requested_lang: str | None = None,
    requested_variant: str | None = None,
    requested_pack: str | None = None,
    requested_spec: str | None = None,
    requested_audience_key: str | None = None,
) -> dict[str, Any]:
    state = await resolve_official_product_state(
        db,
        model_id_or_code=token_or_id,
        entry_code=entry_code,
    )
    if state.status == "legacy_published":
        raise HTTPException(status_code=404, detail="该产品尚未切换至 V1.0 快照发布")
    raise_for_unavailable_state(state)
    assert state.model is not None and state.merchant is not None and state.publication is not None and state.snapshot is not None

    pm = state.model
    merchant = state.merchant
    pub = state.publication
    snap = state.snapshot

    validity = await evaluate_snapshot_live_validity(
        db,
        merchant=merchant,
        pm=pm,
        snap=snap,
        require_all_members_valid=False,
    )
    if validity.whole_product_blocked:
        raise HTTPException(
            status_code=409,
            detail="部分关键核准或原件许可已失效，已保守停止分发，请联系官方客服",
            headers={"Cache-Control": "no-store"},
        )

    eff_entry_code = entry_code or (state.entry.token_key if state.entry is not None else None)
    narrowed = resolve_trusted_channel_and_slice(
        pm=pm,
        merchant=merchant,
        entry=state.entry,
        snap=snap,
        validity=validity,
        entry_code=eff_entry_code,
        requested_lang=requested_lang,
        requested_variant=requested_variant,
        requested_pack=requested_pack,
        requested_spec=requested_spec,
        requested_audience_key=requested_audience_key,
        for_trial=False,
    )

    if guides.is_guide_snapshot(snap):
        guides.require(pub.manifest_digest == snap.manifest_digest and pub.snapshot_id == snap.snapshot_id,
                       "正式版本与冻结清单不符")
    lookup = lookup_view(
        pm=pm, merchant=merchant, snap=snap, validity=validity, channel=narrowed["locked_channel"],
        lang=narrowed.get("lang"), entry=eff_entry_code, event_id=pub.event_id,
        pack=requested_pack, spec=requested_spec,
        matched=narrowed.get("scope_matched", True), variant=requested_variant if target == "lookup" else None,
    )
    # 底层依据始终只由只读目录投影，不能在通用任务或问答中直接分发。
    hidden = {iid for sl in snap.public_bundle.values() for iid in (sl.get("lookup") or {}).get("members", {})}
    narrowed["items"] = {key: item for key, item in narrowed["items"].items() if key not in hidden}
    raw_cfg = pm.config_json if isinstance(pm.config_json, dict) else {}
    def _clean_i18n(val: Any) -> dict[str, str]:
        if isinstance(val, dict):
            return {k: str(v).strip() for k, v in val.items() if k in ("zh", "en", "de") and isinstance(v, str) and v.strip()}
        return {}
    return {
        **({"lookup": lookup} if lookup else {}),
        **guides.projection(snap, narrowed),
        "brand_i18n": _clean_i18n(raw_cfg.get("brand_name")),
        "product_name_i18n": _clean_i18n(raw_cfg.get("product_name")),
        "read_mode": "v1",
        "product_id": pm.id,
        "model_code": pm.code,
        "event_id": pub.event_id,
        "release_no": int(pub.release_no) if pub.release_no is not None else None,
        "occurred_at": _iso(pub.occurred_at),
        "locked_channel": narrowed["locked_channel"],
        "entry_code": eff_entry_code,
        "audience_key": narrowed.get("audience_key"),
        "lang": narrowed.get("lang"),
        "variant": narrowed.get("variant"),
        "pack": narrowed.get("pack"),
        "spec": narrowed.get("spec"),
        "supported_langs": narrowed.get("supported_langs") or [],
        "needs_scope_selection": bool(narrowed.get("needs_scope_selection")),
        "needs_variant_selection": bool(narrowed.get("needs_variant_selection")),
        "scope_dimension": narrowed.get("scope_dimension"),
        "scope_prompt": narrowed.get("scope_prompt") or "",
        "scope_options": narrowed.get("scope_options") or [],
        "scope_matched": bool(narrowed.get("scope_matched", True)),
        "variant_matched": bool(narrowed.get("variant_matched", True)),
        "variant_options": narrowed.get("variant_options") or [],
        "tasks": narrowed.get("tasks") or [],
        "has_scoped_tasks": bool(narrowed.get("has_scoped_tasks")),
        "items": narrowed.get("items") or {},
        "support_contact": narrowed.get("support_contact") or {},
        "expired_policy_ids": narrowed.get("expired_policy_ids") or [],
    }


async def read_authorized_media_bytes(
    db: AsyncSession,
    *,
    model_id_or_code: str,
    item_id: str,
    entry_code: str | None = None,
    lang: str | None = None,
    variant: str | None = None,
    pack: str | None = None,
    spec: str | None = None,
    audience_key: str | None = None,
    merchant_id_for_trial: str | None = None,
    snapshot_id_for_trial: str | None = None,
    expected_event: str | None = None,
) -> tuple[str, bytes]:
    """Serve controlled display media ONLY when inside final resolved channel/5D scope AND live-valid (P0-R2)."""
    for_trial = bool(merchant_id_for_trial and snapshot_id_for_trial)
    entry_obj: ProductEntry | None = None

    if for_trial:
        merchant, pm = await _require_owned_product_and_merchant(db, merchant_id_for_trial, model_id_or_code)
        snap = (
            await db.execute(
                select(ReleaseSnapshot).where(
                    ReleaseSnapshot.merchant_id == merchant_id_for_trial,
                    ReleaseSnapshot.product_id == pm.id,
                    ReleaseSnapshot.snapshot_id == snapshot_id_for_trial,
                )
            )
        ).scalar_one_or_none()
        if snap is None:
            raise HTTPException(status_code=404, detail="候选快照不存在")
        await _guide_current(db, pm, snap)
        validity = await evaluate_snapshot_live_validity(
            db, merchant=merchant, pm=pm, snap=snap, require_all_members_valid=False
        )
        _guide_live(snap, validity)
        if guides.is_guide_snapshot(snap) and not audience_key:
            raise HTTPException(403, "请按试走范围查看指南图片")
        if not audience_key and len(validity.by_audience) == 1:
            audience_key = next(iter(validity.by_audience))
        if not audience_key:
            raise HTTPException(status_code=403, detail="请选择试走范围后查看媒体")
        media_scope = audience_key
    else:
        state = await resolve_official_product_state(
            db, model_id_or_code=model_id_or_code, entry_code=entry_code
        )
        if state.status != "v1_published":
            raise_for_unavailable_state(state)
            raise HTTPException(status_code=404, detail="该产品无受控 V1 媒体")
        assert state.merchant is not None and state.model is not None and state.snapshot is not None
        merchant, pm, snap, entry_obj = state.merchant, state.model, state.snapshot, state.entry
        if expected_event and expected_event != pm.state_event_id:
            raise HTTPException(409, "图片对应版本已更换，请重新核对面板")
        validity = await evaluate_snapshot_live_validity(db, merchant=merchant, pm=pm, snap=snap)
        try:
            narrowed = resolve_trusted_channel_and_slice(
                pm=pm, merchant=merchant, entry=entry_obj, snap=snap, validity=validity,
                entry_code=entry_code, requested_lang=lang, requested_variant=variant,
                requested_pack=pack, requested_spec=spec,
            )
        except HTTPException as exc:
            if exc.status_code == 409:
                raise HTTPException(status_code=403, detail="当前适用范围的媒体不可用") from exc
            raise
        if item_id not in narrowed["items"]:
            raise HTTPException(status_code=403, detail="当前入口或适用范围无权访问该媒体")
        media_scope = narrowed.get("audience_key")
        if not media_scope:
            # A common media item has an identical binding in every matching slice.
            media_scope = narrowed.get("common_media_audiences", {}).get(item_id)

    if not for_trial and item_id in guides.member_ids(snap.public_bundle.get(media_scope) or {}):
        guides.require(expected_event and expected_event == pm.state_event_id and state.publication
                       and state.publication.manifest_digest == snap.manifest_digest,
                       "该图片未绑定当前发布版本")
    local = validity.for_audience(media_scope or "")
    lookup = (snap.public_bundle.get(media_scope) or {}).get("lookup")
    if lookup and item_id in (lookup["photo_id"], lookup.get("device_id")) and not active_lookup(lookup, local):
        raise HTTPException(403, "面板识别依据已失效")
    b_info = local.media_binding_map.get(item_id)
    if local.whole_product_blocked or item_id not in local.authorized_media_ids or not b_info:
        raise HTTPException(status_code=403, detail="该媒体展示授权已撤回或原件不可用")
    bid, gr = b_info
    bnd = (
        await db.execute(
            select(SourceBinding).where(
                SourceBinding.merchant_id == merchant.id,
                SourceBinding.binding_id == bid,
                SourceBinding.grant_rev == gr,
            )
        )
    ).scalar_one_or_none()
    if bnd is None:
        raise HTTPException(status_code=404, detail="媒体绑定不存在")
    sv = (
        await db.execute(
            select(SourceVersion).where(
                SourceVersion.merchant_id == merchant.id,
                SourceVersion.source_id == bnd.source_id,
                SourceVersion.version_no == bnd.version_no,
            )
        )
    ).scalar_one_or_none()
    if sv is None:
        raise HTTPException(status_code=404, detail="媒体原件版本不存在")
    sv_loaded, raw = await read_private_source_bytes(
        db, merchant_id=merchant.id, source_version_id=sv.source_version_id
    )
    return sv_loaded.mime, raw
