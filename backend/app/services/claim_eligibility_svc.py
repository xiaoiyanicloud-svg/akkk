"""E6 Unified Claim Eligibility & Multi-Duty Approval Verifier (A08, A10, A15).

Single authoritative server-side gate shared by:
- GET /api/h5/models/{model_id}/claim-eligibility (read-only UI probe)
- POST /api/h5/claims (ticket submission & T05 policy/scope/cost snapshot freeze)

Enforces:
- A08: Same shipping SKU pointing to distinct physical parts blocks automated claim (409).
- A10: Unapproved policy / unknown cost / SKU-only NEVER infers free claim; strict channel isolation.
- A15: V1.0 claim_rule (F057) requires BOTH warehouse AND after_sales active approvals;
       withdrawing compatibility/spare/service decisions immediately blocks new claims (409)
       without breaking lookup/verification of already-accepted T05 tickets.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import (
    ItemRevision,
    Merchant,
    ProductModel,
    Publication,
    ReleaseMember,
    ReviewDecision,
    RevisionRef,
)
from app.services.knowledge_studio_svc import _latest_decisions_map


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_iso(val: Any) -> datetime | None:
    if not val:
        return None
    if isinstance(val, datetime):
        return val if val.tzinfo is not None else val.replace(tzinfo=timezone.utc)
    s = str(val).strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _detect_duplicate_sku_conflicts(spares: list[dict[str, Any]]) -> dict[str, list[str]]:
    """Detect non-empty SKUs that map to distinct physical part names (A08)."""
    by_sku: dict[str, set[str]] = {}
    for sp in spares:
        sku = str(sp.get("sku") or "").strip().upper()
        if not sku:
            continue
        name_i18n = sp.get("name_i18n") or {}
        if isinstance(name_i18n, dict):
            label = str(name_i18n.get("zh") or name_i18n.get("en") or "").strip()
        else:
            label = str(name_i18n).strip()
        if label:
            by_sku.setdefault(sku, set()).add(label)
    return {sku: sorted(names) for sku, names in by_sku.items() if len(names) > 1}


async def _check_latest_duties_approved(
    db: AsyncSession,
    *,
    merchant_id: str,
    product_id: str,
    item_id: str,
    rev: int,
    required_duties: tuple[str, ...],
) -> tuple[bool, str | None]:
    """Return (ok, reason) verifying latest T14 decisions for every required duty are active 'approve'."""
    rows = list(
        (
            await db.execute(
                select(ReviewDecision).where(
                    ReviewDecision.merchant_id == merchant_id,
                    ReviewDecision.product_id == product_id,
                    ReviewDecision.item_id == item_id,
                    ReviewDecision.rev == rev,
                )
            )
        )
        .scalars()
        .all()
    )
    latest = _latest_decisions_map(rows)
    # Check if ANY decision on this revision was withdrawn/rejected/conflicting
    for dec in latest.values():
        if dec.action in ("withdraw", "reject", "conflict"):
            return False, f"对象 {item_id}@r{rev} 的 {dec.duty} 核准已变更为 {dec.action}"
    for duty in required_duties:
        hit = any(d.duty == duty and d.action == "approve" for d in latest.values())
        if not hit:
            return False, f"对象 {item_id}@r{rev} 缺少有效 {duty} 职责核准"
    return True, None


async def evaluate_claim_eligibility(
    db: AsyncSession,
    *,
    model: ProductModel,
    merchant: Merchant,
    published_cfg: dict[str, Any],
    part_sku: str | None = None,
    part_ref: str | None = None,
    audience_key: str | None = None,
    entry=None,
    lang: str | None = None,
    raise_on_ineligible: bool = False,
) -> dict[str, Any]:
    """Evaluate claim eligibility uniformly for both V1.0 snapshots and legacy published configs."""
    is_amazon = (published_cfg.get("channel_compliance_profile") == "AMAZON_PURE_SUPPORT")
    channel = "AMAZON_PURE_SUPPORT" if is_amazon else "STANDARD_DIRECT"

    def _deny(status_code: int, code: str, message: str) -> dict[str, Any]:
        if raise_on_ineligible:
            raise HTTPException(status_code=status_code, detail=message)
        return {
            "eligible": False,
            "reason_code": code,
            "message": message,
            "cost_promise": "unknown",
            "channel": channel,
            "publication_id": None,
            "audience_key": audience_key,
            "part_ref": part_ref,
            "bundle_ref": None,
            "policy_ref": None,
            "claim_mode": "manual_only",
        }

    # --- Branch A: V1.0 Snapshot-backed product (read_mode='v1' or state_event_id is set) ---
    if getattr(model, "read_mode", "legacy") == "v1" or model.state_event_id:
        from app.models.db_models import ReleaseSnapshot
        from app.services.official_state_svc import evaluate_snapshot_live_validity

        if not model.state_event_id:
            return _deny(409, "product_unavailable", "正式发布状态异常，已停止受理新补件申请，请联系人工客服")
        pub = (
            await db.execute(
                select(Publication).where(
                    Publication.merchant_id == merchant.id,
                    Publication.product_id == model.id,
                    Publication.event_id == model.state_event_id,
                )
            )
        ).scalar_one_or_none()
        if pub is None or pub.action != "publish" or not pub.snapshot_id:
            return _deny(423, "product_suspended", "该产品指南已暂停分发，暂不受理新补件申请，请联系人工客服")

        snap = (
            await db.execute(
                select(ReleaseSnapshot).where(
                    ReleaseSnapshot.merchant_id == merchant.id,
                    ReleaseSnapshot.product_id == model.id,
                    ReleaseSnapshot.snapshot_id == pub.snapshot_id,
                )
            )
        ).scalar_one_or_none()
        if snap is None:
            return _deny(409, "product_unavailable", "发布快照缺失或损坏，已停止受理新补件申请")
        validity = await evaluate_snapshot_live_validity(
            db, merchant=merchant, pm=model, snap=snap, require_all_members_valid=False
        )
        if validity.whole_product_blocked:
            return _deny(409, "policy_approval_revoked", "关键核准或原件许可已失效，暂不受理新补件申请")

        from app.services.official_state_svc import resolve_trusted_channel_and_slice, parse_audience_key
        if not audience_key and len(snap.public_bundle or {}) != 1:
            return _deny(409, "unknown_scope", "请先从原入口核对适用范围")
        dims = parse_audience_key(audience_key) if audience_key else {}
        try:
            locked = resolve_trusted_channel_and_slice(
                pm=model, merchant=merchant, entry=entry, snap=snap, validity=validity,
                entry_code=entry.token_key if entry else None, requested_lang=lang or dims.get("lang"),
                requested_variant=dims.get("variant"), requested_pack=dims.get("pack"),
                requested_spec=dims.get("spec"), requested_audience_key=audience_key,
            )
        except HTTPException:
            return _deny(409, "unknown_scope", "入口或适用范围不匹配，请从原指南重新确认")
        channel = locked["locked_channel"]
        selected = locked.get("audience_key")
        if not selected or not locked.get("scope_matched") or (audience_key and selected != audience_key):
            return _deny(409, "unknown_scope", "当前入口没有明确可用的补件范围")
        audience_key = selected
        validity = validity.for_audience(selected)
        if validity.whole_product_blocked:
            return _deny(409, "policy_approval_revoked", "补件依据已改变，请向店铺核实")
        stmt = select(ReleaseMember).where(
            ReleaseMember.merchant_id == merchant.id,
            ReleaseMember.product_id == model.id,
            ReleaseMember.snapshot_id == pub.snapshot_id,
        )
        if audience_key:
            stmt = stmt.where(ReleaseMember.audience_key == audience_key)
        members = list((await db.execute(stmt)).scalars().all())

        # Fetch exact ItemRevision records for all members in this slice
        if not members:
            return _deny(400, "no_published_policy", "当前适用范围无已发布的补件政策，仅支持人工求助")

        pair_set = {(m.item_id, int(m.rev)) for m in members}
        revs = list(
            (
                await db.execute(
                    select(ItemRevision).where(
                        ItemRevision.merchant_id == merchant.id,
                        ItemRevision.product_id == model.id,
                        ItemRevision.item_id.in_([p[0] for p in pair_set]),
                    )
                )
            )
            .scalars()
            .all()
        )
        rev_by_pair = {(r.item_id, int(r.rev)): r for r in revs if (r.item_id, int(r.rev)) in pair_set}

        # Check all frozen decisions referenced by claim/spare/service/part members are still valid!
        frozen_dec_ids: set[str] = set()
        for m in members:
            for did in (m.decision_ids or []):
                if str(did).strip():
                    frozen_dec_ids.add(str(did).strip())

        # Locate claim_rule / service / spare revisions inside this frozen slice
        claim_rules: list[ItemRevision] = []
        services: list[ItemRevision] = []
        spares_revs: list[ItemRevision] = []
        for m in members:
            ir = rev_by_pair.get((m.item_id, int(m.rev)))
            if ir is None:
                continue
            pl = ir.payload or {}
            # Check item kind via payload marker or item prefix / refs
            if pl.get("kind") == "claim_rule" or m.item_id.startswith("clr_") or "claim_rule" in (m.use_mask or ""):
                claim_rules.append(ir)
            if pl.get("claim_enabled") is not None or "cost_promise" in pl or m.item_id.startswith("svc_"):
                services.append(ir)
            if "sku" in pl:
                spares_revs.append(ir)

        # Duplicate SKU check across frozen spare revisions (A08)
        sku_names: dict[str, set[str]] = {}
        for sr in spares_revs:
            sku_k = str((sr.payload or {}).get("sku") or "").strip().upper()
            part_label = str((sr.payload or {}).get("part_name") or (sr.payload or {}).get("title") or "").strip()
            if sku_k and part_label:
                sku_names.setdefault(sku_k, set()).add(part_label)
        dup_v1 = {k: sorted(v) for k, v in sku_names.items() if len(v) > 1}
        if part_sku and part_sku.strip().upper() in dup_v1:
            return _deny(409, "duplicate_sku_conflict", f"发货编码 {part_sku} 关联多个不同实物，已阻断自动申领，请转人工核实")
        if not part_sku and dup_v1:
            return _deny(409, "duplicate_sku_conflict", "当前版本存在同码异物冲突，已阻断自动申领，请转人工核实")

        # Require an explicitly enabled service policy (F113/F115/F119)
        now = _now()
        enabled_service: ItemRevision | None = None
        for svc in services:
            pl = svc.payload or {}
            if pl.get("claim_enabled") is not True:
                continue
            vf = _parse_iso(pl.get("valid_from"))
            vu = _parse_iso(pl.get("valid_until"))
            if vf and now < vf:
                continue
            if vu and now >= vu:
                return _deny(409, "policy_expired", "该补件政策已过期，暂不受理新申请，请联系客服人工核实")
            svc_ok, svc_reason = await _check_latest_duties_approved(
                db, merchant_id=merchant.id, product_id=model.id,
                item_id=svc.item_id, rev=int(svc.rev),
                required_duties=("after_sales",),
            )
            if not svc_ok:
                return _deny(409, "policy_approval_revoked", f"售后政策核准已失效：{svc_reason}")
            enabled_service = svc
            break

        if enabled_service is None:
            return _deny(400, "claim_not_enabled", "当前版本未启用补件申请政策，仅提供人工客服交接")

        # Verify claim_rule multi-duty approvals (A15: BOTH warehouse AND after_sales!) + dependency approvals
        matched_rule: ItemRevision | None = None
        if not part_ref or not claim_rules:
            return _deny(400, "part_not_mapped", "缺少已核实的配件映射，请联系原店铺")
        claim_rules = [cr for cr in claim_rules if (cr.payload or {}).get("part_ref") == part_ref
                       and str((cr.payload or {}).get("bundle_ref") or "").strip()]
        if len(claim_rules) != 1 or len([s for s in services if (s.payload or {}).get("claim_enabled") is True]) != 1:
            return _deny(409, "ambiguous_policy", "未匹配唯一补件映射和政策，请联系店铺")
        if part_sku and not any((sp.payload or {}).get("sku") == part_sku and
                                ((sp.payload or {}).get("part_ref") or sp.item_id) == part_ref for sp in spares_revs):
            return _deny(400, "unknown_sku", "发货编码与实物映射不符")
        if claim_rules:
            for cr in claim_rules:
                pl = cr.payload or {}
                if part_ref and str(pl.get("part_ref") or "") not in ("", part_ref):
                    continue
                ok_cr, cr_reason = await _check_latest_duties_approved(
                    db, merchant_id=merchant.id, product_id=model.id,
                    item_id=cr.item_id, rev=int(cr.rev),
                    required_duties=("warehouse", "after_sales"),
                )
                if not ok_cr:
                    return _deny(409, "claim_rule_incomplete_approval", f"补件映射（F057）核准不完整或已撤回：{cr_reason}")
                # Check all dependency refs (e.g. compatibility / spare / part) aren't withdrawn/rejected/conflicting
                cr_refs = list(
                    (
                        await db.execute(
                            select(RevisionRef).where(
                                RevisionRef.merchant_id == merchant.id,
                                RevisionRef.product_id == model.id,
                                RevisionRef.from_id == cr.item_id,
                                RevisionRef.from_rev == int(cr.rev),
                                RevisionRef.role == "dependency",
                            )
                        )
                    )
                    .scalars()
                    .all()
                )
                if (cr.item_id in validity.invalid_items or enabled_service.item_id in validity.invalid_items
                        or part_ref in validity.invalid_items
                        or not any(r.target_id == part_ref and (r.target_id, r.target_rev) in pair_set for r in cr_refs)):
                    return _deny(409, "dependency_withdrawn", "补件或实物依据缺失、已撤回或不属于本版")
                for rf in cr_refs:
                    if rf.target_rev is None:
                        continue
                    dep_rows = list(
                        (
                            await db.execute(
                                select(ReviewDecision).where(
                                    ReviewDecision.merchant_id == merchant.id,
                                    ReviewDecision.product_id == model.id,
                                    ReviewDecision.item_id == rf.target_id,
                                    ReviewDecision.rev == int(rf.target_rev),
                                )
                            )
                        )
                        .scalars()
                        .all()
                    )
                    dep_latest = _latest_decisions_map(dep_rows)
                    for d in dep_latest.values():
                        if d.action in ("withdraw", "reject", "conflict"):
                            return _deny(
                                409,
                                "dependency_withdrawn",
                                f"补件依赖依据 {rf.target_id}@r{rf.target_rev} 已被撤回/标记冲突（{d.action}），已停止申请",
                            )
                matched_rule = cr
                break

            if matched_rule is None:
                return _deny(400, "part_not_mapped", "所选实物未匹配有效的补件映射规则，请转人工核实")

        # Cost promise strictly read from F115 (never inferred!)
        raw_promise = str((enabled_service.payload or {}).get("cost_promise") or "unknown").strip().lower()
        cost_promise = raw_promise if raw_promise in ("free", "paid", "manual", "unknown") else "unknown"
        return {
            "eligible": True,
            "reason_code": "eligible_v1",
            "message": "满足当前已发布补件资格",
            "cost_promise": cost_promise,
            "channel": channel,
            "publication_id": pub.event_id,
            "audience_key": audience_key or (members[0].audience_key if members else None),
            "part_ref": part_ref or ((matched_rule.payload or {}).get("part_ref") if matched_rule else None),
            "bundle_ref": (matched_rule.payload or {}).get("bundle_ref") if matched_rule else None,
            "policy_ref": f"{enabled_service.item_id}@r{enabled_service.rev}",
            "claim_mode": "free_claim" if cost_promise == "free" else "policy_claim",
        }

    # --- Branch B: Legacy config_json published product ---
    if not published_cfg.get("batches"):
        return _deny(403, "not_published", "该机型尚未完成官方发布授权，暂不支持提交补件申请")

    spares_list = [sp for sp in (published_cfg.get("spares") or []) if isinstance(sp, dict)]
    dup_conflicts = _detect_duplicate_sku_conflicts(spares_list)

    if part_sku:
        sku_norm = part_sku.strip().upper()
        if sku_norm in dup_conflicts:
            return _deny(
                409,
                "duplicate_sku_conflict",
                f"发货编码 {part_sku} 同时对应多个不同实物（{' / '.join(dup_conflicts[sku_norm])}），禁止自动申领，请转人工核实",
            )
        matched_sp = next(
            (sp for sp in spares_list if str(sp.get("sku") or "").strip().upper() == sku_norm),
            None,
        )
        if matched_sp is None:
            return _deny(400, "unknown_sku", "所选配件编码未在已发布清单中，暂不支持提交补件申请")
        if matched_sp.get("allow_free_claim") is not True:
            return _deny(400, "sku_not_eligible", "所选配件不在免费补件范围内，请联系官方客服确认")
        return {
            "eligible": True,
            "reason_code": "eligible_legacy",
            "message": "满足当前已发布免费补件政策",
            "cost_promise": "free",
            "channel": channel,
            "publication_id": None,
            "audience_key": audience_key,
            "part_ref": str(matched_sp.get("sku") or "").strip() or None,
            "bundle_ref": str(matched_sp.get("sku") or "").strip() or None,
            "policy_ref": "legacy_allow_free_claim",
            "claim_mode": "free_claim",
        }

    # No part_sku specified: require at least one eligible spare and zero unresolved SKU conflicts across eligible items
    eligible_spares = [sp for sp in spares_list if sp.get("allow_free_claim") is True]
    if not eligible_spares:
        return _deny(400, "claim_not_enabled", "该机型暂未开通免费补件政策，请联系官方客服人工核实")
    for sp in eligible_spares:
        sku_norm = str(sp.get("sku") or "").strip().upper()
        if sku_norm and sku_norm in dup_conflicts:
            return _deny(
                409,
                "duplicate_sku_conflict",
                f"发货编码 {sku_norm} 存在同码异物冲突，请指定具体配件或联系人工客服",
            )

    return {
        "eligible": True,
        "reason_code": "eligible_legacy",
        "message": "配件未指定，只能提交店铺核实，费用待确认",
        "cost_promise": "unknown",
        "channel": channel,
        "publication_id": None,
        "audience_key": audience_key,
        "part_ref": None,
        "bundle_ref": None,
        "policy_ref": "legacy_allow_free_claim",
        "claim_mode": "policy_claim",
    }
