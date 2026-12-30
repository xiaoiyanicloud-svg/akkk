"""客服读取本企业当前正式答复。接待描述仅在本次请求中使用。"""
import hmac
import json
import re
import time
from urllib.parse import quote, urlencode
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Header, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.merchant_routes import require_merchant_auth
from app.core.config import settings
from app.core.database import get_db
from app.models.db_models import Merchant, MerchantUser, ProductEntry, ProductModel
from app.schemas.api_schemas import H5AiAssistRequest, LingFacts
from app.services.ai_assist_svc import is_hazard
from app.services import follow_work
from app.services.ling_svc import answer_public, has_private_text, support_proof
from app.services.ling_llm_svc import answer_local
from app.services.official_state_svc import _default_channel_for_model, sanitize_amazon_text
from app.services.release_svc import read_public_published_bundle

router = APIRouter(prefix="/api/merchant/support", tags=["merchant-support"])
Auth = Annotated[tuple[MerchantUser, Merchant], Depends(require_merchant_auth)]
Session = Annotated[AsyncSession, Depends(get_db)]
Channel = Literal["unknown", "restricted", "direct"]


class FollowScope(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    model_id: str = Field(min_length=1, max_length=64)
    entry_code: str = Field(min_length=1, max_length=96)
    lang: Literal["zh", "en", "de"]
    variant: str = Field(min_length=1, max_length=64)
    pack: str = Field(min_length=1, max_length=64)
    spec: str = Field(min_length=1, max_length=64)
    event_id: str = Field(min_length=1, max_length=64)
    proof: str = Field(pattern=r"^[0-9a-f]{64}$")
    task_ref: str | None = Field(None, min_length=1, max_length=64)
    step_id: str | None = Field(None, min_length=1, max_length=64)


class FollowRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    scope: FollowScope
    channel: Channel
    issue: Literal["tried", "different", "verify"]
    session_no: int = Field(ge=1, le=999999)
    request_key: str = Field(pattern=r"^[a-f0-9]{32}$")


class FollowReview(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    updated: FollowScope | None = None
    verified_item: bool = False


class FollowClose(FollowReview):
    review: str = Field(pattern=r"^[0-9]{1,12}[.][0-9a-f]{64}$")
    confirmed: bool


class Assist(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    channel: Channel = "unknown"
    question: str = Field(min_length=1, max_length=500)
    event_id: str | None = Field(None, min_length=1, max_length=64)
    facts: LingFacts = Field(default_factory=LingFacts)
    confirmed: bool = Field(default=False, strict=True)
    task_ref: str | None = Field(default=None, min_length=1, max_length=64)
    mode: Literal["local", "manual"] = "local"
    entry_code: str | None = Field(None, min_length=1, max_length=96)
    lang: Literal["zh", "en", "de"] | None = None
    variant: str | None = Field(None, max_length=64)
    pack: str | None = Field(None, max_length=64)
    spec: str | None = Field(None, max_length=64)
    step_id: str | None = Field(None, min_length=1, max_length=64)
    proof: str | None = Field(None, max_length=64)
    selected_ref: str | None = Field(None, min_length=1, max_length=64)


def _text(value: str) -> str:
    # 回复文本始终排除链接，只有下方由本企业当前入口生成的 link 可发。
    import unicodedata
    text = unicodedata.normalize("NFKC", value)
    if re.search(r"(?://|(?:https?|ftp|tel|javascript|data|mailto|weixin):|www[.。]|(?:[\w-]+[.。])+(?:[a-z]{2,}|中国)(?![a-z])|(?:\d+\.){3}\d+)",
                 re.sub(r"[\s\u200b-\u200f\u2060\ufeff]+", "", text), re.I):
        raise HTTPException(409, "内容含站外信息，请在原会话核对")
    return sanitize_amazon_text(value)


async def _owned(db, merchant, product_id):
    model = await db.scalar(select(ProductModel).where(
        ProductModel.id == product_id, ProductModel.merchant_id == merchant.id,
        ProductModel.state_event_id.is_not(None),
    ))
    if not model:
        raise HTTPException(404, "未找到可答复的机型")
    return model


async def _reading(db: AsyncSession, merchant: Merchant, product_id: str, channel: Channel,
                   variant: str | None, event_id: str | None, *,
                   entry_code, lang, pack, spec, proof, task_ref, step_id) -> tuple[dict, dict]:
    model = await _owned(db, merchant, product_id)
    if not all((entry_code, lang, variant, pack, spec, event_id, proof)):
        raise HTTPException(409, "缺少完整的原指南上下文，请在原会话核对")
    entry = await db.scalar(select(ProductEntry).where(
        ProductEntry.merchant_id == merchant.id, ProductEntry.product_id == product_id,
        ProductEntry.token_key == entry_code, ProductEntry.status == "active",
    ))
    if not entry:
        raise HTTPException(409, "原入口不可用，请在原会话核实")
    bundle = await read_public_published_bundle(
        db, token_or_id=model.id, entry_code=entry.token_key, requested_lang=lang,
        requested_pack=pack, requested_spec=spec, target="lookup", requested_variant=variant,
    )
    expected = support_proof(bundle, task_ref, step_id)
    if (bundle.get("product_id") != model.id or event_id != bundle.get("event_id")
            or (lang, variant, pack, spec) != tuple(bundle.get(k) for k in ("lang", "variant", "pack", "spec"))
            or not expected or not re.fullmatch("[a-f0-9]{64}", proof) or not hmac.compare_digest(expected, proof)):
        raise HTTPException(409, "入口、范围、版本或依据已变化，请重新取得原指南上下文")
    limited = (bundle["locked_channel"] != "STANDARD_DIRECT" or
               _default_channel_for_model(model, merchant) != "STANDARD_DIRECT")
    lookup = {} if task_ref else bundle.get("lookup") or {}
    answer = lookup.get("answer")
    panels = [_text(variant)] if answer and answer["variant"] == variant else []
    targets = [t for t in (bundle.get("directory") or {}).get("targets", [])
               if t.get("ai_citable") is True and (not task_ref or task_ref == t["item_id"])]
    link = None
    if panels and not limited and channel == "direct":
        query = urlencode(dict(target="lookup", lang=lang, variant=variant, pack=pack, spec=spec))
        link = f"{settings.public_base_url.rstrip('/')}/g/{quote(entry.token_key, safe='')}?{query}"
    return bundle, {
        "event_id": bundle["event_id"], "release_no": bundle["release_no"],
        **{k: bundle[k] for k in ("entry_code", "locked_channel", "lang", "variant", "pack", "spec",
                                    "scope_matched", "audience_key")},
        "product_id": model.id, "context_ref": task_ref, "step_id": step_id,
        "lookup_ref": [answer["item_id"], answer["rev"]] if answer else None,
        "restricted": limited, "panels": panels, "link": link,
        "brand": _text((bundle.get("directory") or {}).get("brand") or lookup.get("brand") or ""),
        "lookup_title": _text(lookup.get("title") or "") if panels else "",
        "targets": [{"item_id": t["item_id"], "title": _text(t["title"]), "category": t["category"],
                     "rev": t["rev"], "source": _text(t["source"]), "ai_citable": True} for t in targets],
    }


async def _follow_scope(db, merchant, scope: FollowScope, channel: Channel):
    return await _reading(db, merchant, scope.model_id, channel, scope.variant, scope.event_id,
                          entry_code=scope.entry_code, lang=scope.lang, pack=scope.pack, spec=scope.spec,
                          task_ref=scope.task_ref, step_id=scope.step_id, proof=scope.proof)


def _card(row, user):
    return {**{k: row[k] for k in ("id", "session_no", "issue", "channel", "release_no", "code", "created")},
            "mine": user.id == row["created_by"]}


@router.get("/follow-ups")
async def follow_list(auth: Auth, response: Response):
    response.headers["Cache-Control"] = "no-store"
    return [_card(r, auth[0]) for r in follow_work.pending(auth[1].id)]


@router.post("/follow-ups")
async def follow_add(req: FollowRequest, auth: Auth, db: Session, response: Response):
    response.headers["Cache-Control"] = "no-store"
    user, merchant = auth
    _, data = await _follow_scope(db, merchant, req.scope, req.channel)
    model = await _owned(db, merchant, req.scope.model_id)
    row = follow_work.register(merchant.id, user.id, req.request_key, {
        "session_no": req.session_no, "issue": req.issue, "scope": req.scope.model_dump(),
        "channel": "restricted" if data["restricted"] else req.channel,
        "release_no": data["release_no"], "code": _text(model.code),
    })
    return _card(row, user)


async def _review_follow(uid: str, req: FollowReview, auth, db, at: int):
    user, merchant = auth
    row = follow_work.find(merchant.id, uid)
    original = FollowScope.model_validate(row["scope"])
    scope = req.updated or original
    # 只有实物差异单可使用买家重新确认的新版款式。其他维度不能随意替换。
    keys = ("model_id", "entry_code", "lang", "pack", "spec", "task_ref", "step_id")
    if any(getattr(original, k) != getattr(scope, k) for k in keys):
        raise HTTPException(409, "新指南与本单原入口、范围或步骤不同，请回原会话重新核实")
    if scope.variant != original.variant and (row["issue"] != "different" or not req.verified_item):
        raise HTTPException(409, "请回原会话重新核对本单实物和适用款式")
    bundle, data = await _follow_scope(db, merchant, scope, row["channel"])
    updated = scope.event_id != original.event_id
    title = answer = ""
    if row["issue"] == "different":
        if not updated:
            raise HTTPException(409, "原版仍需核实。请负责人核准并发布后，再从原会话取得新版指南信息")
        if not req.verified_item:
            raise HTTPException(409, "请回原会话确认买家已重新核对实物")
        title = data["lookup_title"]
        if title:
            result = answer_local(bundle, H5AiAssistRequest(
                model_id=scope.model_id, question=title, facts=LingFacts(variant=scope.variant),
                event_id=scope.event_id, confirmed=True, lang=scope.lang,
            ))
            if result.reason != "fit":
                raise HTTPException(409, "无法核对本版适配依据，请交负责人核实")
            answer = _text(result.answer)
        if not title and scope.task_ref and data["targets"]:
            title = data["targets"][0]["title"]
        if not title:
            raise HTTPException(409, "新版尚无可核实的对应依据，请继续交负责人核实")
    # 仅返回可核对的标题，技术答复须回到接待台核实实物与事实后再取。
    channel = "restricted" if data["restricted"] else row["channel"]
    fields = [uid, user.id, merchant.id, at, scope.proof, channel, title, answer, data["targets"], data["lookup_ref"]]
    stamp = hmac.digest(settings.app_secret.encode(), json.dumps(fields).encode(), "sha256").hex()
    return {"review": f"{at}.{stamp}", "release_no": data["release_no"], "updated": updated,
            "title": title, "answer": answer, "channel": channel}


@router.post("/follow-ups/{uid}/review")
async def follow_review(uid: str, req: FollowReview, auth: Auth, db: Session, response: Response):
    response.headers["Cache-Control"] = "no-store"
    return await _review_follow(uid, req, auth, db, int(time.time()))


@router.post("/follow-ups/{uid}/close")
async def follow_close(uid: str, req: FollowClose, auth: Auth, db: Session, response: Response):
    response.headers["Cache-Control"] = "no-store"
    at = int(req.review.split(".")[0])
    if not req.confirmed or not 0 <= time.time() - at <= 600:
        raise HTTPException(409, "请重新核对本单，并确认已在原会话答复")
    current = await _review_follow(uid, req, auth, db, at)
    if not hmac.compare_digest(current["review"], req.review):
        raise HTTPException(409, "接待或依据有变化，请重新核对本单")
    follow_work.close(auth[1].id, uid)
    return {"closed": uid}


@router.get("/products")
async def list_products(auth: Auth, db: Session, response: Response):
    response.headers["Cache-Control"] = "no-store"
    products = (await db.scalars(select(ProductModel).where(
        ProductModel.merchant_id == auth[1].id, ProductModel.state_event_id.is_not(None),
    ).order_by(ProductModel.code))).all()
    return [{"id": p.id, "code": _text(p.code),
             "restricted": _default_channel_for_model(p, auth[1]) != "STANDARD_DIRECT"} for p in products]


@router.get("/products/{product_id}")
async def support_reply(
    product_id: str, auth: Auth, db: Session, response: Response,
    channel: Channel = "unknown",
    intent: Literal["lookup", "light", "failed", "different", "unsure"] = "lookup",
    variant: str | None = Query(None, max_length=64),
    event_id: str | None = None,
    entry_code: str | None = Query(None, min_length=1, max_length=96),
    lang: Literal["zh", "en", "de"] | None = None,
    pack: str | None = Query(None, max_length=64),
    spec: str | None = Query(None, max_length=64),
    task_ref: str | None = Query(None, min_length=1, max_length=64),
    step_id: str | None = Query(None, min_length=1, max_length=64),
    proof: str | None = Header(None, alias="X-Guide-Proof", max_length=64),
):
    """保留 Q 的手动入口。只把已核实的产品和选项键放进 URL。"""
    response.headers["Cache-Control"] = "no-store"
    bundle, data = await _reading(db, auth[1], product_id, channel, variant, event_id,
                                  entry_code=entry_code, lang=lang, pack=pack, spec=spec,
                                  proof=proof, task_ref=task_ref, step_id=step_id)
    if not data["lookup_title"] and intent in ("light", "failed"):
        raise HTTPException(422, "本范围没有对应的适配说明")
    if intent != "lookup":
        data.update(panels=[], link=None)
        data["reply"] = {
            "unsure": "请先看一下机身铭牌上的完整型号。看不清也可以告诉我，我帮您核实。",
            "different": "实物和现有图片不同，请先保留现状。告诉我能看到的特征，我来核实。",
            "failed": "您已经按说明检查过，提示仍亮。先不用重复操作，我们在这里继续核实。",
            "light": "请问是刚出现提示，还是已经按说明查过、提示仍然亮着？",
        }[intent]
    elif data["lookup_title"]:
        result = answer_local(bundle, H5AiAssistRequest(
            model_id=product_id, question=data["lookup_title"], facts=LingFacts(variant=variant),
            event_id=data["event_id"], confirmed=True, lang=lang,
        ))
        if result.reason != "fit":
            raise HTTPException(409, "原适配依据已失效，请重新核实")
        data["reply"] = _text(result.answer)
    else:
        data["reply"] = ""
    return data


@router.post("/products/{product_id}/assist")
async def assist(product_id: str, req: Assist, auth: Auth, db: Session, response: Response):
    response.headers["Cache-Control"] = "no-store"
    return await resolve_assist(db, auth[1], product_id, req)


async def resolve_assist(db: AsyncSession, merchant: Merchant, product_id: str, req: Assist):
    """客服与平台受控合成题共用只读决策，入口分别鉴权。"""
    if is_hazard(req.question) or is_hazard(req.facts.marking or ""):
        await _owned(db, merchant, product_id)
        warning = req.question if is_hazard(req.question) else req.facts.marking
        danger = answer_public({}, H5AiAssistRequest(model_id=product_id, question=warning, lang=req.lang))
        return {"result": "hazard", "reason": "risk", "reply": danger.answer, "facts": {},
                "citation": None, "link": None, "task_ref": None, "panels": [], "targets": []}
    if has_private_text(req.question):
        raise HTTPException(422, "请先删除联系方式、订单号或链接，只保留脱敏的问题")
    bundle, data = await _reading(
        db, merchant, product_id, req.channel, req.variant, req.event_id,
        entry_code=req.entry_code, lang=req.lang, pack=req.pack, spec=req.spec,
        proof=req.proof, task_ref=req.task_ref, step_id=req.step_id,
    )
    if req.facts.variant and req.variant != req.facts.variant:
        raise HTTPException(409, "接待款式与已核对入口不符")
    if req.selected_ref and not any(t["item_id"] == req.selected_ref for t in data["targets"]):
        raise HTTPException(409, "目标已失效或不在本次范围")
    fields = req.model_dump(exclude={"channel", "proof", "selected_ref", "task_ref"})
    observation = H5AiAssistRequest(model_id=product_id, task_ref=req.task_ref or req.selected_ref, **fields)
    result = answer_local(bundle, observation)
    data["link"] = None
    text = result.answer
    if result.result == "handoff":
        text = {
            "tried": "您已经按说明试过了，不用再重复操作。我会在这里接着核实。",
            "model": "请先核对完整型号，看不清也可以告诉我，我来帮您确认。",
            "unknown_variant": "这款还需要核实。请保留现有包装，我会在这里继续帮您确认。",
        }.get(result.reason, "这项情况还没有可核实的依据，我会在这里帮您继续核实。")
        if "directory" in bundle and not bundle.get("lookup") and result.reason == "unknown_variant":
            text = "这款还需要核实。请先保留现状，我会在这里继续确认。"
    elif result.reason == "ask_variant":
        # 未认款时原入口不含任何已核实选项，不能借用别的款式生成建议。
        if not data["panels"]:
            text = "请先在原指南里确认款式，再把更新后的指南信息发到这里。看不清时请告诉我，我会继续帮您核实。"
        elif len(data["panels"]) == 1:
            text = f"请确认面板是不是「{data['panels'][0]}」。如果不同或看不清，请告诉我。"
        else:
            text = f"请核对面板是{'、'.join(data['panels'])}中的哪一种。都不像或看不清时请告诉我。"
    elif result.result == "mismatch":
        text = text.replace("联系店铺核实", "我会接着为您核实")
    cited = result.citation
    return {
        **data, "result": result.result, "reason": result.reason, "source": result.source,
        "facts": result.facts.model_dump(exclude_none=True), "task_ref": result.task_ref,
        "citation": _text(cited.title) if cited and req.confirmed else None,
        "reply": _text(text) if req.confirmed else "",
    }
