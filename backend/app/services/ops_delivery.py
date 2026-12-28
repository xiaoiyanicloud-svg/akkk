"""交付队列只取状态与匿名编号。试点记录独立于业务统计和厂家签发。"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

from app.core.config import DATA_DIR, settings
from app.core.security import hash_password, verify_password
from app.models.db_models import (
    Merchant, MerchantUser, ProductModel, ProductEntry, SourceVersion, ProfileItem, ClaimTicket, Publication
)
from app.services.official_state_svc import resolve_official_product_state, evaluate_snapshot_live_validity

PRIVATE = DATA_DIR / "private-ops"
PURE = "AMAZON_PURE_SUPPORT"
DIRECT = "STANDARD_DIRECT"


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def save_once(path: Path, value: dict):
    """同卷发布完整记录。多个操作者竞争同一修订时只有一个能创建。"""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_name(secrets.token_hex(16) + ".tmp")
    try:
        with tmp.open("x", encoding="utf-8") as f:
            json.dump(value, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.link(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def audit(actor, action, target, key, result, reason="", previous=None):
    path = PRIVATE / settings.ops_environment / "audit" / (uuid.uuid4().hex + ".json")
    save_once(path, dict(at=now(), actor=actor, action=action, target=target,
                         request_key=key, result=result, reason=reason, previous=previous))


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    request_key: str = Field(pattern=r"^[A-Za-z0-9_-]{12,96}$")


class Opening(Contract):
    name: str = Field(min_length=2, max_length=100)
    reference: str = Field(pattern=r"^[A-Za-z0-9_-]{5,48}$")
    existing_id: str | None = Field(default=None, min_length=1, max_length=64)
    username: str = Field(pattern=r"^[A-Za-z0-9_.-]{4,48}$")
    password: str = Field(min_length=10, max_length=96)
    channel: Literal["STANDARD_DIRECT", "AMAZON_PURE_SUPPORT"]
    identity: StrictBool
    brand: StrictBool
    contact: StrictBool
    owner: StrictBool

    @model_validator(mode="after")
    def require_complete_verification(self):
        if not all((self.identity, self.brand, self.contact, self.owner)):
            raise ValueError("请先核实企业、品牌授权、联系人和负责人")
        if len(self.name.strip()) < 2 or len(self.password.strip()) < 10:
            raise ValueError("请填写完整的企业名称和初始密码")
        return self


def company_id(record):
    return record.existing_id or ("org_" + digest(record.reference.upper())[:32])


async def can_bind_first_owner(db, merchant):
    """仅允许无人、无业务历史的空企业或全新预留入口，存量交接需人工核验。"""
    mid = merchant.id
    for table in (MerchantUser, SourceVersion, ProfileItem, ClaimTicket, Publication):
        if await db.scalar(select(table.merchant_id).where(table.merchant_id == mid).limit(1)):
            return False
    for pm in await db.scalars(select(ProductModel).where(ProductModel.merchant_id == mid)):
        cfg = pm.config_json or {}
        if (pm.state_event_id or pm.draft_revision or pm.row_revision or cfg.get("content_confirmed_at")
                or cfg.get("batches") or cfg.get("spares") or cfg.get("service_commitments")):
            return False
        entries = (await db.scalars(select(ProductEntry).where(
            ProductEntry.product_id == pm.id, ProductEntry.merchant_id == mid))).all()
        expected = PURE if merchant.cross_border_mode else DIRECT
        if (not entries or cfg.get("channel_compliance_profile", expected) != expected
                or any(e.status != "reserved" or e.channel_limit not in (None, expected) for e in entries)):
            return False
    return True


async def provision(db, record: Opening, actor):
    name = record.name.strip()
    mid = company_id(record)
    # 主体核验号对应唯一首位负责人主键。新开和绑定预留企业走同一数据库唯一约束。
    uid = "owner_" + digest("first-owner", record.reference.upper())[:40]
    # 只记录核验号摘要和请求指纹，口令仅走账号密码哈希。
    def receipt(merchant, replayed):
        return dict(merchant_id=merchant.id, name=merchant.name,
                    channel=PURE if merchant.cross_border_mode else DIRECT,
                    receipt=uid[-12:], reference=record.reference.upper(), replayed=replayed)

    previous = await db.get(MerchantUser, uid)
    if previous:
        # 刷新后可能带新请求键重提。账号相同也不能为改名或改变渠道签出回执。
        current = await db.get(Merchant, mid) if previous.merchant_id == mid else None
        if (current and current.name == name and current.cross_border_mode == (record.channel == PURE)
                and previous.username == record.username.lower() and previous.role == "owner"
                and previous.is_active and verify_password(record.password, previous.password_hash)):
            return receipt(current, True)
        raise HTTPException(409, "开通请求已变化，请核对原回执")
    collision = await db.scalar(select(MerchantUser.id).where(
        func.lower(MerchantUser.username) == record.username.lower()).limit(1))
    if collision:
        raise HTTPException(409, "此账号不可用，请换一个。原有账号归属不会改变。")
    pure = record.channel == PURE
    if record.existing_id:
        changed = await db.execute(update(Merchant).where(Merchant.id == mid, Merchant.name == name,
            Merchant.cross_border_mode == pure).values(name=Merchant.name))
        if not changed.rowcount:
            raise HTTPException(409, "原企业或渠道已变化，请重新核对")
        merchant = await db.get(Merchant, mid)
        if not await can_bind_first_owner(db, merchant):
            raise HTTPException(409, "企业已有账号或业务资料，请另行核对交接授权")
    else:
        if await db.get(Merchant, mid):
            raise HTTPException(409, "该核验编号已使用，请查原开通回执")
        merchant = Merchant(id=mid, name=name, cross_border_mode=pure, unit_save_cost=0)
        db.add(merchant)
    if pure:
        merchant.deploy_config_json = {**(merchant.deploy_config_json or {}), "channel_ceiling": PURE}
    try:
        await db.flush()
        db.add(MerchantUser(id=uid, merchant_id=mid, username=record.username.lower(),
                            password_hash=hash_password(record.password), role="owner", is_active=True))
        await db.flush()
    except IntegrityError:
        raise HTTPException(409, "开通信息不可用，请刷新核对账号及核验编号") from None
    return receipt(merchant, False)


async def queue(db):
    from app.services.ops_inspection import summary
    owners = set((await db.scalars(select(MerchantUser.merchant_id).where(
        MerchantUser.is_active.is_(True), MerchantUser.role == "owner"))).all())
    openable = {}
    entries = {}
    for entry in await db.scalars(select(ProductEntry).order_by(ProductEntry.token_key)):
        entries.setdefault((entry.merchant_id, entry.product_id), []).append(entry)
    rows = []
    for m, pm in await db.execute(select(Merchant, ProductModel).outerjoin(
            ProductModel, ProductModel.merchant_id == Merchant.id)):
        owner = m.id in owners
        if not owner and m.id not in openable:
            openable[m.id] = await can_bind_first_owner(db, m)
        row = dict(merchant_id=m.id, merchant_name=m.name, owner=owner, product_id=None,
                   channel=PURE if m.cross_border_mode else DIRECT, code=None, event_id=None,
                   status="empty", entries=[], sample=None, checked_at=None, release_no=None,
                   can_open=openable.get(m.id, False))
        priority, reason, who = 4, "等待首份资料", "商家负责人"
        if pm:
            state = await resolve_official_product_state(db, model_id_or_code=pm.id)
            channels = entries.get((m.id, pm.id), [])
            row.update(product_id=pm.id, code=pm.code, event_id=pm.state_event_id,
                       status=state.status, entries=[dict(token=e.token_key, status=e.status,
                       channel=e.channel_limit) for e in channels])
            if state.status in {"v1_published", "legacy_published"}:
                priority, reason, who = 3, "历史版本 · 核对入口", "商家负责人"
                if state.status == "v1_published":
                    row["release_no"] = state.publication.release_no
                    sample = await summary(db, pm.id)
                    if sample["publication_id"] != row["event_id"]:
                        raise HTTPException(409, "核对期间版本已变化，请刷新交付队列")
                    for entry in row["entries"]:
                        entry["channel"] = sample["channels"].get(entry["token"])
                    row.update(sample=sample["status"], checked_at=sample["checked_at"])
                    priority, reason = 2, sample["label"]
                    if sample["status"] in {"flagged", "fail"}:
                        priority = 1
                    elif sample["status"] == "ready":
                        priority, who = 1, "平台复核"
                    elif sample["status"] in {"closed", "pass"}:
                        priority, reason, who = 5, "待复核试点", "平台复核"
                        latest = read_pilot(pm)
                        if latest["revision"]:
                            decision = latest["data"]["decision"]
                            label = {"observe": "维持单款观察", "entry": "调整入口", "guide": "修订指南",
                                     "support": "改进交接", "stop": "停止试点"}[decision]
                            prefix = "演练" if latest["data"]["source"] == "synthetic" else "复核"
                            priority, reason = 6, f"{prefix} · {label}"
                            who = "商家负责人" if decision in {"entry", "guide", "support"} else "平台运营"
                            row["pilot_at"] = latest["at"]
                    validity = await evaluate_snapshot_live_validity(
                        db, merchant=m, pm=pm, snap=state.snapshot, require_all_members_valid=False)
                    if validity.whole_product_blocked or validity.invalid_items:
                        priority, reason, who = 0, "授权或依赖需复核", "厂家核准人"
                if not any(e.status == "active" for e in channels):
                    priority, reason, who = 0, "没有有效入口", "商家负责人"
            elif state.status == "legacy_unpublished":
                priority, reason = 4, "待核对与签发"
            else:
                priority, reason, who = 0, "已暂停分发" if state.status == "v1_suspended" else "入口不可用", "商家负责人"
        if not owner:
            priority, reason, who = 0, "待核实首位负责人" if row["can_open"] else "需核实负责人交接", "平台运营"
        rows.append({**row, "priority": priority, "reason": reason, "next": who})
    return sorted(rows, key=lambda r: (r["priority"], r["merchant_name"], r["merchant_id"], r["code"] or ""))


class Pilot(Contract):
    event_id: str = Field(min_length=1, max_length=64)
    revision: int = Field(ge=0)
    topic: Literal["use", "fit", "care", "fault", "install", "manual"]
    source: Literal["synthetic", "observed"]
    evidence: str = Field(pattern=r"^[A-Za-z0-9_-]{4,48}$")
    opportunities: int = Field(ge=0, le=100000)
    found: int = Field(ge=0, le=100000)
    assisted: int = Field(ge=0, le=100000)
    repeated: int = Field(ge=0, le=100000)
    missed: int = Field(ge=0, le=100000)
    unknown: int = Field(ge=0, le=100000)
    baseline: float | None = Field(ge=0, le=10000, allow_inf_nan=False)
    current: float | None = Field(ge=0, le=10000, allow_inf_nan=False)
    maintenance: float | None = Field(ge=0, le=100000, allow_inf_nan=False)
    volume: int | None = Field(ge=0, le=100000)
    attempts: int | None = Field(default=None, ge=0, le=100000)
    independent: int | None = Field(default=None, ge=0, le=100000)
    abandoned: int | None = Field(default=None, ge=0, le=100000)
    mistakes: int | None = Field(default=None, ge=0, le=100000)
    unresolved: int | None = Field(default=None, ge=0, le=100000)
    need_handoff: int | None = Field(default=None, ge=0, le=100000)
    handed_over: int | None = Field(default=None, ge=0, le=100000)
    setup_minutes: float | None = Field(default=None, ge=0, le=100000, allow_inf_nan=False)
    comparable: StrictBool
    verified: StrictBool
    safe: StrictBool
    decision: Literal["observe", "entry", "guide", "support", "stop"]


def net_minutes(record):
    if (record.source == "observed" and record.comparable and record.safe and record.verified
            and record.assisted and not record.missed and record.volume and record.unresolved == 0
            and None not in (record.attempts, record.independent, record.abandoned, record.mistakes,
                             record.need_handoff, record.handed_over)
            and (record.attempts or record.need_handoff)
            and None not in (record.baseline, record.current, record.maintenance)):
        return round(record.volume * (record.baseline - record.current) - record.maintenance, 2)
    return None


def pilot_metrics(record):
    minutes = net_minutes(record)
    weeks = (round(record.setup_minutes / minutes, 2)
             if minutes and minutes > 0 and record.setup_minutes is not None else None)
    return {"minutes": minutes, "payback_weeks": weeks}


def pilot_folder(pm):
    return PRIVATE / settings.ops_environment / "pilot" / digest(pm.merchant_id, pm.id, pm.state_event_id)


def read_pilot(pm):
    folder = pilot_folder(pm)
    path = max(folder.glob("*.json"), default=None)
    if path is None:
        return {"revision": 0}
    try:
        row = json.loads(path.read_text(encoding="utf-8"))
        data = Pilot.model_validate({**row["data"], "request_key": "stored-pilot", "revision": row["revision"]})
        if (data.event_id != pm.state_event_id or data.revision != int(path.stem)
                or data.source != ("observed" if settings.ops_environment == "field" else "synthetic")):
            raise ValueError("试点记录不匹配")
        # 升级前未区分结果与交接的记录仍能查看，但不能推断回收周期。
        return {**row, **pilot_metrics(data)}
    except (KeyError, OSError, TypeError, ValueError):
        raise HTTPException(503, "试点记录无法核对，请恢复对应版本后复查") from None


async def review_pilot(db, pid, record=None, actor=None):
    if record:
        locked = await db.execute(update(ProductModel).where(ProductModel.id == pid,
            ProductModel.state_event_id == record.event_id).values(code=ProductModel.code))
        if not locked.rowcount:
            raise HTTPException(409, "正式版本已变化，请重新选择")
    state = await resolve_official_product_state(db, model_id_or_code=pid)
    if not state.model or state.model.id != pid or state.status != "v1_published":
        raise HTTPException(409, "只能复核当前正式版本")
    pm = state.model
    latest = read_pilot(pm)
    if not record:
        return {"latest": latest, "event_id": pm.state_event_id}
    if record.source != ("observed" if settings.ops_environment == "field" else "synthetic"):
        raise HTTPException(403, "演练与现场记录必须在各自环境登记")
    if (record.found > record.opportunities or max(record.missed, record.repeated) > record.assisted
            or (record.independent or 0) + (record.abandoned or 0) > (record.attempts or 0)
            or (record.mistakes or 0) > (record.attempts or 0)
            or (record.handed_over or 0) > (record.need_handoff or 0)
            or (record.unresolved or 0) > (record.attempts or 0) + (record.need_handoff or 0)):
        raise HTTPException(422, "发现人数、结果或交接数超过对应样本总量")
    fingerprint = digest(actor, record.model_dump())
    if latest.get("fingerprint") == fingerprint:
        return latest
    if latest["revision"] != record.revision:
        raise HTTPException(409, "本版已有其他复核，请刷新后重新核对")
    result = dict(data=record.model_dump(exclude={"request_key","revision"}), revision=record.revision+1,
                  actor=actor, at=now(), **pilot_metrics(record), fingerprint=fingerprint)
    try:
        save_once(pilot_folder(pm) / f"{result['revision']:012}.json", result)
    except FileExistsError:
        raise HTTPException(409, "本版已有其他复核，请刷新后重新核对") from None
    return result
