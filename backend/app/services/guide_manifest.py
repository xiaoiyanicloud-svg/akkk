"""T15 内追加校验字段，不改变纯旧版快照摘要。"""
from __future__ import annotations

from collections import defaultdict
from datetime import timezone
from fastapi import HTTPException

from app.services import guide_directory as guides


def _time(value):
    aware = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return aware.astimezone(timezone.utc).isoformat(timespec="microseconds")


def _fields(row, names):
    if isinstance(row, dict):
        return {key: row[key] for key in names}
    return {key: getattr(row, key) for key in names}


def _protocol(snap, members, items, revs, refs, evidence):
    """用落库成员和完整版本图重算。T11 私有指针和 T13 摘录只进入摘要。"""
    frozen, slices = [], defaultdict(dict)
    for row in members:
        m = _fields(row, ("audience_key", "item_id", "rev", "origin", "decision_ids", "binding_refs",
                          "basis_digest", "interaction_key"))
        if not isinstance(row, dict):
            guides.require(row.use_mask == "public_view")
        aud, iid, rev = m["audience_key"], m["item_id"], m["rev"]
        guides.require(iid not in slices[aud])
        slices[aud][iid] = m
        ir, it = revs[iid, rev], items[iid]
        m["item"] = [it.item_kind, it.owner_item_id]
        m["revision"] = guides.digest(_fields(ir, (
            "payload", "field_state", "source_locale", "change_id", "origin_binding_id", "origin_grant_rev",
            "copy_binding_id", "copy_grant_rev")))
        m["edges"] = sorted((_fields(r, ("slot", "edge_id", "target_id", "target_rev", "role", "position",
                                         "attrs", "used_fields"))
                             for r in refs.get((iid, rev), [])), key=lambda r: (r["slot"], r["position"]))
        m["evidence"] = sorted(guides.digest(_fields(ev, (
            "evidence_id", "field_code", "member_key", "binding_id", "grant_rev", "locator",
            "excerpt", "statement", "source_role", "stance"))) for ev in evidence.get((iid, rev), []))
        frozen.append(m)
    guides.require(set(slices) == set(snap.public_bundle) and sorted(slices) == snap.scope_plan["slices"])
    heads = {}
    selected = []
    for aud, group in slices.items():
        sl = snap.public_bundle[aud]
        guides.require(sl["audience_key"] == aud and set(sl["items"]) == set(group))
        for iid, m in group.items():
            item = sl["items"][iid]
            guides.require(item["item_id"] == iid and item["rev"] == m["rev"]
                           and item["item_kind"] == items[iid].item_kind)
            heads[f"{aud}:{iid}"] = m["rev"]
            if m["origin"] != "retained":
                selected.append((aud, iid, m["rev"]))
        guides.require(guides.freeze_guides(aud, group, items, revs, refs, evidence)
                       == sl.get("guide_targets", []), "目录与冻结的对象修订不符")
    guides.require(heads == snap.expected_heads and sorted(selected) == sorted(
        (e["audience_key"], e["item_id"], e["rev"]) for e in snap.scope_plan["selected_dep_entries"]))
    return {
        "version": guides.PROTOCOL_VERSION,
        "members": guides.digest(sorted(frozen, key=lambda m: (m["audience_key"], m["item_id"]))),
        "scope": guides.digest([snap.scope_plan, snap.expected_heads, snap.renderer_version,
                                snap.snapshot_id, snap.merchant_id, snap.base_release_id, snap.built_at_revision,
                                _time(snap.created_at), _time(snap.expires_at)]),
    }


def _manifest(snap):
    return guides.digest({**_fields(snap, ("product_id", "base_event_id", "rules_version", "policy_epoch",
                                           "public_bundle", "routing_bundle", "media_manifest", "permit_manifest")),
                          "required_trials": snap.scope_plan["required_trials"]})


def seal(snap, members, items, revs, refs, evidence):
    protocol = _protocol(snap, members, items, revs, refs, evidence)
    snap.permit_manifest = {**snap.permit_manifest, "guide_protocol": protocol}
    snap.manifest_digest = _manifest(snap)
    return snap.manifest_digest


def verify(snap, members, items, revs, ref_rows, evidence):
    """全组损坏停止该快照。个别授权变化另走动态失效处理。"""
    try:
        if not guides.is_guide_snapshot(snap) and not any(
            "gi1" in (r.field_state or {}) or "guide_kind" in (r.payload or {}) for r in revs.values()
        ):
            return False
        # 停止写入时继续核验既有快照的协议版本、修订、授权与完整性。
        refs = defaultdict(list)
        for edge in ref_rows:
            refs[edge.from_id, edge.from_rev].append(edge)
        guides.require(snap.manifest_digest == _manifest(snap)
                       and snap.permit_manifest.get("guide_protocol")
                       == _protocol(snap, members, items, revs, refs, evidence),
                       "冻结清单与修订不符，请重新核对")
        return True
    except (KeyError, IndexError, TypeError, AttributeError, ValueError, OverflowError) as exc:
        raise HTTPException(409, "指南冻结依据缺失或损坏，已停止分发",
                            headers={"Cache-Control": "no-store"}) from exc
