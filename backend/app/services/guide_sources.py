"""L07 受权私有收件。只允许离线读原件，禁止跨商家、扩大权限或把客户反馈当事实。"""
from __future__ import annotations

from dataclasses import dataclass
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import SourceBinding, SourceVersion
from app.services import extraction_svc as extraction, source_inbox_svc as inbox
from app.services.knowledge_studio_svc import _digest

TAG = {"install": "installation", "use": "operation", "manual": "manual", "fault": "troubleshooting"}
PREFIX = "gi1:"
DISPLAY = {"internal_read", "display_copy", "public_display"}


def require(value, message: str, code=422):
    if not value:
        raise HTTPException(code, message)


def scope(channel):
    return f"{channel}|zh|default|default|default"


def check_rights(b, sv, *, pid, channel, category=None, display=False, internal=False, allow_manual_fallback=False):
    require(b.product_id in (None, pid), "原件不属于当前产品", 404)
    require(internal == b.context_key.startswith(PREFIX), "请使用原始收件许可", 403)
    require(not extraction._is_customer_feedback_binding(b, sv), "客服记录与买家原话不能用作技术事实", 403)
    now = extraction._now()
    require(b.decision != "revoke" and not sv.blocked_at and sv.ingest_state == "ready"
            and b.redaction_state in ("not_applicable", "redacted"), "原件或许可已停止使用", 409)
    require((not b.valid_from or extraction._ensure_aware(b.valid_from) <= now)
            and (not b.valid_until or now < extraction._ensure_aware(b.valid_until)), "不在授权时段", 409)
    require(not b.allowed_channels or channel in b.allowed_channels, "资料未授权当前渠道", 403)
    require(not b.allowed_locales or "zh" in b.allowed_locales, "资料未授权中文使用", 403)
    # 先拒绝有限页段、指定轮次，绝不把局部许可当作整件许可。
    require(not b.allowed_run_id and b.permitted_ranges in (None, [], {}),
            "仅限指定轮次或片段，请走原提取轮次核对", 403)
    require((DISPLAY if display else {"internal_read"}) <= set(b.rights or []),
            "缺少内部核对或图片展示权限", 403)
    if display:
        require(sv.mime.startswith("image/"), "图片必须是已允许整张对外展示的独立图", 422)
    if category and b.purpose_tags:
        allowed = {TAG[category]} | ({"manual"} if (allow_manual_fallback and not internal) else set())
        require(bool(allowed & set(b.purpose_tags)), "该项不在资料的授权用途内", 403)


@dataclass
class Source:
    grant: SourceBinding
    version: SourceVersion
    file: dict
    locators: dict

    @property
    def pin(self):
        b, v = self.grant, self.version
        return {"binding_id": b.binding_id, "grant_rev": b.grant_rev, "source_id": b.source_id,
                "version_no": int(b.version_no), "digest": v.digest, "epoch": int(v.access_epoch)}

    def line(self, number):
        require(number in self.locators, "原文行不存在、缺页或不可读")
        return self.locators[number]


def read_lines(b, sv, raw):
    file = {"binding_id": b.binding_id, "name": sv.original_name, "status": "unread",
            "reason": "未支持该格式，请补充带文字层的 PDF 或 UTF-8 文本", "lines": []}
    locators = {}
    if sv.mime.startswith("image/"):
        file.update(status="image", reason="图片只供人核对，未自动识别图中事实")
        return Source(b, sv, file, locators)
    value, extent, unit = extraction._read_source_text_and_extent(sv, raw)
    if value is None:
        return Source(b, sv, file, locators)
    if unit == "char":
        pages = [value]
    elif unit == "page":
        pages = value
    else:
        return Source(b, sv, file, locators)
    require(sum(map(len, pages)) <= 160000, "请按章节拆分，当前文档未完整处理")
    index = 0
    missed = []
    for page, text in enumerate(pages, 1):
        if not text.strip() or "\ufffd" in text:
            missed.append(page)
            continue
        offset = 0
        for line in text.splitlines(keepends=True):
            index += 1
            clean = line.strip().lstrip("\ufeff").strip()
            first = offset + (line.find(clean) if clean else 0)
            offset += len(line)
            if not clean:
                continue
            if len(clean) > 1800:
                missed.append(page)
                continue
            entry = {"line": index, "text": clean}
            loc = {"type": "text", "start": first, "end": first + len(clean)}
            if unit == "page":
                entry["page"] = page
                loc = {"type": "pdf", "page": page, "note": f"全件第 {index} 行"}
            locators[index] = (clean, loc)
            file["lines"].append(entry)
    if missed:
        file["reason"] = "含未读页或过长行，请补齐后整件再读。页码 " + str(sorted(set(missed)))
        # 不把缺页文件中的截取片段当成完整安全条件。
        locators.clear()
    elif locators and extent.get("known"):
        file.update(status="read", reason="")
    return Source(b, sv, file, locators)


class Sources:
    def __init__(self, db: AsyncSession, merchant, actor):
        self.db, self.mid, self.actor = db, merchant.id, actor.id
        self.locking = False
        self.attached = {}

    async def load(self, ref, pid, channel, *, category=None, display=False, internal=False, content=True, allow_manual_fallback=False):
        bid = ref["binding_id"]
        if self.locking:
            # 与 T08 变更共用同一个 T07 锁，锁后再读许可头，避免先读后等。
            version = await self.db.scalar(select(SourceVersion).join(SourceBinding, (
                (SourceBinding.merchant_id == SourceVersion.merchant_id)
                & (SourceBinding.source_id == SourceVersion.source_id)
                & (SourceBinding.version_no == SourceVersion.version_no)
            )).where(SourceVersion.merchant_id == self.mid, SourceBinding.binding_id == bid,
                     SourceBinding.grant_rev == ref["grant_rev"]).with_for_update(of=SourceVersion)
                .execution_options(populate_existing=True))
            require(version is not None, "原件不存在或许可已变化", 404)
        b, sv, _ = await extraction._check_binding_and_source(
            self.db, merchant_id=self.mid, binding_id=bid, grant_rev=ref["grant_rev"],
            mode="offline_rule", guide_internal=internal)
        require(b and sv and b.grant_rev == ref["grant_rev"], "许可版本变化，请重新读取", 409)
        check_rights(b, sv, pid=pid, channel=channel, category=category, display=display, internal=internal,
                     allow_manual_fallback=allow_manual_fallback)
        s = Source(b, sv, {}, {})
        if "digest" in ref:
            require(s.pin == ref, "原文、许可或隔离状态已经变化", 409)
        if content:
            # 只能在任何业务写入之前执行。损坏时原收件服务会独立提交隔离决定。
            _, raw = await inbox.read_private_source_bytes(
                self.db, merchant_id=self.mid, source_version_id=sv.source_version_id)
            s = read_lines(b, sv, raw)
        return s

    async def attach(self, src, pid, category, channel, *, display=False, allow_manual_fallback=False):
        b = src.grant
        check_rights(b, src.version, pid=pid, channel=channel, category=category, display=display,
                     allow_manual_fallback=allow_manual_fallback)
        if b.product_id:
            return src.pin
        # 不修改原收件的归属。内部派生许可仅服务本次已选目标，在 T11 同时保存父、子精确版本。
        purpose = TAG[category]
        fingerprint = _digest([pid, src.pin, purpose, channel, display])
        if fingerprint not in self.attached:
            ctx = f"{PREFIX}{b.binding_id}:{b.grant_rev}"
            require(len(ctx) <= 64, "原授权标识过长，不能截断建档")
            result = await inbox.create_or_update_binding(
                self.db, merchant_id=self.mid, grantor_account=self.actor, source_id=b.source_id,
                version_no=b.version_no, decision="grant", product_id=pid, context_key=ctx,
                purpose_tags=[purpose], redaction_state=b.redaction_state, ai_allowed=False,
                rights=sorted(DISPLAY) if display else ["internal_read"],
                allowed_channels=[channel], allowed_locales=["zh"],
                valid_from=b.valid_from, valid_until=b.valid_until,
                request_key=PREFIX + fingerprint, reason="向导私有依据，原授权持续有效方可使用",
                guide_internal=True)
            child = result["binding"]
            require(child["context_key"] == ctx and child["product_id"] == pid, "产品许可绑定不符", 409)
            self.attached[fingerprint] = {**src.pin, "binding_id": child["binding_id"],
                                          "grant_rev": child["grant_rev"]}
        return self.attached[fingerprint]

    async def verify_link(self, link, pid, channel, category, *, allow_manual_fallback=False):
        parent, child = link["parent"], link["child"]
        display = link["display"]
        src = await self.load(parent, pid, channel, category=category, display=display, content=False,
                              allow_manual_fallback=allow_manual_fallback)
        if parent != child:
            derived = await self.load(child, pid, channel, category=category, display=display,
                                      internal=True, content=False)
            ctx = f"{PREFIX}{src.grant.binding_id}:{src.grant.grant_rev}"
            require(derived.grant.product_id == pid and derived.grant.context_key == ctx
                    and src.version.source_version_id == derived.version.source_version_id,
                    "来源与产品许可失去关联", 409)
        else:
            require(src.grant.product_id == pid, "缺少产品许可", 409)
        return src.version.source_version_id
