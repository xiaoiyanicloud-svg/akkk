"""E2 Private Knowledge Archive (T10-T14): stable items, immutable revisions, refs, evidence & decisions."""
from __future__ import annotations

from collections import deque
from datetime import datetime, timezone
import hashlib
import json
from typing import Any, Literal
import uuid

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import (
    EvidenceLink,
    ExtractionChunk,
    ItemRevision,
    ProductModel,
    ProfileItem,
    ReviewDecision,
    RevisionRef,
    SourceBinding,
    SourceVersion,
)

ALLOWED_ITEM_KINDS = frozenset({
    "identity",
    "variant",
    "scope",
    "part",
    "pack_line",
    "spare",
    "claim_rule",
    "feature",
    "spec",
    "task",
    "step",
    "block",
    "fault",
    "safety",
    "service",
    "manual",
    "media",
    "presentation",
    "translation",
})

ALLOWED_REF_ROLES = frozenset({"dependency", "navigation"})
ALLOWED_SOURCE_ROLES = frozenset({
    "manufacturer_doc",
    "manufacturer_reply",
    "physical_photo",
    "cs_note",
    "customer_quote",
})
NON_FACTUAL_ROLES = frozenset({"cs_note", "customer_quote"})
ALLOWED_STANCES = frozenset({"support", "challenge"})
ALLOWED_DUTIES = frozenset({"tech", "warehouse", "after_sales", "ops", "owner_auth"})
ALLOWED_DECISION_ACTIONS = frozenset({"pending", "approve", "reject", "conflict", "withdraw"})
ALLOWED_ORIGINS = frozenset({"manual", "ai_adopted", "migration", "restoration"})

# Mandatory duties derived automatically by item_kind (never hardcoded as "passed")
DEFAULT_REQUIRED_DUTIES: dict[str, tuple[str, ...]] = {
    "identity": ("tech", "owner_auth"),
    "variant": ("tech",),
    "scope": ("tech",),
    "part": ("warehouse", "tech"),
    "pack_line": ("warehouse",),
    "spare": ("warehouse",),
    "claim_rule": ("warehouse", "after_sales"),
    "feature": ("tech",),
    "spec": ("tech",),
    "task": ("tech", "ops"),
    "step": ("tech",),
    "block": ("tech",),
    "fault": ("tech", "after_sales"),
    "safety": ("tech", "owner_auth"),
    "service": ("after_sales",),
    "manual": ("ops",),
    "media": ("ops",),
    "presentation": ("ops",),
    "translation": ("ops",),
}

ItemKind = Literal[
    "identity", "variant", "scope", "part", "pack_line", "spare", "claim_rule",
    "feature", "spec", "task", "step", "block", "fault", "safety", "service",
    "manual", "media", "presentation", "translation",
]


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


def _canonical_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(data: Any) -> str:
    return hashlib.sha256(_canonical_json(data).encode("utf-8")).hexdigest()


def _validate_locator(locator: dict[str, Any] | None) -> dict[str, Any] | None:
    if locator is None:
        return None
    if not isinstance(locator, dict):
        raise HTTPException(status_code=422, detail="证据位置 locator 必须是对象")
    loc_type = str(locator.get("type") or "").strip().lower()
    if loc_type == "pdf":
        page = locator.get("page")
        if not isinstance(page, int) or isinstance(page, bool) or page < 1:
            raise HTTPException(status_code=422, detail="PDF 证据页码必须是大于等于 1 的整数")
        return {"type": "pdf", "page": page, "note": str(locator.get("note") or "")[:200] or None}
    if loc_type == "text":
        start = locator.get("start")
        end = locator.get("end")
        paragraph = locator.get("paragraph")
        if start is not None or end is not None:
            if not isinstance(start, int) or not isinstance(end, int) or start < 0 or end <= start:
                raise HTTPException(status_code=422, detail="文本证据偏移须满足 0 <= start < end")
            return {"type": "text", "start": start, "end": end}
        if isinstance(paragraph, str) and paragraph.strip():
            return {"type": "text", "paragraph": paragraph.strip()[:200]}
        raise HTTPException(status_code=422, detail="文本证据须提供有效 start/end 偏移或 paragraph 标识")
    if loc_type == "table":
        header = str(locator.get("header") or "").strip()
        cell = str(locator.get("cell") or "").strip()
        if not header or not cell:
            raise HTTPException(status_code=422, detail="表格证据须同时提供 header 表头与 cell 单元格定位")
        page = locator.get("page")
        out: dict[str, Any] = {"type": "table", "header": header[:120], "cell": cell[:120]}
        if page is not None:
            if not isinstance(page, int) or page < 1:
                raise HTTPException(status_code=422, detail="表格证据页码必须 >= 1")
            out["page"] = page
        return out
    if loc_type == "image":
        try:
            x, y, w, h = float(locator["x"]), float(locator["y"]), float(locator["w"]), float(locator["h"])
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail="图片证据框须包含相对坐标 x, y, w, h") from exc
        if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0 and w > 0.0 and h > 0.0 and x + w <= 1.0001 and y + h <= 1.0001):
            raise HTTPException(status_code=422, detail="图片证据相对坐标须位于 [0, 1] 范围内且宽高大于 0")
        return {"type": "image", "x": round(x, 4), "y": round(y, 4), "w": round(w, 4), "h": round(h, 4)}
    if loc_type == "video":
        start_ms = locator.get("start_ms")
        end_ms = locator.get("end_ms")
        if not isinstance(start_ms, int) or not isinstance(end_ms, int) or start_ms < 0 or end_ms <= start_ms:
            raise HTTPException(status_code=422, detail="视频证据须提供有效毫秒半开区间 [start_ms, end_ms)")
        return {"type": "video", "start_ms": start_ms, "end_ms": end_ms}
    raise HTTPException(status_code=422, detail="不支持的证据定位类型，仅允许 pdf/text/table/image/video")


async def _require_owned_product(db: AsyncSession, merchant_id: str, product_id: str) -> ProductModel:
    pm = (
        await db.execute(
            select(ProductModel).where(ProductModel.id == product_id, ProductModel.merchant_id == merchant_id)
        )
    ).scalar_one_or_none()
    if pm is None:
        raise HTTPException(status_code=404, detail="机型不存在或无权访问")
    return pm


async def _verify_product_binding_usable(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    binding_id: str,
    grant_rev: int,
    require_display_copy: bool = False,
    guide_internal: bool = False,
) -> SourceBinding:
    bnd = (
        await db.execute(
            select(SourceBinding).where(
                SourceBinding.merchant_id == merchant_id,
                SourceBinding.product_id == product_id,
                SourceBinding.binding_id == binding_id,
                SourceBinding.grant_rev == grant_rev,
            )
        )
    ).scalar_one_or_none()
    if bnd is None:
        raise HTTPException(status_code=422, detail=f"找不到归属本机型的原件许可绑定 {binding_id}@r{grant_rev}")
    if bnd.context_key.startswith("gi1:") and not guide_internal:
        raise HTTPException(403, "请从原件重新取得本次使用授权")
    if bnd.decision == "revoke":
        raise HTTPException(status_code=422, detail=f"原件许可 {binding_id}@r{grant_rev} 已被撤销，不可引用")
    latest_bnd = (
        await db.execute(
            select(SourceBinding)
            .where(
                SourceBinding.merchant_id == merchant_id,
                SourceBinding.product_id == product_id,
                SourceBinding.binding_id == binding_id,
            )
            .order_by(SourceBinding.grant_rev.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if latest_bnd is None or latest_bnd.decision == "revoke":
        raise HTTPException(status_code=422, detail=f"原件许可 {binding_id} 已被撤销，不可继续引用或保留")
    if require_display_copy and "display_copy" not in (bnd.rights or []):
        raise HTTPException(status_code=422, detail=f"原件许可 {binding_id}@r{grant_rev} 未授予展示副本权限 (display_copy)")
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
        raise HTTPException(status_code=422, detail="所引用的原件版本当前不可用或已被隔离")
    return bnd


def _compute_basis_key(
    *,
    item_id: str,
    rev: int,
    field_code: str,
    member_key: str,
    payload: dict[str, Any],
    field_state: dict[str, Any],
    refs_summary: list[dict[str, Any]],
    evidence_rows: list[EvidenceLink],
) -> str:
    ev_sig = sorted(
        [
            {
                "evidence_id": e.evidence_id,
                "binding_id": e.binding_id,
                "grant_rev": e.grant_rev,
                "locator": e.locator,
                "excerpt": e.excerpt,
                "statement": e.statement,
                "source_role": e.source_role,
                "stance": e.stance,
            }
            for e in evidence_rows
        ],
        key=lambda x: x["evidence_id"],
    )
    return _digest({
        "item_id": item_id,
        "rev": rev,
        "field_code": field_code,
        "member_key": member_key,
        "payload": payload,
        "field_state": field_state,
        "refs": sorted(refs_summary, key=lambda r: (r["slot"], r["position"], r["target_id"], r["target_rev"] or 0)),
        "evidence": ev_sig,
        "rules_version": 1,
    })


def _latest_decisions_map(decisions: list[ReviewDecision]) -> dict[tuple[str, int, str, str, str], ReviewDecision]:
    latest: dict[tuple[str, int, str, str, str], ReviewDecision] = {}
    for d in decisions:
        key = (d.item_id, int(d.rev), d.field_code, d.member_key, d.duty)
        cur = latest.get(key)
        if cur is None or int(d.round_no) > int(cur.round_no):
            latest[key] = d
    return latest


def _summarize_item_approval(
    *,
    item: ProfileItem,
    head_rev: int,
    latest_decisions: dict[tuple[str, int, str, str, str], ReviewDecision],
    basis_key_for_root: str | None = None,
) -> dict[str, Any]:
    required_duties = list(DEFAULT_REQUIRED_DUTIES.get(item.item_kind, ("tech",)))
    per_duty: list[dict[str, Any]] = []
    has_conflict = False
    has_withdrawn = False
    has_rejected = False
    approved_count = 0

    # Collect any decisions for this exact (item_id, head_rev)
    matching = [
        d for (iid, rev, _fc, _mk, _dt), d in latest_decisions.items()
        if iid == item.item_id and rev == head_rev
    ]
    by_duty: dict[str, list[ReviewDecision]] = {}
    for d in matching:
        by_duty.setdefault(d.duty, []).append(d)

    for duty in required_duties:
        rows = sorted(by_duty.get(duty, []), key=lambda x: x.created_at, reverse=True)
        if not rows:
            per_duty.append({"duty": duty, "action": "missing", "decision_id": None, "basis_valid": False})
            continue
        top = rows[0]
        basis_valid = True if basis_key_for_root is None else (top.basis_key == basis_key_for_root or top.field_code != "ROOT")
        if top.action == "approve" and basis_valid:
            approved_count += 1
        elif top.action == "conflict":
            has_conflict = True
        elif top.action == "withdraw":
            has_withdrawn = True
        elif top.action == "reject":
            has_rejected = True
        per_duty.append({
            "duty": duty,
            "action": top.action,
            "decision_id": top.decision_id,
            "field_code": top.field_code,
            "member_key": top.member_key,
            "round_no": int(top.round_no),
            "business_person": top.business_person,
            "decision_at": _iso(top.decision_at),
            "reason": top.reason,
            "basis_valid": basis_valid,
        })

    if has_conflict:
        status = "conflict"
    elif has_rejected:
        status = "rejected"
    elif has_withdrawn:
        status = "withdrawn"
    elif required_duties and approved_count == len(required_duties):
        status = "approved"
    else:
        status = "pending"

    return {
        "status": status,
        "required_duties": required_duties,
        "approved_count": approved_count,
        "duties": per_duty,
    }


def _detect_dependency_cycle(edges: dict[str, set[str]]) -> list[str] | None:
    """Return a cycle path if a directed dependency cycle exists, else None."""
    state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=done
    stack: list[str] = []

    def dfs(node: str) -> list[str] | None:
        state[node] = 1
        stack.append(node)
        for nxt in sorted(edges.get(node, ())):
            st = state.get(nxt, 0)
            if st == 1:
                idx = stack.index(nxt)
                return stack[idx:] + [nxt]
            if st == 0:
                found = dfs(nxt)
                if found:
                    return found
        stack.pop()
        state[node] = 2
        return None

    for node in sorted(edges.keys()):
        if state.get(node, 0) == 0:
            found = dfs(node)
            if found:
                return found
    return None


def _ref_to_dict(r: RevisionRef) -> dict[str, Any]:
    return {
        "edge_id": r.edge_id,
        "slot": r.slot,
        "target_id": r.target_id,
        "target_rev": int(r.target_rev) if r.target_rev is not None else None,
        "role": r.role,
        "position": int(r.position),
        "attrs": r.attrs or {},
        "used_fields": list(r.used_fields or []),
    }


def _evidence_to_dict(e: EvidenceLink) -> dict[str, Any]:
    return {
        "evidence_id": e.evidence_id,
        "item_id": e.item_id,
        "rev": int(e.rev),
        "field_code": e.field_code,
        "member_key": e.member_key,
        "binding_id": e.binding_id,
        "grant_rev": int(e.grant_rev) if e.grant_rev is not None else None,
        "locator": e.locator,
        "excerpt": e.excerpt,
        "statement": e.statement,
        "source_role": e.source_role,
        "originator": e.originator,
        "recorded_by": e.recorded_by,
        "provided_at": _iso(e.provided_at),
        "stance": e.stance,
        "scope_note": e.scope_note,
        "created_at": _iso(e.created_at),
    }


def _decision_to_dict(d: ReviewDecision) -> dict[str, Any]:
    return {
        "decision_id": d.decision_id,
        "item_id": d.item_id,
        "rev": int(d.rev),
        "field_code": d.field_code,
        "member_key": d.member_key,
        "duty": d.duty,
        "round_no": int(d.round_no),
        "action": d.action,
        "basis_key": d.basis_key,
        "evidence_set": list(d.evidence_set or []),
        "business_person": d.business_person,
        "authority_ref": d.authority_ref,
        "recorded_by": d.recorded_by,
        "decision_at": _iso(d.decision_at),
        "recorded_at": _iso(d.recorded_at),
        "reason": d.reason,
        "supersedes_id": d.supersedes_id,
        "carried_from_id": d.carried_from_id,
        "group_id": d.group_id,
    }


# =============================================================================
# Read: GET /products/{product_id}/work
# =============================================================================


async def get_product_work(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    item_kind: str | None = None,
    item_id: str | None = None,
    include_archived: bool = False,
    guide_internal: bool = False,
) -> dict[str, Any]:
    pm = await _require_owned_product(db, merchant_id, product_id)

    stmt = select(ProfileItem).where(
        ProfileItem.merchant_id == merchant_id,
        ProfileItem.product_id == product_id,
    )
    if item_kind:
        stmt = stmt.where(ProfileItem.item_kind == item_kind)
    if item_id:
        stmt = stmt.where(ProfileItem.item_id == item_id)
    if not include_archived:
        stmt = stmt.where(ProfileItem.archived_at.is_(None))
    items = list((await db.execute(stmt.order_by(ProfileItem.created_at.asc()))).scalars().all())

    if not items:
        return {
            "product_id": pm.id,
            "model_code": pm.code,
            "draft_revision": int(pm.draft_revision or 0),
            "row_revision": int(pm.row_revision or 0),
            "state_event_id": pm.state_event_id,
            "items": [],
        }

    item_ids = [i.item_id for i in items]
    revs_all = list(
        (
            await db.execute(
                select(ItemRevision).where(
                    ItemRevision.merchant_id == merchant_id,
                    ItemRevision.product_id == product_id,
                    ItemRevision.item_id.in_(item_ids),
                )
            )
        )
        .scalars()
        .all()
    )
    rev_map: dict[tuple[str, int], ItemRevision] = {(r.item_id, int(r.rev)): r for r in revs_all}

    refs_all = list(
        (
            await db.execute(
                select(RevisionRef).where(
                    RevisionRef.merchant_id == merchant_id,
                    RevisionRef.product_id == product_id,
                    RevisionRef.from_id.in_(item_ids),
                )
            )
        )
        .scalars()
        .all()
    )
    refs_by_ir: dict[tuple[str, int], list[RevisionRef]] = {}
    for rf in refs_all:
        refs_by_ir.setdefault((rf.from_id, int(rf.from_rev)), []).append(rf)

    ev_all = list(
        (
            await db.execute(
                select(EvidenceLink).where(
                    EvidenceLink.merchant_id == merchant_id,
                    EvidenceLink.product_id == product_id,
                    EvidenceLink.item_id.in_(item_ids),
                )
            )
        )
        .scalars()
        .all()
    )
    ev_by_ir: dict[tuple[str, int], list[EvidenceLink]] = {}
    for ev in ev_all:
        ev_by_ir.setdefault((ev.item_id, int(ev.rev)), []).append(ev)

    dec_all = list(
        (
            await db.execute(
                select(ReviewDecision).where(
                    ReviewDecision.merchant_id == merchant_id,
                    ReviewDecision.product_id == product_id,
                    ReviewDecision.item_id.in_(item_ids),
                )
            )
        )
        .scalars()
        .all()
    )
    latest_dec = _latest_decisions_map(dec_all)

    out_items: list[dict[str, Any]] = []
    for it in items:
        hr = int(it.head_rev)
        rev_row = rev_map.get((it.item_id, hr))
        if not guide_internal and rev_row and "gi1" in (rev_row.field_state or {}):
            continue  # 向导需按原授权重新投影，不能通过旧工作稿取回受限摘录。
        ir_refs = sorted(refs_by_ir.get((it.item_id, hr), []), key=lambda x: (x.slot, int(x.position)))
        ir_ev = ev_by_ir.get((it.item_id, hr), [])
        ir_decs = [d for d in dec_all if d.item_id == it.item_id and int(d.rev) == hr]
        approval = _summarize_item_approval(item=it, head_rev=hr, latest_decisions=latest_dec)
        out_items.append({
            "item_id": it.item_id,
            "item_kind": it.item_kind,
            "owner_item_id": it.owner_item_id,
            "stable_key": it.stable_key,
            "head_rev": hr,
            "archived_at": _iso(it.archived_at),
            "created_by": it.created_by,
            "created_at": _iso(it.created_at),
            "revision": {
                "rev": hr,
                "prev_rev": rev_row.prev_rev if rev_row else None,
                "schema_version": rev_row.schema_version if rev_row else 1,
                "payload": rev_row.payload if rev_row else {},
                "field_state": rev_row.field_state if rev_row else {},
                "changed_paths": list(rev_row.changed_paths or []) if rev_row else [],
                "source_locale": rev_row.source_locale if rev_row else "zh",
                "origin": rev_row.origin if rev_row else "manual",
                "reason": rev_row.reason if rev_row else None,
                "edited_by": rev_row.edited_by if rev_row else it.created_by,
                "draft_revision": int(rev_row.draft_revision) if rev_row else 0,
                "origin_binding_id": rev_row.origin_binding_id if rev_row else None,
                "origin_grant_rev": rev_row.origin_grant_rev if rev_row else None,
                "copy_binding_id": rev_row.copy_binding_id if rev_row else None,
                "copy_grant_rev": rev_row.copy_grant_rev if rev_row else None,
                "created_at": _iso(rev_row.created_at) if rev_row else None,
            },
            "refs": [_ref_to_dict(r) for r in ir_refs],
            "evidence": [_evidence_to_dict(e) for e in ir_ev],
            "decisions": [_decision_to_dict(d) for d in sorted(ir_decs, key=lambda x: (x.duty, x.round_no))],
            "approval": approval,
        })

    return {
        "product_id": pm.id,
        "model_code": pm.code,
        "draft_revision": int(pm.draft_revision or 0),
        "row_revision": int(pm.row_revision or 0),
        "state_event_id": pm.state_event_id,
        "items": out_items,
    }


# =============================================================================
# Write: POST /products/{product_id}/changes (Single Atomic Transaction)
# =============================================================================


async def apply_product_changes(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    actor_id: str,
    request_key: str,
    operations: list[dict[str, Any]],
    reason: str | None = None,
    lookup_authorized: bool = False,
    guide_internal: bool = False,
) -> dict[str, Any]:
    cleaned_key = (request_key or "").strip()
    if (guide_internal and lookup_authorized) or cleaned_key.startswith("gi1:") != guide_internal:
        raise HTTPException(403, "不允许复用其他入口的请求键")
    if not cleaned_key or len(cleaned_key) > 128:
        raise HTTPException(status_code=400, detail="缺少有效的 request_key（1-128 字符）")
    if not operations:
        raise HTTPException(status_code=400, detail="至少需要一条对象变更")

    pm = await _require_owned_product(db, merchant_id, product_id)
    req_digest = _digest({"product_id": product_id, "operations": operations, "reason": (reason or "").strip() or None})

    # Idempotency replay check by (merchant_id, product_id, request_key)
    existing_head = (
        await db.execute(
            select(ItemRevision).where(
                ItemRevision.merchant_id == merchant_id,
                ItemRevision.product_id == product_id,
                ItemRevision.request_key == cleaned_key,
            )
        )
    ).scalar_one_or_none()
    if existing_head is not None:
        if existing_head.request_digest != req_digest:
            raise HTTPException(status_code=409, detail="同一 request_key 已用于不同变更内容，请更换请求键")
        batch_rows = list(
            (
                await db.execute(
                    select(ItemRevision)
                    .where(
                        ItemRevision.merchant_id == merchant_id,
                        ItemRevision.product_id == product_id,
                        ItemRevision.change_id == existing_head.change_id,
                    )
                    .order_by(ItemRevision.item_id.asc())
                )
            )
            .scalars()
            .all()
        )
        return {
            "change_id": existing_head.change_id,
            "draft_revision": int(pm.draft_revision or 0),
            "applied": [{"item_id": r.item_id, "rev": int(r.rev)} for r in batch_rows],
            "unchanged": [],
            "idempotent_replay": True,
        }

    # Load existing items, head revisions, and dependency refs for optimistic + cycle checks
    existing_items = {
        it.item_id: it
        for it in (
            await db.execute(
                select(ProfileItem).where(ProfileItem.merchant_id == merchant_id, ProfileItem.product_id == product_id)
            )
        )
        .scalars()
        .all()
    }
    by_stable: dict[tuple[str, str], ProfileItem] = {
        (it.item_kind, it.stable_key): it for it in existing_items.values()
    }
    existing_revs = {
        (r.item_id, int(r.rev)): r
        for r in (
            await db.execute(
                select(ItemRevision).where(ItemRevision.merchant_id == merchant_id, ItemRevision.product_id == product_id)
            )
        )
        .scalars()
        .all()
    }
    existing_refs = list(
        (
            await db.execute(
                select(RevisionRef).where(RevisionRef.merchant_id == merchant_id, RevisionRef.product_id == product_id)
            )
        )
        .scalars()
        .all()
    )

    # 原表、图片和回执为同一组受保护的修订。普通编辑器不能用改类型或引用绕过核对。
    protected = {
        iid for (iid, _), row in existing_revs.items()
        if (row.payload or {}).get("lookup_kind")
    }
    guide_ids = {iid for (iid, _), r in existing_revs.items() if "gi1" in (r.field_state or {})}
    # First pass: validate operations & assign item_ids for new items
    seen_targets: set[str] = set()
    staged_ops: list[dict[str, Any]] = []
    new_stable_keys: dict[tuple[str, str], str] = {}

    for raw in operations:
        kind = str(raw.get("item_kind") or "").strip()
        if kind not in ALLOWED_ITEM_KINDS:
            raise HTTPException(status_code=422, detail=f"不支持的对象种类: {kind}")

        origin = str(raw.get("origin") or "manual").strip()
        if origin not in ALLOWED_ORIGINS:
            raise HTTPException(status_code=422, detail=f"不支持的变更来源: {origin}")

        raw_item_id = (str(raw.get("item_id")).strip() if raw.get("item_id") else "") or None
        expected_rev = raw.get("expected_rev")
        stable_key = (str(raw.get("stable_key") or "").strip()) or None

        if raw_item_id and raw_item_id in existing_items:
            it = existing_items[raw_item_id]
            if it.item_kind != kind:
                raise HTTPException(status_code=422, detail=f"对象 {raw_item_id} 类型不可变（现有 {it.item_kind}，传入 {kind}）")
            cur_rev = int(it.head_rev)
            if expected_rev is None or int(expected_rev) != cur_rev:
                raise HTTPException(
                    status_code=409,
                    detail=f"对象 {raw_item_id} 已被他人修改：当前修订 r{cur_rev}，预期 r{expected_rev}",
                )
            item_id = raw_item_id
            is_new = False
            prev_rev_row = existing_revs.get((item_id, cur_rev))
        elif raw_item_id and raw_item_id not in existing_items:
            # Explicit new item_id (useful for intra-batch references)
            if expected_rev not in (None, 0):
                raise HTTPException(status_code=404, detail=f"对象 {raw_item_id} 不存在或无权访问")
            item_id = raw_item_id
            stable_key = stable_key or item_id
            if (kind, stable_key) in by_stable or (kind, stable_key) in new_stable_keys:
                raise HTTPException(status_code=409, detail=f"同类型稳定键已存在: {kind}/{stable_key}")
            new_stable_keys[(kind, stable_key)] = item_id
            is_new = True
            prev_rev_row = None
        else:
            if expected_rev not in (None, 0):
                raise HTTPException(status_code=422, detail="新建对象 expected_rev 必须为 0 或省略")
            item_id = f"itm_{uuid.uuid4().hex[:16]}"
            stable_key = stable_key or item_id
            if (kind, stable_key) in by_stable or (kind, stable_key) in new_stable_keys:
                raise HTTPException(status_code=409, detail=f"同类型稳定键已存在: {kind}/{stable_key}")
            new_stable_keys[(kind, stable_key)] = item_id
            is_new = True
            prev_rev_row = None

        if item_id in seen_targets:
            raise HTTPException(status_code=422, detail=f"同一批次内重复提交对象: {item_id}")
        seen_targets.add(item_id)

        payload = raw.get("payload")
        if not isinstance(payload, dict):
            raise HTTPException(status_code=422, detail=f"对象 {item_id} 的 payload 必须是 JSON 对象")
        if not guide_internal and (
            item_id in guide_ids or "guide_kind" in payload
            or (isinstance(raw.get("field_state"), dict) and "gi1" in raw["field_state"])
            or str(raw.get("owner_item_id") or "").strip() in guide_ids
        ):
            raise HTTPException(422, "请在产品向导中修改本项及其证据")
        if guide_internal and (not (raw.get("field_state") or {}).get("gi1")
                               or not payload.get("guide_kind") or (not is_new and item_id not in guide_ids)):
            raise HTTPException(422, "向导只能创建或修改向导对象")
        if not lookup_authorized and (item_id in protected or "lookup_kind" in payload):
            raise HTTPException(status_code=422, detail="请从适配表核对入口保存此项")
        mode = payload.get("maintenance_mode")
        if kind == "task" and mode is not None:
            if mode not in ("self_service", "professional"):
                raise HTTPException(status_code=422, detail="耗材任务必须选择用户自助或专业人员处理")
            for key, label, length in (
                ("compatible_part", "适配耗材标记", 120),
                ("compatibility_cue", "实物核对方法", 300),
            ):
                value = payload.get(key)
                if not isinstance(value, str) or not value.strip() or len(value.strip()) > length:
                    raise HTTPException(status_code=422, detail=f"请填写可核对的{label}（最多 {length} 字）")
            if mode == "professional" and any(
                isinstance(ref, dict) and ref.get("slot") == "steps" for ref in (raw.get("refs") or [])
            ):
                raise HTTPException(status_code=422, detail="仅专业人员处理的任务不能对客配置自助操作步骤")
        field_state = raw.get("field_state") or {}
        if not isinstance(field_state, dict):
            raise HTTPException(status_code=422, detail="field_state 必须是 JSON 对象")

        owner_item_id = (str(raw.get("owner_item_id")).strip() if raw.get("owner_item_id") else None)
        origin_binding_id = (str(raw.get("origin_binding_id")).strip() if raw.get("origin_binding_id") else None)
        origin_grant_rev = raw.get("origin_grant_rev")
        copy_binding_id = (str(raw.get("copy_binding_id")).strip() if raw.get("copy_binding_id") else None)
        copy_grant_rev = raw.get("copy_grant_rev")

        if origin_binding_id:
            if origin_grant_rev is None:
                raise HTTPException(status_code=422, detail="origin_binding_id 必须搭配 origin_grant_rev")
            await _verify_product_binding_usable(
                db, merchant_id=merchant_id, product_id=product_id,
                binding_id=origin_binding_id, grant_rev=int(origin_grant_rev), guide_internal=guide_internal,
            )
        if copy_binding_id:
            if copy_grant_rev is None:
                raise HTTPException(status_code=422, detail="copy_binding_id 必须搭配 copy_grant_rev")
            await _verify_product_binding_usable(
                db, merchant_id=merchant_id, product_id=product_id,
                binding_id=copy_binding_id, grant_rev=int(copy_grant_rev), guide_internal=guide_internal,
                require_display_copy=True,
            )

        norm_refs: list[dict[str, Any]] = []
        pos_seen: set[tuple[str, int]] = set()
        for idx, rf in enumerate(raw.get("refs") or []):
            slot = str(rf.get("slot") or "").strip()
            target_id = str(rf.get("target_id") or "").strip()
            if not guide_internal and target_id in guide_ids:
                raise HTTPException(422, "禁止在普通对象中引用向导私稿")
            if not lookup_authorized and target_id in protected:
                raise HTTPException(status_code=422, detail="适配依据只能由对应查询入口引用")
            if not slot or not target_id:
                raise HTTPException(status_code=422, detail="引用边必须包含 slot 和 target_id")
            role = str(rf.get("role") or "dependency").strip()
            if role not in ALLOWED_REF_ROLES:
                raise HTTPException(status_code=422, detail=f"引用角色仅允许 dependency/navigation，当前: {role}")
            pos = int(rf.get("position") if rf.get("position") is not None else idx)
            if (slot, pos) in pos_seen:
                raise HTTPException(status_code=422, detail=f"引用槽位 {slot} 序号 {pos} 重复")
            pos_seen.add((slot, pos))
            target_rev = rf.get("target_rev")
            if target_rev is not None:
                target_rev = int(target_rev)
            norm_refs.append({
                "slot": slot,
                "edge_id": str(rf.get("edge_id") or f"edg_{uuid.uuid4().hex[:12]}").strip(),
                "target_id": target_id,
                "target_rev": target_rev,
                "role": role,
                "position": pos,
                "attrs": rf.get("attrs") if isinstance(rf.get("attrs"), dict) else {},
                "used_fields": [str(f).strip() for f in (rf.get("used_fields") or []) if str(f).strip()],
            })

        norm_ev: list[dict[str, Any]] = []
        for ev in raw.get("evidence") or []:
            fc = str(ev.get("field_code") or "ROOT").strip().upper()
            mk = str(ev.get("member_key") or "root").strip()
            srole = str(ev.get("source_role") or "manufacturer_doc").strip()
            if srole not in ALLOWED_SOURCE_ROLES:
                raise HTTPException(status_code=422, detail=f"不支持的证据来源角色: {srole}")
            stance = str(ev.get("stance") or "support").strip()
            if stance not in ALLOWED_STANCES:
                raise HTTPException(status_code=422, detail=f"证据立场仅支持 support/challenge，当前: {stance}")
            bnd_id = (str(ev.get("binding_id")).strip() if ev.get("binding_id") else None)
            gr_rev = ev.get("grant_rev")
            locator = _validate_locator(ev.get("locator"))
            excerpt = (str(ev.get("excerpt")).strip()[:2000] if ev.get("excerpt") else None)
            statement = (str(ev.get("statement")).strip()[:2000] if ev.get("statement") else None)
            originator = (str(ev.get("originator")).strip()[:128] if ev.get("originator") else None)
            if bnd_id:
                if gr_rev is None:
                    raise HTTPException(status_code=422, detail="引用原件绑定证据时必须指定 grant_rev")
                await _verify_product_binding_usable(
                    db, merchant_id=merchant_id, product_id=product_id,
                    binding_id=bnd_id, grant_rev=int(gr_rev), guide_internal=guide_internal,
                )
            elif not statement or not originator:
                raise HTTPException(status_code=422, detail="无绑定原件的证据必须同时提供 originator 责任人与 statement 书面陈述")
            ev_run_id = (str(ev.get("run_id")).strip() if ev.get("run_id") else None)
            ev_chunk_key = (str(ev.get("chunk_key")).strip() if ev.get("chunk_key") else None)
            if ev_run_id or ev_chunk_key:
                if not (ev_run_id and ev_chunk_key):
                    raise HTTPException(status_code=422, detail="证据引用 T09 提取来源时须同时提供 run_id 和 chunk_key")
                ec_row = (
                    await db.execute(
                        select(ExtractionChunk).where(
                            ExtractionChunk.merchant_id == merchant_id,
                            ExtractionChunk.run_id == ev_run_id,
                            ExtractionChunk.chunk_key == ev_chunk_key,
                        )
                    )
                ).scalar_one_or_none()
                if ec_row is None or ec_row.state not in ("succeeded", "partial"):
                    raise HTTPException(status_code=422, detail=f"找不到有效的提取区间来源 {ev_run_id}/{ev_chunk_key}")
            norm_ev.append({
                "field_code": fc,
                "member_key": mk,
                "binding_id": bnd_id,
                "grant_rev": int(gr_rev) if gr_rev is not None else None,
                "locator": locator,
                "excerpt": excerpt,
                "statement": statement,
                "source_role": srole,
                "originator": originator,
                "run_id": ev_run_id,
                "chunk_key": ev_chunk_key,
                "stance": stance,
                "scope_note": (str(ev.get("scope_note")).strip()[:500] if ev.get("scope_note") else None),
            })

        # Optional: preserve selected valid evidence rows from this same item's previous revision
        raw_preserve = raw.get("preserve_evidence_ids")
        preserve_ids_specified = raw_preserve is not None
        preserve_ids: list[str] = []
        if raw_preserve is not None:
            if not isinstance(raw_preserve, list):
                raise HTTPException(status_code=422, detail="preserve_evidence_ids 必须是数组")
            seen_p: set[str] = set()
            for pid in raw_preserve:
                s = str(pid or "").strip()
                if s and s not in seen_p:
                    seen_p.add(s)
                    preserve_ids.append(s)

        preserved_ev: list[dict[str, Any]] = []
        prev_ev_rows: list[EvidenceLink] = []
        if not is_new and prev_rev_row is not None and (preserve_ids_specified):
            prev_ev_rows = list(
                (
                    await db.execute(
                        select(EvidenceLink).where(
                            EvidenceLink.merchant_id == merchant_id,
                            EvidenceLink.product_id == product_id,
                            EvidenceLink.item_id == item_id,
                            EvidenceLink.rev == int(prev_rev_row.rev),
                        )
                    )
                )
                .scalars()
                .all()
            )
            prev_ev_map = {e.evidence_id: e for e in prev_ev_rows}
            missing_p = [pid for pid in preserve_ids if pid not in prev_ev_map]
            if missing_p:
                raise HTTPException(
                    status_code=422,
                    detail=f"preserve_evidence_ids 包含不属于 {item_id}@r{int(prev_rev_row.rev)} 的无效依据: {', '.join(missing_p)}",
                )
            for pid in preserve_ids:
                src_ev = prev_ev_map[pid]
                if src_ev.binding_id:
                    if src_ev.grant_rev is None:
                        raise HTTPException(status_code=422, detail=f"保留依据 {pid} 缺少有效的 grant_rev")
                    await _verify_product_binding_usable(
                        db,
                        merchant_id=merchant_id,
                        product_id=product_id,
                        binding_id=src_ev.binding_id,
                        grant_rev=int(src_ev.grant_rev),
                        guide_internal=guide_internal,
                    )
                preserved_ev.append({
                    "field_code": src_ev.field_code,
                    "member_key": src_ev.member_key,
                    "binding_id": src_ev.binding_id,
                    "grant_rev": int(src_ev.grant_rev) if src_ev.grant_rev is not None else None,
                    "locator": src_ev.locator,
                    "excerpt": src_ev.excerpt,
                    "statement": src_ev.statement,
                    "source_role": src_ev.source_role,
                    "originator": src_ev.originator,
                    "run_id": src_ev.run_id,
                    "chunk_key": src_ev.chunk_key,
                    "stance": src_ev.stance,
                    "scope_note": src_ev.scope_note,
                    "provided_at": src_ev.provided_at,
                })
        elif preserve_ids:
            raise HTTPException(status_code=422, detail="新建对象不能保留历史依据 preserve_evidence_ids")

        archive_flag = bool(raw.get("archive", False))
        # No-op check when updating existing item without payload/refs/evidence/archive change
        if not is_new and prev_rev_row is not None and not norm_ev:
            prev_refs = [
                {
                    "slot": r.slot,
                    "target_id": r.target_id,
                    "target_rev": int(r.target_rev) if r.target_rev is not None else None,
                    "role": r.role,
                    "position": int(r.position),
                    "attrs": r.attrs or {},
                    "used_fields": list(r.used_fields or []),
                }
                for r in sorted(
                    [r for r in existing_refs if r.from_id == item_id and int(r.from_rev) == int(prev_rev_row.rev)],
                    key=lambda x: (x.slot, int(x.position)),
                )
            ]
            new_refs_cmp = [
                {k: rf[k] for k in ("slot", "target_id", "target_rev", "role", "position", "attrs", "used_fields")}
                for rf in sorted(norm_refs, key=lambda x: (x["slot"], x["position"]))
            ]
            same_archived = archive_flag == (existing_items[item_id].archived_at is not None)
            same_preserved = (not preserve_ids_specified) or (set(preserve_ids) == {e.evidence_id for e in prev_ev_rows})
            if (
                prev_rev_row.payload == payload
                and (prev_rev_row.field_state or {}) == field_state
                and prev_refs == new_refs_cmp
                and same_archived
                and same_preserved
            ):
                staged_ops.append({"item_id": item_id, "unchanged": True, "rev": int(prev_rev_row.rev)})
                continue

        # Compute changed_paths
        prev_payload = prev_rev_row.payload if prev_rev_row else {}
        changed_paths = sorted(
            k for k in (set(prev_payload.keys()) | set(payload.keys()))
            if prev_payload.get(k) != payload.get(k)
        )
        if archive_flag:
            changed_paths.append("__archived__")

        staged_ops.append({
            "unchanged": False,
            "is_new": is_new,
            "item_id": item_id,
            "item_kind": kind,
            "stable_key": stable_key or (existing_items[item_id].stable_key if not is_new else item_id),
            "owner_item_id": owner_item_id,
            "prev_rev": int(existing_items[item_id].head_rev) if not is_new else None,
            "new_rev": (int(existing_items[item_id].head_rev) + 1) if not is_new else 1,
            "payload": payload,
            "field_state": field_state,
            "changed_paths": changed_paths,
            "source_locale": str(raw.get("source_locale") or "zh")[:16],
            "origin": origin,
            "reason": (str(raw.get("reason")).strip()[:500] if raw.get("reason") else None) or ((reason or "").strip()[:500] or None),
            "origin_binding_id": origin_binding_id,
            "origin_grant_rev": int(origin_grant_rev) if origin_grant_rev is not None else None,
            "copy_binding_id": copy_binding_id,
            "copy_grant_rev": int(copy_grant_rev) if copy_grant_rev is not None else None,
            "refs": norm_refs,
            "evidence": [*preserved_ev, *norm_ev],
            "archive": archive_flag,
        })

    changed_ops = [op for op in staged_ops if not op["unchanged"]]
    unchanged_ops = [{"item_id": op["item_id"], "rev": op["rev"]} for op in staged_ops if op["unchanged"]]
    if not changed_ops:
        return {
            "change_id": None,
            "draft_revision": int(pm.draft_revision or 0),
            "applied": [],
            "unchanged": unchanged_ops,
            "idempotent_replay": False,
        }

    # Build projected item map & validate owner_item_id, ref targets, and dependency DAG cycles
    projected_rev_by_item: dict[str, int] = {iid: int(it.head_rev) for iid, it in existing_items.items()}
    for op in changed_ops:
        projected_rev_by_item[op["item_id"]] = op["new_rev"]

    for op in changed_ops:
        if op["owner_item_id"] and op["owner_item_id"] not in projected_rev_by_item:
            raise HTTPException(status_code=422, detail=f"从属父对象 {op['owner_item_id']} 不存在或不属于当前机型")
        for rf in op["refs"]:
            tid = rf["target_id"]
            if tid not in projected_rev_by_item:
                raise HTTPException(status_code=422, detail=f"引用目标 {tid} 不存在或不属于当前机型")
            if rf["role"] == "dependency":
                if rf["target_rev"] is None:
                    # Allow intra-batch auto-pin only for brand-new target in same batch
                    matching_op = next((x for x in changed_ops if x["item_id"] == tid), None)
                    if matching_op is not None:
                        rf["target_rev"] = matching_op["new_rev"]
                    else:
                        raise HTTPException(status_code=422, detail=f"强依赖边 {rf['slot']} -> {tid} 必须指定精确 target_rev")
                else:
                    exists_exact = (tid, rf["target_rev"]) in existing_revs or any(
                        x["item_id"] == tid and x["new_rev"] == rf["target_rev"] for x in changed_ops
                    )
                    if not exists_exact:
                        raise HTTPException(status_code=422, detail=f"强依赖目标修订 {tid}@r{rf['target_rev']} 不存在")

    # Cycle detection across projected head graph
    dep_graph: dict[str, set[str]] = {}
    changed_ids = {op["item_id"] for op in changed_ops}
    for r in existing_refs:
        if r.role != "dependency" or r.from_id in changed_ids:
            continue
        it = existing_items.get(r.from_id)
        if it and int(it.head_rev) == int(r.from_rev):
            dep_graph.setdefault(r.from_id, set()).add(r.target_id)
    for op in changed_ops:
        for rf in op["refs"]:
            if rf["role"] == "dependency":
                dep_graph.setdefault(op["item_id"], set()).add(rf["target_id"])
    cycle = _detect_dependency_cycle(dep_graph)
    if cycle:
        raise HTTPException(status_code=422, detail=f"强依赖引用存在循环: {' -> '.join(cycle)}")

    # Commit atomically
    change_id = f"chg_{uuid.uuid4().hex[:16]}"
    next_draft_rev = int(pm.draft_revision or 0) + 1
    next_row_rev = int(pm.row_revision or 0) + 1
    changed_ops_sorted = sorted(changed_ops, key=lambda x: x["item_id"])
    now = _now()

    try:
        # 1) Create new T10 rows with head_rev=0 first
        created_items: dict[str, ProfileItem] = {}
        for op in changed_ops_sorted:
            if op["is_new"]:
                it = ProfileItem(
                    item_id=op["item_id"],
                    merchant_id=merchant_id,
                    product_id=product_id,
                    item_kind=op["item_kind"],
                    owner_item_id=op["owner_item_id"],
                    stable_key=op["stable_key"],
                    head_rev=0,
                    archived_at=now if op["archive"] else None,
                    created_by=actor_id,
                    created_at=now,
                )
                db.add(it)
                created_items[op["item_id"]] = it
        await db.flush()

        # 2) Append T11 revisions (only first sorted row stores request_key)
        applied_summary: list[dict[str, Any]] = []
        for idx, op in enumerate(changed_ops_sorted):
            ir = ItemRevision(
                id=f"ir_{uuid.uuid4().hex[:20]}",
                merchant_id=merchant_id,
                product_id=product_id,
                item_id=op["item_id"],
                rev=op["new_rev"],
                prev_rev=op["prev_rev"],
                schema_version=1,
                payload=op["payload"],
                field_state=op["field_state"],
                changed_paths=op["changed_paths"],
                source_locale=op["source_locale"],
                change_id=change_id,
                request_key=cleaned_key if idx == 0 else None,
                request_digest=req_digest,
                edited_by=actor_id,
                origin=op["origin"],
                reason=op["reason"],
                draft_revision=next_draft_rev,
                origin_binding_id=op["origin_binding_id"],
                origin_grant_rev=op["origin_grant_rev"],
                copy_binding_id=op["copy_binding_id"],
                copy_grant_rev=op["copy_grant_rev"],
                created_at=now,
            )
            db.add(ir)
            await db.flush()

            # 3) Write T12 refs
            for rf in op["refs"]:
                db.add(
                    RevisionRef(
                        id=f"ref_{uuid.uuid4().hex[:20]}",
                        merchant_id=merchant_id,
                        product_id=product_id,
                        from_id=op["item_id"],
                        from_rev=op["new_rev"],
                        slot=rf["slot"],
                        edge_id=rf["edge_id"],
                        target_id=rf["target_id"],
                        target_rev=rf["target_rev"],
                        role=rf["role"],
                        position=rf["position"],
                        attrs=rf["attrs"],
                        used_fields=rf["used_fields"],
                        created_at=now,
                    )
                )

            # 4) Write T13 evidence links
            ev_ids: list[str] = []
            for ev in op["evidence"]:
                ev_id = f"ev_{uuid.uuid4().hex[:16]}"
                ev_ids.append(ev_id)
                db.add(
                    EvidenceLink(
                        evidence_id=ev_id,
                        merchant_id=merchant_id,
                        product_id=product_id,
                        item_id=op["item_id"],
                        rev=op["new_rev"],
                        field_code=ev["field_code"],
                        member_key=ev["member_key"],
                        binding_id=ev["binding_id"],
                        grant_rev=ev["grant_rev"],
                        locator=ev["locator"],
                        excerpt=ev["excerpt"],
                        statement=ev["statement"],
                        source_role=ev["source_role"],
                        originator=ev["originator"],
                        recorded_by=actor_id,
                        provided_at=ev.get("provided_at") or now,
                        run_id=ev.get("run_id"),
                        chunk_key=ev.get("chunk_key"),
                        stance=ev["stance"],
                        scope_note=ev["scope_note"],
                        created_at=now,
                    )
                )

            # 5) Advance T10 head pointer
            it = created_items[op["item_id"]] if op["is_new"] else existing_items[op["item_id"]]
            it.head_rev = op["new_rev"]
            if op["owner_item_id"] is not None:
                it.owner_item_id = op["owner_item_id"]
            if op["archive"]:
                it.archived_at = it.archived_at or now
            elif not op["is_new"]:
                it.archived_at = None

            applied_summary.append({
                "item_id": op["item_id"],
                "item_kind": op["item_kind"],
                "rev": op["new_rev"],
                "prev_rev": op["prev_rev"],
                "changed_paths": op["changed_paths"],
                "evidence_ids": ev_ids,
            })

        # 6) Advance T03 draft_revision & row_revision (NEVER touch config_json!)
        pm.draft_revision = next_draft_rev
        pm.row_revision = next_row_rev
        if lookup_authorized or guide_internal:
            await db.flush()
        else:
            await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="并发写入冲突，请查询原请求键或刷新后重试") from exc
    except Exception:
        await db.rollback()
        raise

    return {
        "change_id": change_id,
        "draft_revision": next_draft_rev,
        "applied": applied_summary,
        "unchanged": unchanged_ops,
        "idempotent_replay": False,
    }


# =============================================================================
# Read: GET /products/{product_id}/impact
# =============================================================================


async def compute_impact(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    item_id: str | None = None,
    rev: int | None = None,
    binding_id: str | None = None,
    grant_rev: int | None = None,
) -> dict[str, Any]:
    await _require_owned_product(db, merchant_id, product_id)
    if not item_id and not binding_id:
        raise HTTPException(status_code=400, detail="请指定 item_id 或 binding_id 以反查影响")

    items = {
        it.item_id: it
        for it in (
            await db.execute(
                select(ProfileItem).where(ProfileItem.merchant_id == merchant_id, ProfileItem.product_id == product_id)
            )
        )
        .scalars()
        .all()
    }
    refs = list(
        (
            await db.execute(
                select(RevisionRef).where(RevisionRef.merchant_id == merchant_id, RevisionRef.product_id == product_id)
            )
        )
        .scalars()
        .all()
    )
    decisions = list(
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

    seed_nodes: set[tuple[str, int | None]] = set()
    binding_evidence_hits: list[dict[str, Any]] = []

    if binding_id:
        ev_stmt = select(EvidenceLink).where(
            EvidenceLink.merchant_id == merchant_id,
            EvidenceLink.product_id == product_id,
            EvidenceLink.binding_id == binding_id,
        )
        if grant_rev is not None:
            ev_stmt = ev_stmt.where(EvidenceLink.grant_rev == grant_rev)
        for ev in (await db.execute(ev_stmt)).scalars().all():
            seed_nodes.add((ev.item_id, int(ev.rev)))
            binding_evidence_hits.append({
                "evidence_id": ev.evidence_id,
                "item_id": ev.item_id,
                "rev": int(ev.rev),
                "field_code": ev.field_code,
            })

        ir_stmt = select(ItemRevision).where(
            ItemRevision.merchant_id == merchant_id,
            ItemRevision.product_id == product_id,
            (ItemRevision.origin_binding_id == binding_id) | (ItemRevision.copy_binding_id == binding_id),
        )
        for ir in (await db.execute(ir_stmt)).scalars().all():
            if (grant_rev is None or (ir.origin_binding_id == binding_id and ir.origin_grant_rev == grant_rev)
                    or (ir.copy_binding_id == binding_id and ir.copy_grant_rev == grant_rev)):
                seed_nodes.add((ir.item_id, int(ir.rev)))

    if item_id:
        if item_id not in items:
            raise HTTPException(status_code=404, detail="目标对象不存在或无权访问")
        seed_nodes.add((item_id, rev))

    # Reverse BFS along T12 edges
    incoming: dict[str, list[RevisionRef]] = {}
    for rf in refs:
        incoming.setdefault(rf.target_id, []).append(rf)

    visited: set[tuple[str, int]] = set()
    queue: deque[tuple[str, int | None, int]] = deque()
    for nid, nrev in seed_nodes:
        queue.append((nid, nrev, 0))

    affected_draft: list[dict[str, Any]] = []
    affected_history: list[dict[str, Any]] = []
    while queue:
        cur_id, cur_rev, depth = queue.popleft()
        for rf in incoming.get(cur_id, []):
            if cur_rev is not None and rf.target_rev is not None and int(rf.target_rev) != int(cur_rev):
                continue
            key = (rf.from_id, int(rf.from_rev))
            if key in visited:
                continue
            visited.add(key)
            holder = items.get(rf.from_id)
            is_head = bool(holder and int(holder.head_rev) == int(rf.from_rev))
            entry = {
                "item_id": rf.from_id,
                "item_kind": holder.item_kind if holder else "unknown",
                "rev": int(rf.from_rev),
                "is_current_draft": is_head,
                "via_slot": rf.slot,
                "via_role": rf.role,
                "target_id": cur_id,
                "target_rev": int(rf.target_rev) if rf.target_rev is not None else None,
                "used_fields": list(rf.used_fields or []),
                "depth": depth + 1,
            }
            if is_head:
                affected_draft.append(entry)
            else:
                affected_history.append(entry)
            queue.append((rf.from_id, int(rf.from_rev), depth + 1))

    affected_keys = {(a["item_id"], a["rev"]) for a in affected_draft + affected_history}
    for nid, nrev in seed_nodes:
        if nrev is not None:
            affected_keys.add((nid, nrev))
        elif nid in items:
            affected_keys.add((nid, int(items[nid].head_rev)))

    latest_dec = _latest_decisions_map(decisions)
    affected_approvals = [
        {
            "decision_id": d.decision_id,
            "item_id": d.item_id,
            "rev": int(d.rev),
            "field_code": d.field_code,
            "duty": d.duty,
            "action": d.action,
            "business_person": d.business_person,
        }
        for (iid, drev, _fc, _mk, _dt), d in latest_dec.items()
        if (iid, drev) in affected_keys and d.action == "approve"
    ]

    # 正式使用只读当前发布事件冻结的成员。草稿头、历史引用和已暂停版本不代表在用。
    from app.models.db_models import ReleaseMember
    from app.services.official_state_svc import resolve_official_product_state, evaluate_snapshot_live_validity
    state = await resolve_official_product_state(db, model_id_or_code=product_id)
    active = []
    if (state.status == "v1_published" and state.snapshot and state.publication and state.merchant
            and state.merchant.id == merchant_id and state.model and state.model.id == product_id):
        live = await evaluate_snapshot_live_validity(db, merchant=state.merchant, pm=state.model, snap=state.snapshot)
        members = (await db.scalars(select(ReleaseMember).where(
            ReleaseMember.merchant_id == merchant_id, ReleaseMember.product_id == product_id,
            ReleaseMember.snapshot_id == state.snapshot.snapshot_id,
        ).order_by(ReleaseMember.audience_key, ReleaseMember.item_id))).all()
        for member in members:
            direct = bool(binding_id and any(
                br.get("binding_id") == binding_id and (grant_rev is None or br.get("grant_rev") == grant_rev)
                for br in member.binding_refs or []
            ))
            if not (direct or (member.item_id, member.rev) in affected_keys
                    or (member.item_id == item_id and rev is None)):
                continue
            validity = live.for_audience(member.audience_key)
            active.append({
                "event_id": state.publication.event_id, "release_no": state.publication.release_no,
                "audience_key": member.audience_key, "item_id": member.item_id, "rev": member.rev,
                "use_mask": member.use_mask, "origin": member.origin,
                "available": not validity.whole_product_blocked and member.item_id in validity.valid_item_ids,
            })
    return {
        "official_status": state.status, "published_members": active,
        "query": {"item_id": item_id, "rev": rev, "binding_id": binding_id, "grant_rev": grant_rev},
        "binding_evidence_hits": binding_evidence_hits,
        "affected_draft_items": affected_draft,
        "affected_historical_revisions": affected_history,
        "affected_approvals_to_recheck": affected_approvals,
    }


# =============================================================================
# Write: POST /products/{product_id}/decisions (T14 Review Decisions)
# =============================================================================


async def record_review_decisions(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    actor_id: str,
    request_key: str,
    decisions: list[dict[str, Any]],
    lookup_authorized: bool = False,
    guide_internal: bool = False,
) -> dict[str, Any]:
    cleaned_key = (request_key or "").strip()
    if (guide_internal and lookup_authorized) or cleaned_key.startswith("gi1:") != guide_internal:
        raise HTTPException(403, "不允许复用其他入口的请求键")
    if not cleaned_key or len(cleaned_key) > 128:
        raise HTTPException(status_code=400, detail="缺少有效的 request_key")
    if not decisions:
        raise HTTPException(status_code=400, detail="至少需要一条核准决定")

    await _require_owned_product(db, merchant_id, product_id)
    req_digest = _digest({"product_id": product_id, "decisions": decisions})

    dup = (
        await db.execute(
            select(ReviewDecision).where(
                ReviewDecision.merchant_id == merchant_id,
                ReviewDecision.product_id == product_id,
                ReviewDecision.request_key == cleaned_key,
            )
        )
    ).scalar_one_or_none()
    if dup is not None:
        if dup.request_digest != req_digest:
            raise HTTPException(status_code=409, detail="同一 request_key 已提交过不同核准决定")
        group_rows = list(
            (
                await db.execute(
                    select(ReviewDecision)
                    .where(
                        ReviewDecision.merchant_id == merchant_id,
                        ReviewDecision.product_id == product_id,
                        ReviewDecision.group_id == dup.group_id,
                    )
                    .order_by(ReviewDecision.created_at.asc())
                )
            )
            .scalars()
            .all()
        )
        return {
            "group_id": dup.group_id,
            "decisions": [_decision_to_dict(r) for r in group_rows],
            "idempotent_replay": True,
        }

    group_id = f"grp_{uuid.uuid4().hex[:16]}"
    now = _now()
    created_rows: list[ReviewDecision] = []

    try:
        for idx, raw in enumerate(decisions):
            item_id = str(raw.get("item_id") or "").strip()
            rev = raw.get("rev")
            field_code = str(raw.get("field_code") or "ROOT").strip().upper()
            member_key = str(raw.get("member_key") or "root").strip()
            duty = str(raw.get("duty") or "").strip()
            action = str(raw.get("action") or "").strip()
            business_person = str(raw.get("business_person") or "").strip()
            if not item_id or rev is None:
                raise HTTPException(status_code=422, detail="核准决定必须指定 item_id 与精确 rev")
            rev = int(rev)
            if duty not in ALLOWED_DUTIES:
                raise HTTPException(status_code=422, detail=f"不支持的核准职责: {duty}")
            if action not in ALLOWED_DECISION_ACTIONS:
                raise HTTPException(status_code=422, detail=f"不支持的核准动作: {action}")
            if not business_person:
                raise HTTPException(status_code=422, detail="必须填写实际业务确认人 business_person")

            ir = (
                await db.execute(
                    select(ItemRevision).where(
                        ItemRevision.merchant_id == merchant_id,
                        ItemRevision.product_id == product_id,
                        ItemRevision.item_id == item_id,
                        ItemRevision.rev == rev,
                    )
                )
            ).scalar_one_or_none()
            if ir is None:
                raise HTTPException(status_code=404, detail=f"目标修订 {item_id}@r{rev} 不存在或无权访问")

            if "gi1" in (ir.field_state or {}) and not guide_internal and action not in ("withdraw", "reject", "conflict"):
                raise HTTPException(422, "请在产品向导核对当前整项及其证据")
            if guide_internal and "gi1" not in (ir.field_state or {}):
                raise HTTPException(422, "不能在向导中登记其他对象")
            if not lookup_authorized and (ir.payload or {}).get("lookup_kind"):
                raise HTTPException(status_code=422, detail="请从适配表核对入口登记对应修订的回执")
            # Verify evidence_set belongs to exact (merchant, product, item, rev)
            ev_ids = [str(e).strip() for e in (raw.get("evidence_set") or []) if str(e).strip()]
            ev_rows: list[EvidenceLink] = []
            if ev_ids:
                found_evs = list(
                    (
                        await db.execute(
                            select(EvidenceLink).where(
                                EvidenceLink.merchant_id == merchant_id,
                                EvidenceLink.product_id == product_id,
                                EvidenceLink.item_id == item_id,
                                EvidenceLink.rev == rev,
                                EvidenceLink.evidence_id.in_(ev_ids),
                            )
                        )
                    )
                    .scalars()
                    .all()
                )
                found_ids = {e.evidence_id for e in found_evs}
                missing = [eid for eid in ev_ids if eid not in found_ids]
                if missing:
                    raise HTTPException(
                        status_code=422,
                        detail=f"evidence_set 包含不属于 {item_id}@r{rev} 的无效依据: {', '.join(missing)}",
                    )
                ev_rows = found_evs

            # Customer quotes / CS notes cannot substantiate technical or warehouse approvals!
            if action == "approve" and duty in ("tech", "warehouse"):
                factual_support = [
                    e for e in ev_rows
                    if e.stance == "support" and e.source_role not in NON_FACTUAL_ROLES
                ]
                if not factual_support:
                    raise HTTPException(
                        status_code=422,
                        detail=f"职责 {duty} 的核准至少需要 1 条有效厂家/实物证据（客服笔记与买家原话不能替代事实依据）",
                    )

            prev = (
                await db.execute(
                    select(ReviewDecision)
                    .where(
                        ReviewDecision.merchant_id == merchant_id,
                        ReviewDecision.product_id == product_id,
                        ReviewDecision.item_id == item_id,
                        ReviewDecision.rev == rev,
                        ReviewDecision.field_code == field_code,
                        ReviewDecision.member_key == member_key,
                        ReviewDecision.duty == duty,
                    )
                    .order_by(ReviewDecision.round_no.desc())
                    .limit(1)
                )
            ).scalar_one_or_none()

            expected_prev_id = raw.get("expected_prev_decision_id")
            if expected_prev_id is not None:
                actual_prev_id = prev.decision_id if prev else None
                if str(expected_prev_id or "") != str(actual_prev_id or ""):
                    raise HTTPException(
                        status_code=409,
                        detail=f"审批状态已变更：当前上一决定为 {actual_prev_id}，预期 {expected_prev_id}",
                    )

            refs_rows = list(
                (
                    await db.execute(
                        select(RevisionRef).where(
                            RevisionRef.merchant_id == merchant_id,
                            RevisionRef.product_id == product_id,
                            RevisionRef.from_id == item_id,
                            RevisionRef.from_rev == rev,
                        )
                    )
                )
                .scalars()
                .all()
            )
            basis_key = _compute_basis_key(
                item_id=item_id,
                rev=rev,
                field_code=field_code,
                member_key=member_key,
                payload=ir.payload or {},
                field_state=ir.field_state or {},
                refs_summary=[_ref_to_dict(r) for r in refs_rows],
                evidence_rows=ev_rows,
            )

            decision_at_raw = raw.get("decision_at")
            if isinstance(decision_at_raw, str) and decision_at_raw.strip():
                try:
                    decision_at = datetime.fromisoformat(decision_at_raw.replace("Z", "+00:00"))
                    if decision_at.tzinfo is None:
                        decision_at = decision_at.replace(tzinfo=timezone.utc)
                except ValueError as exc:
                    raise HTTPException(status_code=422, detail="decision_at 时间格式无效") from exc
            else:
                decision_at = now

            row = ReviewDecision(
                decision_id=f"dec_{uuid.uuid4().hex[:16]}",
                merchant_id=merchant_id,
                product_id=product_id,
                item_id=item_id,
                rev=rev,
                field_code=field_code,
                member_key=member_key,
                duty=duty,
                round_no=(int(prev.round_no) + 1) if prev else 1,
                action=action,
                basis_key=basis_key,
                evidence_set=sorted(set(ev_ids)),
                business_person=business_person[:128],
                authority_ref=(str(raw.get("authority_ref")).strip()[:256] if raw.get("authority_ref") else None),
                recorded_by=actor_id,
                decision_at=decision_at,
                recorded_at=now,
                reason=(str(raw.get("reason")).strip()[:500] if raw.get("reason") else None),
                supersedes_id=prev.decision_id if prev else None,
                carried_from_id=(str(raw.get("carried_from_id")).strip() if raw.get("carried_from_id") else None),
                request_key=cleaned_key if idx == 0 else None,
                request_digest=req_digest,
                group_id=group_id,
                created_at=now,
            )
            db.add(row)
            created_rows.append(row)

        # Bump product row_revision on any invalidating decision so concurrent
        # publish_candidate CAS checks serialize cleanly against withdraw/reject/conflict.
        if any(r.action in ("withdraw", "reject", "conflict") for r in created_rows):
            pm_row = (
                await db.execute(
                    select(ProductModel).where(
                        ProductModel.merchant_id == merchant_id,
                        ProductModel.id == product_id,
                    )
                )
            ).scalar_one_or_none()
            if pm_row is not None:
                pm_row.row_revision = int(pm_row.row_revision or 0) + 1

        if lookup_authorized or guide_internal:
            await db.flush()
        else:
            await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="核准并发冲突，请刷新后重试") from exc
    except Exception:
        await db.rollback()
        raise

    return {
        "group_id": group_id,
        "decisions": [_decision_to_dict(r) for r in created_rows],
        "idempotent_replay": False,
    }


# =============================================================================
# Owner-Only Private Task Preview (T10-T14, Zero Public Exposure)
# =============================================================================


async def build_private_task_preview(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    task_id: str,
) -> dict[str, Any]:
    await _require_owned_product(db, merchant_id, product_id)
    work = await get_product_work(db, merchant_id=merchant_id, product_id=product_id, include_archived=False)
    by_id = {it["item_id"]: it for it in work["items"]}
    task = by_id.get(task_id)
    if task is None or task["item_kind"] != "task":
        raise HTTPException(status_code=404, detail="未找到该任务对象")

    ordered_steps: list[dict[str, Any]] = []
    safety_items: list[dict[str, Any]] = []
    parts_used: list[dict[str, Any]] = []
    failure_exits: list[dict[str, Any]] = []
    gaps: list[str] = []

    if task["approval"]["status"] != "approved":
        gaps.append(f"任务本体待核准（当前 {task['approval']['approved_count']}/{len(task['approval']['required_duties'])}）")

    for rf in task["refs"]:
        target = by_id.get(rf["target_id"])
        if not target:
            gaps.append(f"引用对象缺失：{rf['target_id']}")
            continue
        if rf["slot"] == "steps":
            ordered_steps.append({
                "position": rf["position"],
                "item_id": target["item_id"],
                "rev": rf["target_rev"],
                "title": target["revision"]["payload"].get("title") or target["stable_key"],
                "instruction": target["revision"]["payload"].get("instruction") or "",
                "success_check": target["revision"]["payload"].get("success_check") or "",
                "approval_status": target["approval"]["status"],
                "evidence_count": len(target["evidence"]),
            })
            if target["approval"]["status"] != "approved":
                gaps.append(f"步骤「{target['revision']['payload'].get('title') or target['item_id']}」尚未完成核准")
        elif rf["slot"] == "safety":
            safety_items.append({
                "item_id": target["item_id"],
                "rev": rf["target_rev"],
                "title": target["revision"]["payload"].get("title") or "安全提示",
                "text": target["revision"]["payload"].get("text") or "",
                "approval_status": target["approval"]["status"],
            })
        elif rf["slot"] in ("parts", "pack_lines"):
            parts_used.append({
                "item_id": target["item_id"],
                "item_kind": target["item_kind"],
                "rev": rf["target_rev"],
                "payload": target["revision"]["payload"],
                "approval_status": target["approval"]["status"],
            })
        elif rf["slot"] == "failure_exit":
            failure_exits.append({
                "item_id": target["item_id"],
                "item_kind": target["item_kind"],
                "rev": rf["target_rev"],
                "title": target["revision"]["payload"].get("title") or target["stable_key"],
                "payload": target["revision"]["payload"],
                "approval_status": target["approval"]["status"],
            })

    if not ordered_steps:
        gaps.append("尚未添加任何操作步骤")
    if not failure_exits:
        gaps.append("尚未配置失败/未恢复交接出口")

    return {
        "preview_mode": "PRIVATE_OWNER_DRAFT",
        "publishable": False,
        "product_id": product_id,
        "task_id": task_id,
        "task_rev": task["head_rev"],
        "title": task["revision"]["payload"].get("title") or task["stable_key"],
        "goal": task["revision"]["payload"].get("goal") or "",
        "approval": task["approval"],
        "safety": safety_items,
        "parts_and_pack": parts_used,
        "steps": sorted(ordered_steps, key=lambda x: x["position"]),
        "failure_exits": failure_exits,
        "gaps": gaps,
    }
