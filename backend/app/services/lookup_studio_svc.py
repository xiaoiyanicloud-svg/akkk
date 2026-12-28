"""以原件行维护可查询的适配事实和独立的服务结论，复用 T10–T14 原子写入。"""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import (
    EvidenceLink, ItemRevision, Merchant, MerchantUser, ProductModel, ProfileItem, RevisionRef,
)
from app.services import knowledge_studio_svc as studio, official_state_svc as official, source_inbox_svc as inbox
from app.services.lookup_release_svc import active_lookup

_DUTIES = {"tech": ("技术", "确认适配"), "after_sales": ("售后", "专业人员更换")}


def _line(line: str) -> list[str]:
    return [x.strip() for x in re.split(r"[|\t]", line)]


def _safe_values(variant: str, marking: str) -> bool:
    # 只收实物短标记。答复正文、网址、联系方式和营销承诺均不能变成对客标记。
    return bool(
        variant.lower() not in {"unknown", "default"}
        and re.fullmatch(r"[A-Za-z0-9一-鿿 _（）()\-]{1,32}", variant)
        and re.fullmatch(r"[A-Za-z0-9一-鿿][A-Za-z0-9一-鿿 _（）()+/\-]{0,63}", marking)
        and not re.search(r"免费|加微|微信|电话|联系|包邮|扫码|拆机|上门|https?|www|\d{8,}", variant + marking, re.I)
    )


async def _sources(db, pm, channel, *, needed: set[str] | None = None):
    """只下发本机型仍有权核对的结构化行。保留真实文件行号，不回传全文。"""
    sources = {}
    now = datetime.now(timezone.utc)
    versions = await inbox.list_merchant_sources(db, merchant_id=pm.merchant_id, product_id=pm.id)
    for sv in versions:
        image = sv["mime"].startswith("image/")
        if sv["ingest_state"] != "ready" or (not image and sv["mime"] != "text/plain"):
            continue
        lines = None
        for binding in sv["bindings"]:
            bid = binding["binding_id"]
            if needed is not None and bid not in needed:
                continue
            if (binding["product_id"] != pm.id or binding["decision"] == "revoke"
                    or "internal_read" not in binding["rights"] or binding["redaction_state"] == "pending"
                    or (binding["allowed_channels"] and channel not in binding["allowed_channels"])
                    or (binding["allowed_locales"] and "zh" not in binding["allowed_locales"])):
                continue
            start, end = (inbox._parse_optional_iso(binding[k]) for k in ("valid_from", "valid_until"))
            if (start and now < start) or (end and now >= end):
                continue
            if lines is None:
                lines = {}
                if not image or needed is not None:
                    try:
                        _, raw = await inbox.read_private_source_bytes(
                            db, merchant_id=pm.merchant_id, source_version_id=sv["source_version_id"]
                        )
                    except HTTPException as exc:
                        if exc.status_code == 409 and needed is None:
                            # 损坏文件已隔离，仍可查看其余机型资料。
                            continue
                        raise
                    if not image:
                        for number, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
                            cells = _line(line)
                            if (len(cells) not in (3, 6) or cells[0] != pm.code
                                    or not _safe_values(cells[1], cells[2]) or len(line) > 500):
                                continue
                            lines[number] = line
            if lines or image:
                sources[bid] = {
                    "binding_id": bid, "grant_rev": binding["grant_rev"],
                    "name": sv["original_name"], "source_version_id": sv["source_version_id"],
                    "kind": "image" if image else "text", "lines": lines,
                    "display_allowed": image and {"display_copy", "public_display"} <= set(binding["rights"]),
                }
    return sources


async def _projections(db, pm):
    """按精确引用重建当前稿和历史快照中的答案，避免用最新子项替换线上版本。"""
    def owned(cls):
        return select(cls).where(cls.merchant_id == pm.merchant_id, cls.product_id == pm.id)

    items = {i.item_id: i for i in (await db.scalars(owned(ProfileItem))).all()}
    revs = {(r.item_id, r.rev): r for r in (await db.scalars(owned(ItemRevision))).all()
            if r.payload.get("lookup_kind") == "filter"}
    edges, evidence = defaultdict(dict), defaultdict(dict)
    if not revs:
        return {}, {}
    for ref in (await db.scalars(owned(RevisionRef))).all():
        edges[ref.from_id, ref.from_rev][ref.slot] = (ref.target_id, ref.target_rev)
    for ev in (await db.scalars(owned(EvidenceLink))).all():
        evidence[ev.item_id, ev.rev][ev.source_role] = ev

    def receipt(key):
        ev = evidence[key].get("manufacturer_reply")
        return ({"binding_id": ev.binding_id, "line": int(ev.locator["paragraph"]),
                 "person": ev.originator, "text": ev.excerpt} if ev else None)

    rows, heads = {}, {}
    for key, root in revs.items():
        item = items[root.item_id]
        if item.item_kind != "presentation":
            continue
        refs = edges[key]
        fit, panel = refs.get("fit"), refs.get("panel")
        if fit not in revs or panel not in revs:
            continue
        table = evidence[fit].get("manufacturer_doc")
        if not table:
            continue
        parked = root.field_state.get("deferred_service")
        rows[key] = {
            "item_id": root.item_id, "rev": root.rev, "variant": root.payload["variant"],
            "audience_key": root.payload["audience_key"], "marking": revs[fit].payload["marking"],
            "table_id": table.binding_id, "line": int(table.locator["paragraph"]),
            "photo_id": revs[panel].copy_binding_id,
            "device_id": revs[refs["device"]].copy_binding_id if "device" in refs else None,
            "tech": receipt(fit), "service": receipt(refs.get("service")),
            "deferred_service": receipt((parked["item_id"], parked["rev"])) if parked else None,
            "deferred_target": parked,
            "targets": {slot: {"item_id": target, "rev": rev} for slot, (target, rev) in refs.items()},
        }
        if item.head_rev == root.rev and not item.archived_at:
            heads[root.item_id] = rows[key]
    return rows, heads


async def read_studio(db: AsyncSession, merchant: Merchant, product_id: str):
    pm = await studio._require_owned_product(db, merchant.id, product_id)
    channel = official._default_channel_for_model(pm, merchant)
    sources = await _sources(db, pm, channel)
    rows, heads = await _projections(db, pm)
    online = []
    if pm.state_event_id:
        state = await official.resolve_official_product_state(db, model_id_or_code=pm.id)
        if state.snapshot and state.status == "v1_published" and state.model.id == pm.id:
            validity = await official.evaluate_snapshot_live_validity(
                db, merchant=merchant, pm=pm, snap=state.snapshot, target_channel=channel, target_lang="zh"
            )
            for audience, sl in state.snapshot.public_bundle.items():
                scope = validity.for_audience(audience)
                if not sl.get("lookup") or not active_lookup(sl["lookup"], scope):
                    continue
                for iid, item in sl.get("items", {}).items():
                    row = rows.get((iid, item.get("rev")))
                    if row and not scope.whole_product_blocked and iid in scope.valid_item_ids:
                        online.append({**row, "deferred_service": None, "deferred_target": None})
    return {"drafts": list(heads.values()), "online": online, "channel": channel,
            "sources": list(sources.values()), "state_event_id": pm.state_event_id}


def _evidence(src, number, *, person=None):
    return {
        "source_role": "manufacturer_reply" if person else "manufacturer_doc",
        "binding_id": src["binding_id"], "grant_rev": src["grant_rev"],
        "locator": {"type": "text", "paragraph": str(number)}, "excerpt": src["lines"][number],
        "originator": person or "厂家适配表",
    }


def _row_source(sources, bid, number):
    src = sources.get(bid)
    if not src or number not in src["lines"]:
        raise HTTPException(422, "该原件行不存在、与本机型不符或读取权限已失效")
    return src, _line(src["lines"][number])


async def _replay(db, pm, req, item_id):
    """同键重试取当次不可变回执，不能返回当前工作头冒充原修订。"""
    digest = studio._digest({"item": item_id, **req})
    first = await db.scalar(select(ItemRevision).where(
        ItemRevision.merchant_id == pm.merchant_id, ItemRevision.product_id == pm.id,
        ItemRevision.request_key == req["request_key"],
    ))
    if not first:
        return digest, None
    rows = await db.scalars(select(ItemRevision).where(
        ItemRevision.merchant_id == pm.merchant_id, ItemRevision.product_id == pm.id,
        ItemRevision.change_id == first.change_id,
    ))
    for rev in rows:
        if rev.field_state.get("lookup_request") == digest:
            return digest, (rev.item_id, rev.rev)
    raise HTTPException(409, "请求键已用于另一项修改，请刷新核对")


async def edit_row(db: AsyncSession, user: MerchantUser, merchant: Merchant, product_id: str,
                   req: dict, *, item_id: str | None = None):
    pm = await studio._require_owned_product(db, merchant.id, product_id)
    digest, replay_key = await _replay(db, pm, req, item_id)
    history, heads = await _projections(db, pm)
    if replay_key:
        if replay_key not in history:
            raise HTTPException(409, "原回执不完整，请重新核对")
        return history[replay_key]
    channel = official._default_channel_for_model(pm, merchant)
    review = item_id is not None
    choosing_scope = "include_service" in req
    if review:
        old = heads.get(item_id)
        if not old:
            raise HTTPException(404, "没有找到本机型的适配记录")
    else:
        old = next((r for r in heads.values() if r["variant"] == req["variant"]), None)
    if (old["rev"] if old else 0) != req["expected_rev"]:
        raise HTTPException(409, "这款面板的工作稿已经变化，请对照最新内容再保存")
    row = old if review else req
    variant = row["variant"]
    root_id = old["item_id"] if old else f"itm_{uuid4().hex[:16]}"
    audience = f"{channel}|zh|{variant}|default|default"
    if review and old["audience_key"] != audience:
        raise HTTPException(409, "渠道发生变化，请重新核表")
    sources = await _sources(db, pm, channel, needed={
        row["table_id"], row["photo_id"], req.get("binding_id"), row.get("device_id"),
    })
    table, cells = _row_source(sources, row["table_id"], row["line"])
    if len(cells) != 3 or cells[:2] != [pm.code, variant]:
        raise HTTPException(422, "所选行与当前面板不符，不能采用")
    marking = cells[2]
    photo = sources.get(row["photo_id"])
    if not photo or not photo["display_allowed"]:
        raise HTTPException(422, "请选择本机型已授权生成副本和对客展示的面板实拍图")
    device = sources.get(row.get("device_id"))
    if row.get("device_id") and (not device or not device["display_allowed"]):
        raise HTTPException(422, "整机图缺少对客展示许可，请回资料与核准页核对")
    if not review and old and all(old[k] == req[k] for k in ("table_id", "line", "photo_id", "device_id")):
        raise HTTPException(422, "当前资料与私稿一致，无需重新登记")
    targets = dict(old["targets"]) if old else {}
    operations, decisions = [], []
    duty = req.get("duty")
    withdrawing = req.get("action") == "withdraw"
    slot = "fit" if duty == "tech" else "service"
    person = None
    parked = None
    if choosing_scope:
        if not old["tech"] or not (old["service"] or old["deferred_service"]):
            raise HTTPException(422, "适配与售后须各自完成登记后才能切换发布范围")
        if bool(old["service"]) == req["include_service"]:
            raise HTTPException(422, "本次发布范围未发生变化")
        if req["include_service"]:
            targets["service"] = old["deferred_target"]
        else:
            # 未选的售后仅保留在私稿元数据。冻结只追踪显式引用。
            parked = targets.pop("service")
    elif review:
        if not req["confirmed_display"] or (
                duty == "after_sales" and not withdrawing and not req["confirmed_summary"]):
            raise HTTPException(422, "请先核对原文、范围、面板图和允许用于交接的字段")
        reply, fields = _row_source(sources, req["binding_id"], req["line"])
        label, conclusion = _DUTIES[duty]
        if (len(fields) != 6 or fields[:4] != [*cells, label] or not 1 <= len(fields[4]) <= 128
                or fields[5] != conclusion):
            raise HTTPException(422, "回执的机型、面板、完整标记、职责或结论不符")
        person = fields[4]
        if duty == "after_sales" and not old["tech"]:
            raise HTTPException(422, "请先登记技术适配，再核实售后方式")
        previous = old["tech"] if duty == "tech" else old["service"] or old["deferred_service"]
        if withdrawing:
            if not previous or previous["binding_id"] != req["binding_id"] or previous["line"] != req["line"]:
                raise HTTPException(409, "只能撤回当前修订所登记的答复")
            if duty == "tech" and (old["service"] or old["deferred_service"]):
                raise HTTPException(409, "请先撤回依赖本适配的售后答复")
            if duty == "after_sales" and old["deferred_target"]:
                targets["service"] = old["deferred_target"]
            decisions.append({**targets[slot], "action": "withdraw", "duty": duty,
                              "business_person": person, "reason": "负责人撤回本次登记"})
        elif previous:
            raise HTTPException(409, "已登记该职责，请核对现有答复")

    def put(kind, name, payload, **extras):
        prev = targets.get(name, {})
        iid = prev.get("item_id") or f"itm_{uuid4().hex[:16]}"
        rev = prev.get("rev", 0)
        operations.append({"item_id": iid, "item_kind": kind, "expected_rev": rev,
                           "payload": {"lookup_kind": "filter", "variant": variant, **payload}, **extras})
        targets[name] = {"item_id": iid, "rev": rev + 1}

    if not review or duty == "tech":
        evidence = [_evidence(table, row["line"])]
        if review and not withdrawing:
            evidence.append(_evidence(reply, req["line"], person=person))
        put("feature", "fit", {"marking": marking}, evidence=evidence)
        targets.pop("service", None)
    if not review:
        for name, image in (("panel", photo), ("device", device)):
            if not image:
                targets.pop(name, None)
                continue
            put("media", name, {"media_type": "image", "title": variant if name == "panel" else "整机图"},
                copy_binding_id=image["binding_id"], copy_grant_rev=image["grant_rev"],
                evidence=[{"binding_id": image["binding_id"], "grant_rev": image["grant_rev"],
                           "source_role": "physical_photo", "locator": {"type": "image", "x": 0, "y": 0, "w": 1, "h": 1}}])
    elif duty == "after_sales":
        if withdrawing:
            targets.pop("service")
        else:
            put("service", "service", {"professional": True, "summary_fields": ["model", "panel", "observation"]},
                evidence=[_evidence(reply, req["line"], person=person)])

    operations.append({
        "item_id": root_id, "item_kind": "presentation", "expected_rev": req["expected_rev"],
        "stable_key": f"filter:{variant}",
        "payload": {"lookup_kind": "filter", "variant": variant, "title": "查滤芯型号", "audience_key": audience},
        "refs": [{"slot": s, "target_id": t["item_id"], "target_rev": t["rev"], "role": "dependency"}
                 for s, t in targets.items()],
        "field_state": {"lookup_request": digest, **({"deferred_service": parked} if parked else {})},
    })
    common = dict(product_id=pm.id, merchant_id=merchant.id, actor_id=user.id, lookup_authorized=True)
    change = await studio.apply_product_changes(
        db, **common, request_key=req["request_key"], operations=operations,
    )
    if review:
        if not withdrawing and not choosing_scope:
            decisions.append({**targets[slot], "duty": duty, "business_person": person, "action": "approve",
                              "authority_ref": f"{req['binding_id']}:{req['line']}"})
            if duty == "tech":
                for name in ("panel", "device"):
                    if name in targets:
                        decisions.append({**targets[name], "duty": "ops", "business_person": user.username,
                                          "action": "approve", "reason": "已核对实拍与展示许可"})
        if not withdrawing or duty == "after_sales":
            decisions.append({"item_id": root_id, "rev": req["expected_rev"] + 1, "duty": "ops",
                              "business_person": user.username, "action": "approve", "reason": "已核对对客入口与范围"})
        evidence = (await db.scalars(select(EvidenceLink).where(
            EvidenceLink.merchant_id == merchant.id, EvidenceLink.product_id == pm.id,
            EvidenceLink.item_id.in_([d["item_id"] for d in decisions]),
        ))).all()
        for decision in decisions:
            decision["evidence_set"] = [e.evidence_id for e in evidence
                                        if e.item_id == decision["item_id"] and e.rev == decision["rev"]]
        await studio.record_review_decisions(db, **common, request_key=change["change_id"], decisions=decisions)

    updated, _ = await _projections(db, pm)
    response = updated[root_id, req["expected_rev"] + 1]
    await db.commit()
    return response

