"""平台按厂家的正式发布事件巡检。只登记样贴异常和复核，不创建厂家实扫或核准记录。"""
from datetime import timezone
import hashlib
import json
from typing import Literal
from uuid import uuid4

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select

from app.models.db_models import ProductEntry, ProductModel, Publication, ReleaseCheck
from app.services import release_svc, sample_scan
from app.services.official_state_svc import resolve_official_product_state

LABELS = {
    "unavailable": "入口不可验样", "missing": "待厂家验样", "waiting": "等待实扫",
    "fail": "样贴不符", "pass": "厂家已登记通过", "flagged": "待商家重验",
    "ready": "等平台复核", "closed": "本次样贴已复核",
}
ORDER = ("unavailable", "flagged", "fail", "ready", "waiting", "missing", "pass", "closed")


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    request_key: str = Field(min_length=12, max_length=96, pattern=r"^[a-zA-Z0-9_-]+$")
    publication_id: str = Field(min_length=1, max_length=64)
    entry_code: str = Field(min_length=1, max_length=96)
    batch_code: str = Field(min_length=1, max_length=64)
    head: str = Field(max_length=64)
    action: Literal["flag", "close"]
    reason: Literal["entry", "layout", "version", "verified"]


def _item(history, available=True):
    item = sample_scan.status(history)
    state = item["review"] or item["status"]
    if state == "expired":
        state = "missing"
    if not available:
        state = "unavailable"
    return {
        "status": state, "label": LABELS[state],
        "checked_at": history[0].checked_at.replace(tzinfo=timezone.utc).isoformat() if history else None,
        "head": history[0].check_id if history else "",
        "design": item["case"].removeprefix("sticker:")[:10],
        "size": item["size"], "lang": item["lang"], "reason": item["reason"],
        "scan": item["status"], "available": available,
    }


async def _current(db, product_id):
    model = await db.get(ProductModel, product_id, populate_existing=True)
    if model is None:
        raise HTTPException(404, "机型不存在")
    pub = await db.scalar(select(Publication).where(
        Publication.merchant_id == model.merchant_id, Publication.product_id == model.id,
        Publication.event_id == model.state_event_id, Publication.action == "publish",
    )) if model.state_event_id else None
    batches = list(dict.fromkeys(
        row["batch_code"] for row in (model.config_json or {}).get("batches", [])
        if isinstance(row, dict) and isinstance(row.get("batch_code"), str) and row["batch_code"]
    ))
    return model, pub, batches


async def inspection(db, product_id: str) -> dict:
    model, pub, batches = await _current(db, product_id)
    entries = (await db.scalars(select(ProductEntry).where(
        ProductEntry.merchant_id == model.merchant_id, ProductEntry.product_id == model.id,
    ).order_by(ProductEntry.token_key))).all()
    checks = await sample_scan.history_by_scope(db, model, pub) if pub else {}
    rows = []
    for entry in entries:
        active = bool(pub and entry.status == "active")
        channel = entry.channel_limit
        if active:
            try:
                # 只取读取结果，不向运营投影指南、原件、草稿或工单正文。
                info = await release_svc.read_public_published_bundle(db, token_or_id=model.id, entry_code=entry.token_key)
                active = info["event_id"] == pub.event_id and info["product_id"] == model.id
                channel = info["locked_channel"] if active else None
            except HTTPException:
                active = False
                channel = None
        for batch in batches or [""]:
            history = checks.get((entry.token_key, batch), [])
            row = _item(history, active and bool(batch))
            rows.append({**row, "entry_code": entry.token_key, "batch_code": batch, "channel": channel,
                         "entry_status": entry.status, "public": active})
    rows.sort(key=lambda row: ORDER.index(row["status"]))
    return {"product_id": product_id, "code": model.code, "publication_id": pub.event_id if pub else None,
            "release_no": pub.release_no if pub else None, "rows": rows}


async def summary(db, product_id: str) -> dict:
    inspection_data = await inspection(db, product_id)
    rows = inspection_data["rows"]
    active = [row for row in rows if row["entry_status"] == "active"]
    row = active[0] if active else _item([], False)
    return {**{key: row[key] for key in ("status", "label", "checked_at")},
            "publication_id": inspection_data.get("publication_id"),
            "channels": {r["entry_code"]: r["channel"] for r in rows}}


async def decide(db, product_id: str, payload: dict, actor: str) -> dict:
    try:
        req = Decision.model_validate(payload)
    except ValidationError:
        raise HTTPException(422, "请核对入口、版本、批次、退回原因和请求标识") from None
    if not actor or (req.action == "close") != (req.reason == "verified"):
        raise HTTPException(422, "复核动作或原因不符")
    await sample_scan.lock_product(db, product_id)
    model, pub, batches = await _current(db, product_id)
    if not pub or pub.event_id != req.publication_id or req.batch_code not in batches:
        raise HTTPException(409, "本版已停用或批次已变，请刷新巡检")
    state = await resolve_official_product_state(db, model_id_or_code=product_id, entry_code=req.entry_code)
    if (state.status != "v1_published" or not state.entry or state.entry.status != "active"
            or state.entry.token_key != req.entry_code or state.entry.merchant_id != model.merchant_id
            or state.model.id != product_id or state.publication.event_id != pub.event_id):
        raise HTTPException(409, "入口归属或状态已变化，请重新核对")
    history = await sample_scan.records(db, state, req.batch_code)
    current = _item(history)
    try:
        await release_svc.read_public_published_bundle(
            db, token_or_id=product_id, entry_code=req.entry_code, requested_lang=current["lang"])
    except HTTPException:
        raise HTTPException(409, "当前正式入口已受限，无法登记样贴复核") from None
    digest = hashlib.sha256(json.dumps([actor, req.model_dump()], sort_keys=True).encode()).hexdigest()
    request_key = "inspection:" + req.request_key
    previous = await db.scalar(select(ReleaseCheck).filter_by(
        merchant_id=model.merchant_id, product_id=product_id, snapshot_id=pub.snapshot_id,
        request_key=request_key,
    ))
    if previous:
        if previous.executor_kind != sample_scan.INSPECTION or previous.request_digest != digest:
            raise HTTPException(409, "该请求标识已用于另一项操作")
        return {"check_id": previous.check_id, "idempotent_replay": True}
    if current["head"] != req.head:
        raise HTTPException(409, "样贴登记已有新变化，请刷新核对")
    close = req.action == "close"
    if close and current["status"] != "ready":
        raise HTTPException(409, "需商家在退回后重新验样并登记通过")
    if not close and current["status"] == "flagged":
        raise HTTPException(409, "已退回商家，等待新的验样记录")
    check_id = "insp_" + uuid4().hex
    db.add(ReleaseCheck(
        check_id=check_id, merchant_id=model.merchant_id, product_id=model.id,
        snapshot_id=pub.snapshot_id, manifest_digest=state.snapshot.manifest_digest,
        audience_key="*", case_key=history[0].case_key if history else "sticker:pending",
        executor_kind=sample_scan.INSPECTION, actor_id=hashlib.sha256(actor.encode()).hexdigest(),
        result="pass" if close else "blocked", reused_check_id=req.head or None,
        observed={"basis": "entry_scan_v2", "publication_id": pub.event_id, "entry_code": req.entry_code,
                  "batch_code": req.batch_code, "reason": req.reason},
        request_key=request_key, request_digest=digest,
    ))
    await db.flush()
    return {"check_id": check_id, "idempotent_replay": False}
