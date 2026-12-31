"""L07 向导的持续授权校验，拟放入 app/services/guide_rights.py。

在官方有效性校验之外复核向导的父授权和原始核准。仅返回范围内的失效项。
调用方另验 T12 闭包和冻结清单，按同一范围、同一根排除整个失效组。
签发事务在提交前用 lock=True 再查，保留产品版本条件更新。此处不提交事务。
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
import re
from types import SimpleNamespace

from fastapi import HTTPException
from sqlalchemy import or_, select, tuple_, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import (
    EvidenceLink, ItemRevision, ProfileItem, ReleaseMember, ReviewDecision,
    RevisionRef, SourceBinding, SourceVersion,
)
from app.services import knowledge_studio_svc as studio
from app.services import official_state_svc as official
from app.services.guide_objects import confirmations, context_note, object_id
from app.services.guide_sources import DISPLAY, PREFIX, TAG, check_rights, require, scope


@dataclass
class _Rows:
    versions: dict = field(default_factory=dict)
    grants: dict = field(default_factory=lambda: defaultdict(dict))
    revocations: dict = field(default_factory=lambda: defaultdict(list))
    items: dict = field(default_factory=dict)
    evidence: dict = field(default_factory=lambda: defaultdict(dict))
    refs: dict = field(default_factory=lambda: defaultdict(list))
    decisions: dict = field(default_factory=lambda: defaultdict(dict))


def _pin(ref):
    require(isinstance(ref, dict) and set(ref) == {
        "binding_id", "grant_rev", "source_id", "version_no", "digest", "epoch",
    }, "缺少原始许可指针")
    for key in ("binding_id", "source_id"):
        require(isinstance(ref[key], str) and 0 < len(ref[key]) <= 64, "原件标识无效")
    for key in ("grant_rev", "version_no", "epoch"):
        require(type(ref[key]) is int and ref[key] > 0, "原件版本无效")
    require(re.fullmatch(r"[0-9a-f]{64}", ref["digest"]), "原件摘要无效")
    return ref["source_id"], ref["version_no"]


async def _load(db, mid, pid, item_ids, pairs, bids, lock):
    rows = _Rows()

    async def read(stmt):
        # 会话可能已读过 T07。取得锁后禁止沿用身份映射中的旧列值。
        return (await db.scalars(stmt.execution_options(populate_existing=True))).all()

    if pairs:
        t7 = (SourceVersion.merchant_id == mid,
              tuple_(SourceVersion.source_id, SourceVersion.version_no).in_(sorted(pairs)))
        stmt = select(SourceVersion).where(*t7).order_by(SourceVersion.source_id, SourceVersion.version_no)
        if lock:
            if db.get_bind().dialect.name == "sqlite":
                # SQLite 忽略 FOR UPDATE。仅签发时取得写锁，不改变授权代次。
                await db.execute(update(SourceVersion).where(*t7)
                                 .values(access_epoch=SourceVersion.access_epoch)
                                 .execution_options(synchronize_session=False))
            else:
                stmt = stmt.with_for_update(of=SourceVersion)
        for sv in await read(stmt):
            rows.versions[sv.source_id, sv.version_no] = sv

        # 先锁 T07，再重新获取 T08，包括与本次使用无关但会改变同一 T07 代次的撤权。
        grants = select(SourceBinding).where(
            SourceBinding.merchant_id == mid,
            or_(SourceBinding.binding_id.in_(sorted(bids)),
                (SourceBinding.decision == "revoke") &
                tuple_(SourceBinding.source_id, SourceBinding.version_no).in_(sorted(pairs))))
        for b in await read(grants):
            if b.binding_id in bids:
                rows.grants[b.binding_id][b.grant_rev] = b
            if b.decision == "revoke":
                rows.revocations[b.source_id, b.version_no].append(b)

    def local(cls, column):
        return select(cls).where(cls.merchant_id == mid, cls.product_id == pid, column.in_(item_ids))

    for item in await read(local(ProfileItem, ProfileItem.item_id)):
        rows.items[item.item_id] = item
    for ev in await read(local(EvidenceLink, EvidenceLink.item_id)):
        rows.evidence[ev.item_id, ev.rev][ev.evidence_id] = ev
    for ref in await read(local(RevisionRef, RevisionRef.from_id)):
        rows.refs[ref.from_id, ref.from_rev].append(studio._ref_to_dict(ref))
    for dec in await read(local(ReviewDecision, ReviewDecision.item_id)):
        rows.decisions[dec.item_id, dec.rev][dec.decision_id] = dec
    return rows


def _history(rows, pin, *, pid, channel, category, display, derived, anchor, now, allow_manual_fallback=False, lang="zh"):
    """从采用时的精确授权开始检查每次交替，不允许以最新授权覆盖历史断档。"""
    pair = _pin(pin)
    sv = rows.versions[pair]
    bid, first = pin["binding_id"], pin["grant_rev"]
    history = rows.grants[bid]
    original = history[first]
    require(sv.digest == pin["digest"] and sv.ingest_state == "ready" and not sv.blocked_at,
            "原件已失效或被隔离")
    require(original.product_id == pid, "许可归属不符")
    # access_epoch 属于整份原件。仅当增量可完全归因于其他绑定撤回时，
    # 才允许当前独立用途继续。当前绑定撤权由下方逐修订检查永久拦截。
    delta = sv.access_epoch - pin["epoch"]
    if delta:
        unrelated = sum(b.binding_id != bid and official._ensure_aware(b.created_at) >= anchor
                        for b in rows.revocations[pair])
        require(delta > 0 and delta == unrelated, "原件授权代次已改变")

    previous_end = None
    previous_time = None
    for offset, rev in enumerate(sorted(n for n in history if n >= first)):
        b = history[rev]
        require(rev == first + offset and b.product_id == pid and b.context_key == original.context_key
                and (b.source_id, b.version_no) == pair and b.decision in ("grant", "restrict"),
                "原件许可已撤销或授权历史不连续")
        created = official._ensure_aware(b.created_at)
        start = official._ensure_aware(b.valid_from)
        end = official._ensure_aware(b.valid_until)
        at = created if offset else anchor
        if offset:
            require(created >= max(anchor, previous_time) and (previous_end is None or created <= previous_end),
                    "原件许可曾中断")
        require(created <= at <= now and (start is None or start <= at) and (end is None or at < end),
                "原件许可没有连续生效")
        # 时段按实际交替时刻核对。历史行仅复用 L07 的非时间规则，不能将
        # 已连续续期的旧行拿到今天按旧到期日判断。绝不修改 ORM 行。
        for attr in ("rights", "allowed_channels", "allowed_locales", "purpose_tags"):
            values = getattr(b, attr)
            require(isinstance(values, list) and all(isinstance(v, str) for v in values),
                    "原件许可范围格式无效")
        projected = SimpleNamespace(**{name: getattr(b, name) for name in (
            "product_id", "context_key", "decision", "redaction_state", "allowed_channels",
            "allowed_locales", "allowed_run_id", "permitted_ranges", "rights", "purpose_tags",
        )}, valid_from=None, valid_until=None)
        check_rights(projected, sv, pid=pid, channel=channel, category=category,
                     display=display, internal=derived,
                     allow_manual_fallback=(allow_manual_fallback and not derived), lang=lang)
        if derived:
            require(not b.ai_allowed and b.allowed_channels == [channel] and b.allowed_locales == [lang]
                    and b.purpose_tags == [TAG[category]]
                    and set(b.rights) == (DISPLAY if display else {"internal_read"}),
                    "产品派生许可超出原用途")
        previous_time, previous_end = created, end
    require(previous_end is None or now < previous_end, "原件许可已过期")
    return original


def _bindings(rows, pid, root, meta, channel, now, lang="zh"):
    target = meta["target"]
    category = target["category"]
    expected = [(None, target["binding_id"])]
    for slot, bid in (("photo", target.get("photo_id")), ("device", meta.get("device")),
                      ("wrong", target.get("wrong_id"))):
        if bid:
            expected.append((object_id(pid, slot, root.item_id), bid))
    links = meta["links"]
    require(category in TAG and len(links) == len(expected), "原件用途或绑定数量不符")
    device_media_id = object_id(pid, "device", root.item_id) if meta.get("device") else None
    result = {}
    for (media_id, bid), link in zip(expected, links):
        parent, child = link["parent"], link["child"]
        display = media_id is not None
        is_device = media_id is not None and media_id == device_media_id
        require(link["display"] is display and bid == parent["binding_id"]
                and _pin(parent) == _pin(child) and parent["digest"] == child["digest"]
                and parent["epoch"] == child["epoch"], "原件和产品许可不同源")
        args = dict(channel=channel, category=category, display=display,
                    anchor=official._ensure_aware(root.created_at), now=now, lang=lang)
        direct = parent == child
        _history(rows, parent, pid=pid if direct else None, derived=False, allow_manual_fallback=is_device, **args)
        if not direct:
            b = _history(rows, child, pid=pid, derived=True, allow_manual_fallback=False, **args)
            require(b.context_key == f"{PREFIX}{bid}:{parent['grant_rev']}"
                    and b.request_key == PREFIX + studio._digest([pid, parent, TAG[category], channel, display]),
                    "原始许可和产品许可不匹配")
        result[media_id] = child
    return result


def _approval(rows, m, ir, kind, pin, frozen_at):
    """逐项重算 L07 登记时的 T14 依据摘要，不允许用别的组、职责或修订补位。"""
    key = (ir.item_id, ir.rev)
    media = kind == "media"
    grant = (pin["binding_id"], pin["grant_rev"])
    require((ir.origin_binding_id, ir.origin_grant_rev) == grant
            and (ir.copy_binding_id, ir.copy_grant_rev) == (grant if media else (None, None)),
            "原件或展示副本绑定不符")
    # T16 固定采用时的精确许可，后续续期仍须连续有效。
    require(isinstance(m.binding_refs, list) and len(m.binding_refs) == 1, "冻结许可缺失或重复")
    br = m.binding_refs[0]
    require(br["binding_id"] == grant[0] and type(br["grant_rev"]) is int and br["grant_rev"] == grant[1]
            and official._ensure_aware(rows.grants[grant[0]][br["grant_rev"]].created_at) <= frozen_at,
            "冻结许可与采用的原件不符")

    duties = studio.DEFAULT_REQUIRED_DUTIES[kind]
    decisions = rows.decisions[key]
    # 向导只允许一轮原始决定。普通接口仅可撤回、冲突、拒绝。
    # 因此只要原修订另有决定，即使其后再批准，也不能自动恢复本组。
    require(isinstance(m.decision_ids, list) and len(m.decision_ids) == len(duties)
            and set(m.decision_ids) == set(decisions) and len(decisions) == len(duties)
            and {d.duty for d in decisions.values()} == set(duties), "原始核准职责缺失或已变更")
    signatures = set()
    for d in decisions.values():
        require(d.action == "approve" and d.round_no == 1 and not d.supersedes_id and not d.carried_from_id
                and d.field_code == "ROOT" and d.member_key == "root" and d.business_person.strip()
                and d.recorded_by and d.group_id and official._ensure_aware(d.created_at) <= frozen_at,
                "非当前修订的原始人工核准")
        require(isinstance(d.evidence_set, list) and d.evidence_set
                and len(d.evidence_set) == len(set(d.evidence_set)), "原始核准缺少有效证据")
        evidence = [rows.evidence[key][eid] for eid in d.evidence_set]
        for e in evidence:
            require((e.binding_id, e.grant_rev) == grant and e.field_code == "ROOT"
                    and e.member_key == "root" and e.stance == "support"
                    and e.locator and studio._validate_locator(e.locator) == e.locator,
                    "核准依据的授权、位置或对象不符")
        expected = studio._compute_basis_key(
            item_id=ir.item_id, rev=ir.rev, field_code="ROOT", member_key="root",
            payload=ir.payload, field_state=ir.field_state, refs_summary=rows.refs[key], evidence_rows=evidence)
        require(d.basis_key == expected, "原始核准依据已变更")
        signatures.add((d.group_id, d.recorded_by, d.business_person, d.authority_ref, d.request_digest))
    require(len(signatures) == 1, "核准记录不属于同一次确认")
    original = next(iter(decisions.values()))
    require(all(d.evidence_set == original.evidence_set for d in decisions.values()), "职责引用的依据不一致")
    return signatures.pop(), [rows.evidence[key][eid] for eid in original.evidence_set]


def _check_group(rows, pm, snap, audience, root_id, group, now):
    parsed_aud = official.parse_audience_key(audience)
    channel, lang = parsed_aud["channel"], parsed_aud["lang"]
    require(channel in official.VALID_CHANNELS and lang in ("zh", "en") and audience == scope(channel, lang), "向导不支持该发布范围")
    by_id = {m.item_id: ir for m, ir in group}
    root = by_id[root_id]
    meta = root.field_state["gi1"]
    target = meta["target"]
    require(len(by_id) == len(group) and root.payload["audience_key"] == audience
            and target["key"] == root_id and root.payload["category"] == target["category"],
            "目标或冻结范围不符")
    pins = _bindings(rows, pm.id, root, meta, channel, now, lang=lang)
    require(all(iid in by_id for iid in pins if iid is not None), "缺少已核准的展示图")
    signatures, duties, replies = set(), set(), []
    docs = set()
    frozen_at = official._ensure_aware(snap.created_at)
    for m, ir in group:
        info = ir.field_state["gi1"]
        item = rows.items[m.item_id]
        is_root = m.item_id == root_id
        kind = item.item_kind
        if is_root:
            require(kind == ("manual" if target["category"] == "manual" else "task"), "目标类型不符")
        else:
            require(item.owner_item_id == root_id and kind in {"step", "service", "media", "safety", "presentation"},
                    "向导成员不属于本目标")
        require(info["schema"] == 1 and info["scope"] == audience and info["root"] == root_id
                and info["request"] == meta["request"] and ir.change_id == root.change_id
                and ir.source_locale == lang and ir.payload["guide_kind"] == ("root" if is_root else kind)
                and (kind == "media") == (m.item_id in pins), "向导成员的冻结范围或修订不符")
        signature, evidence = _approval(rows, m, ir, kind, pins.get(m.item_id, pins[None]), frozen_at)
        signatures.add(signature)
        duties.update(studio.DEFAULT_REQUIRED_DUTIES[kind])
        if kind == "media":
            require(len(evidence) == 1 and evidence[0].source_role == "physical_photo"
                    and evidence[0].locator["type"] == "image", "图片缺少实物依据")
        else:
            text = [e for e in evidence if e.source_role == "manufacturer_doc"]
            require(len(text) == 1 and text[0].excerpt and text[0].locator["type"] in {"pdf", "text"},
                    "缺少厂家原件依据")
            if meta.get("context") is not None:
                require(text[0].scope_note == context_note(meta["context"]), "型号或标题的依据已变化")
            docs.add((text[0].excerpt, studio._canonical_json(text[0].locator)))
            for e in evidence:
                if e is not text[0]:
                    require(is_root and e.source_role == "manufacturer_reply", "核准混入无关证据")
                    replies.append(e)

    require(len(signatures) == len(docs) == 1, "整项的核准或原文不一致")
    _, actor, person, authority, _ = signatures.pop()
    require(authority and authority.startswith(PREFIX), "缺少向导核准来源")
    digest, sep, reference = authority[len(PREFIX):].partition(":")
    require(sep and re.fullmatch(r"[0-9a-f]{64}", digest), "核准回执格式无效")
    if reference == "self:" + actor:
        require(not replies, "本人核准不能冒用厂家确认函")
        return
    # 代登记只允许同一原件上覆盖本型号、目标、行号及全部实际职责的一份确认函。
    matches = [r for r in meta["receipts"] if f"{r['binding_id']}:{r['line']}" == reference]
    require(len(matches) == len(replies) == 1 and matches[0]["text"] == replies[0].excerpt
            and matches[0]["binding_id"] == target["binding_id"], "确认函不属于当前依据")
    certified = confirmations({"lines": matches}, pm.code, target, sorted(duties))
    require(certified == matches and re.split(r"[|\t]", matches[0]["text"])[3].strip() == person,
            "确认函的职责、型号或答复人不符")


async def invalid_guide_members(
    db: AsyncSession, *, merchant, pm, snap, members: list[ReleaseMember],
    rev_rows: dict[tuple[str, int], ItemRevision], lock=False,
) -> dict[tuple[str, str], str]:
    """按 (适用范围, 根或孤立成员) 返回失效原因。非向导成员交给原官方校验。"""
    bad, groups = {}, defaultdict(list)
    pairs, bids, ids = set(), set(), set()
    for m in members:
        ir = rev_rows.get((m.item_id, m.rev))
        key = (m.audience_key, m.item_id)
        if ir is None:
            if m.item_id.startswith("gi_"):
                bad[key] = "缺少向导成员的冻结修订"
            continue
        state = ir.field_state if isinstance(ir.field_state, dict) else {}
        if "gi1" not in state and not (isinstance(ir.payload, dict) and "guide_kind" in ir.payload):
            continue
        try:
            meta = state["gi1"]
            require(pm.merchant_id == snap.merchant_id == m.merchant_id == ir.merchant_id == merchant.id
                    and snap.product_id == m.product_id == ir.product_id == pm.id
                    and m.snapshot_id == snap.snapshot_id and (ir.item_id, ir.rev) == (m.item_id, m.rev),
                    "向导成员不属于当前快照")
            root = meta["root"]
            require(isinstance(root, str) and root, "缺少向导根对象")
            key = (m.audience_key, root)
            groups[key].append((m, ir))
            ids.add(m.item_id)
            if m.item_id == root:
                for link in meta["links"]:
                    for ref in (link["parent"], link["child"]):
                        pairs.add(_pin(ref))
                        bids.add(ref["binding_id"])
        except (KeyError, TypeError, ValueError, HTTPException):
            bad[key] = "向导成员或原件指针不完整"
    if not groups:
        return bad

    rows = await _load(db, merchant.id, pm.id, sorted(ids), pairs, bids, lock)
    now = official._now()
    for key, group in groups.items():
        # 父标识取自私有修订。错挂的子件不能拖累被冒用的另一个合法根。
        owned = []
        for m, ir in group:
            item = rows.items.get(m.item_id)
            if m.item_id != key[1] and (not item or item.owner_item_id != key[1]):
                bad[m.audience_key, m.item_id] = "向导成员归属与冻结根不符"
            else:
                owned.append((m, ir))
        group = owned
        if not group:
            continue
        if key not in bad:
            try:
                _check_group(rows, pm, snap, key[0], key[1], group, now)
            except HTTPException as exc:
                bad[key] = str(exc.detail)
            except (KeyError, TypeError, ValueError, IndexError, AttributeError):
                bad[key] = "缺少可核实的原始授权、证据或决定"
        if key in bad and all(m.item_id != key[1] for m, _ in group):
            # 孤立子件不能用伪造的根标识影响另一个有效目标。
            reason = bad.pop(key)
            for m, _ in group:
                bad[m.audience_key, m.item_id] = reason
    return bad
