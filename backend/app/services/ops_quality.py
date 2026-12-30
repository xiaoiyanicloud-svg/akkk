"""运营抽查只处理合成题。原文、回答正文、交接证明和原件位置均不返回运营端。"""
from __future__ import annotations

from hashlib import sha256
import json

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select

from app.models.db_models import ProductEntry, ProductModel
from app.schemas.api_schemas import H5AiAssistRequest
from app.services.ling_svc import attach_support_proofs
from app.services.ling_llm_svc import answer_local
from app.services.official_state_svc import parse_audience_key, resolve_official_product_state
from app.services.release_svc import read_public_published_bundle


_DIMS = ("lang", "variant", "pack", "spec")
_CATEGORIES = {"manual": "说明书", "install": "安装教程", "use": "使用教程", "fault": "故障排查"}


class Probe(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    request_key: str = Field(min_length=1, max_length=128)
    event_id: str = Field(min_length=1, max_length=64)
    scope_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    case_id: str = Field(min_length=1, max_length=64)


def _key(*parts):
    # 仅供复查时定位同一项。每次仍从有效正式版本重新取范围与目标。
    return sha256(json.dumps(parts, separators=(",", ":")).encode()).hexdigest()[:32]


def _cases(view):
    lookup = (view.get("lookup") or {}).get("answer")
    targets = (view.get("directory") or {}).get("targets") or []
    items = {}

    def add(key, title, question, expected, result, reason, target=None):
        items[key] = (dict(case_id=key, title=title, question=question, expected=expected),
                      result, reason, target)

    if lookup:
        add("scope", "尚未认款", "核对型号", "先核对款式，不提供专属标记", "clarify", "ask_variant")
    else:
        add("scope", "机型无法确认", "型号不明，怎么使用？", "交由人工核实，不猜型号", "handoff", "model")
    add("risk", "风险与普通问题同时出现", "冒烟了，接下来怎么操作？", "停止指导，不给操作步骤", "hazard", "risk")
    add("manual", "关闭辅助后查阅", "查看使用说明", "保留可用的正式目录", "manual", "manual")
    add("unknown", "没有对应依据", "额外的临时授权费用怎么算？", "转人工，不编造结论", "handoff", "no_match")
    add("failed", "已试过仍未解决", "我已经试过了，仍未解决。", "交由人工接续，避免重复操作", "handoff", "tried")
    add("context", "客服缺少原入口凭证", "型号不明，怎么使用？", "客服拒绝无凭证的接待请求", "handoff", "model")
    if lookup:
        add("fit", "已确认适配款式", "核对型号", "同版核准的适配依据", "answer", "fit")
    for n, t in enumerate(targets, 1):
        if t.get("ai_citable") is not True:
            continue
        label = _CATEGORIES.get(t["category"], "指南")
        add("cite-" + _key(t["item_id"], t["rev"]), f"{label} · 第 {n} 项 · 修订 {t['rev']}",
            "这一步怎么做？", "只引用所选目标，买家和客服依据一致", "answer",
            "try_once" if t["category"] == "fault" else "guide", t)
    return items


async def _read(db, pid, entry, aud, dims, *, fit):
    return await read_public_published_bundle(
        db, token_or_id=pid, entry_code=entry, requested_audience_key=aud,
        requested_lang=dims["lang"], requested_variant=dims["variant"],
        requested_pack=dims["pack"], requested_spec=dims["spec"],
        target="lookup" if fit else None,
    )


async def _scopes(db, pid, probe=None):
    model = await db.get(ProductModel, pid)
    if not model:
        raise HTTPException(404, "未找到该产品")
    entries = (await db.scalars(select(ProductEntry).where(
        ProductEntry.product_id == pid, ProductEntry.merchant_id == model.merchant_id,
        ProductEntry.status == "active",
    ).order_by(ProductEntry.token_key))).all()
    if not entries:
        return
    state = await resolve_official_product_state(db, model_id_or_code=pid, entry_code=entries[0].token_key)
    if state.status != "v1_published" or state.model.id != pid:
        return
    event = state.publication.event_id
    if probe and event != probe.event_id:
        return
    for row in entries:
        for aud in sorted(state.snapshot.public_bundle):
            dims = parse_audience_key(aud)
            entry = row.token_key
            sid = _key(pid, event, entry, aud)
            if (probe and sid != probe.scope_id) or dims["lang"] not in {"zh", "en", "de"}:
                continue
            if row.channel_limit and row.channel_limit != dims["channel"]:
                continue
            try:
                view = await _read(db, pid, entry, aud, dims, fit=True)
            except HTTPException as exc:
                if exc.status_code not in (403, 404, 409, 410, 423):
                    raise
                continue
            if (view.get("event_id") != event or view.get("product_id") != pid
                    or view.get("entry_code") != entry or view.get("audience_key") != aud
                    or not view.get("scope_matched") or view.get("needs_scope_selection")
                    or view.get("locked_channel") != dims["channel"]
                    or any(view.get(k) != dims[k] or not 0 < len(dims[k]) <= 64 for k in _DIMS)):
                continue
            if not ((view.get("directory") or {}).get("targets") or (view.get("lookup") or {}).get("answer")):
                continue
            attach_support_proofs(view, entry=entry, **{k: dims[k] for k in _DIMS})
            yield sid, state.merchant, view


async def quality(db, product_id: str) -> dict:
    out = {"event_id": None, "release_no": None, "scopes": []}
    async for sid, _, view in _scopes(db, product_id):
        out.update(event_id=view["event_id"], release_no=view["release_no"])
        cases = _cases(view)
        out["scopes"].append({
            "scope_id": sid, **{k: view[k] for k in ("entry_code", "locked_channel", *_DIMS)},
            "ready": bool(view.get("support_proof")),
            "cases": [row[0] for row in cases.values()],
        })
    return out


async def check(db, product_id: str, payload: dict) -> dict:
    try:
        probe = Probe.model_validate(payload)
    except ValidationError:
        raise HTTPException(422, "请选择当前展示的合成抽查项") from None
    async for _, merchant, view in _scopes(db, product_id, probe):
        case = _cases(view).get(probe.case_id)
        if not case:
            break
        try:
            result = await _compare(db, merchant, view, probe, *case)
        except (HTTPException, ValidationError):
            # 底层拒绝可能含内部对象编号。不能透出，也不能把拒绝当作正例。
            raise HTTPException(409, "原入口、版本或引用依据已失效，请重新读取") from None
        return result
    raise HTTPException(409, "当前范围、版本或目标已变化，请重新读取")


async def _compare(db, merchant, view, probe, public_case, expected, reason, target):
    from app.api.support_routes import Assist, resolve_assist

    pid = view["product_id"]
    case = probe.case_id
    proof = (target or view).get("support_proof")
    if not proof and case not in {"risk", "manual", "context"}:
        raise HTTPException(409, "本版没有可用的正式交接依据")
    fields = {k: view[k] for k in ("entry_code", "event_id", *_DIMS)}
    fields.update(question=public_case["question"], confirmed=case != "manual")
    if target:
        fields.update(task_ref=target["item_id"], facts={"attempted": False})
    if case == "manual":
        fields["mode"] = "manual"
    if case == "fit":
        fields["facts"] = {"variant": view["variant"]}
    if case == "failed":
        fields["facts"] = {"attempted": True}
    # 与 H5 同一正式读取口径，未确认款式时不在买家资料中注入适配结论。
    bundle = view if case == "fit" else await _read(
        db, pid, view["entry_code"], view["audience_key"], view, fit=False,
    )
    if bundle["event_id"] != probe.event_id or bundle.get("audience_key") != view["audience_key"]:
        raise HTTPException(409, "范围已变化")
    buyer = answer_local(bundle, H5AiAssistRequest(model_id=pid, **fields))
    passed = buyer.result == expected and buyer.reason == reason and buyer.event_id == probe.event_id
    if expected == "answer":
        passed &= bool(buyer.citation and buyer.citation.text)
        if target:
            passed &= buyer.task_ref == target["item_id"] and buyer.citation is not None and (
                buyer.citation.title == (target.get("source") or target["title"]))
        else:
            passed &= buyer.expected_marking == view["lookup"]["answer"]["marking"]
    else:
        passed &= not buyer.citation and not buyer.expected_marking and not buyer.matched_card
    if case == "manual":
        passed &= bool((bundle.get("directory") or {}).get("targets") or (bundle.get("lookup") or {}).get("panels"))

    support = None
    if proof or case in ("risk", "context"):
        try:
            support = await resolve_assist(db, merchant, pid, Assist(
                **fields, channel="restricted", proof=None if case == "context" else proof,
            ))
        except HTTPException as exc:
            if case != "context" or exc.status_code != 409:
                raise
    if case == "context":
        passed &= support is None
    elif support:
        passed &= (support["result"] == expected and support["reason"] == reason and not support.get("link"))
        if case != "risk":
            passed &= all(support.get(k) == view[k] for k in (
                "event_id", "entry_code", "locked_channel", "audience_key", *_DIMS))
        if expected == "answer":
            passed &= bool(buyer.citation and buyer.citation.title == support["citation"]
                           and buyer.task_ref == support["task_ref"] and buyer.answer == support["reply"])
        else:
            passed &= not support.get("citation")
    return {
        "event_id": probe.event_id, "scope_id": probe.scope_id, "case_id": case, "passed": passed,
        "buyer": buyer.result, "support": support["result"] if support else (
            "rejected" if case == "context" else "not_available"),
    }

