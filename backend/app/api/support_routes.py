"""客服只读本企业当前正式答复。脱敏描述仅在本次请求中使用。"""
import re
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.merchant_routes import require_merchant_auth
from app.core.config import settings
from app.core.database import get_db
from app.models.db_models import Merchant, MerchantUser, ProductEntry, ProductModel
from app.schemas.api_schemas import H5AiAssistRequest, LingFacts
from app.services.ai_assist_svc import is_hazard
from app.services.ling_svc import answer_public, has_private_text, public_targets
from app.services.official_state_svc import _default_channel_for_model, sanitize_amazon_text
from app.services.release_svc import read_public_published_bundle

router = APIRouter(prefix="/api/merchant/support", tags=["merchant-support"])
Auth = Annotated[tuple[MerchantUser, Merchant], Depends(require_merchant_auth)]
Session = Annotated[AsyncSession, Depends(get_db)]
Channel = Literal["unknown", "restricted", "direct"]


class Assist(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    channel: Channel = "unknown"
    question: str = Field(min_length=1, max_length=500)
    event_id: str = Field(min_length=1, max_length=64)
    facts: LingFacts = Field(default_factory=LingFacts)
    confirmed: bool = Field(default=False, strict=True)
    task_ref: str | None = Field(default=None, max_length=64)
    mode: Literal["local", "manual"] = "local"


def _text(value: str) -> str:
    # 回复文本始终排除链接，只有下方由本企业当前入口生成的 link 可发。
    return sanitize_amazon_text(re.sub(r"(?:www\.|[a-z]+://)\S+", "", value, flags=re.I))


async def _reading(db: AsyncSession, merchant: Merchant, product_id: str, channel: Channel,
                   variant: str | None, event_id: str | None) -> tuple[dict, dict]:
    model = await db.scalar(select(ProductModel).where(
        ProductModel.id == product_id, ProductModel.merchant_id == merchant.id,
        ProductModel.state_event_id.is_not(None),
    ))
    if not model:
        raise HTTPException(404, "未找到可答复的机型")
    entry = await db.scalar(select(ProductEntry).where(
        ProductEntry.merchant_id == merchant.id, ProductEntry.product_id == product_id,
        ProductEntry.kind == "primary", ProductEntry.status == "active",
    ).order_by(ProductEntry.created_at))
    if not entry:
        raise HTTPException(409, "机型入口不可用，请在原会话核实")
    bundle = await read_public_published_bundle(
        db, token_or_id=model.id, entry_code=entry.token_key, requested_lang="zh",
        target="lookup", requested_variant=variant,
    )
    if bundle.get("product_id") != model.id or (event_id and event_id != bundle["event_id"]):
        raise HTTPException(409, "厂家已换版，请重新核对本次答复")
    limited = (bundle["locked_channel"] != "STANDARD_DIRECT" or
               _default_channel_for_model(model, merchant) != "STANDARD_DIRECT")
    lookup = bundle.get("lookup") or {}
    panels = [_text(p["variant"]) for p in lookup.get("panels", [])]
    targets = public_targets(bundle)
    link = None
    if panels and not limited and channel == "direct" and not variant:
        link = f"{settings.public_base_url.rstrip('/')}/g/{entry.token_key}?target=lookup"
    return bundle, {
        "event_id": bundle["event_id"], "release_no": bundle["release_no"],
        "restricted": limited, "panels": panels, "link": link,
        "brand": _text((bundle.get("directory") or {}).get("brand") or lookup.get("brand") or ""),
        "lookup_title": _text(lookup.get("title") or ""),
        "targets": [{"item_id": t["item_id"], "title": _text(t["title"]), "category": t["category"]} for t in targets],
    }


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
):
    """保留 Q 的手动入口。只把已核实的产品和选项键放进 URL。"""
    response.headers["Cache-Control"] = "no-store"
    bundle, data = await _reading(db, auth[1], product_id, channel, variant if intent == "lookup" else None, event_id)
    if intent != "lookup":
        data.update(panels=[], link=None)
        data["reply"] = {
            "unsure": "请先看一下机身铭牌上的完整型号。看不清也可以告诉我，我帮您核实。",
            "different": "实物和现有图片不同，请先保留现状。告诉我能看到的特征，我来核实。",
            "failed": "您已经按说明检查过，提示仍亮。先不用重复操作，我们在这里继续核实。",
            "light": "请问是刚出现提示，还是已经按说明查过、提示仍然亮着？",
        }[intent]
    elif data["lookup_title"]:
        result = answer_public(bundle, H5AiAssistRequest(
            model_id=product_id, question=data["lookup_title"], facts=LingFacts(variant=variant),
            event_id=data["event_id"], confirmed=True,
        ))
        if variant and result.reason != "fit":
            raise HTTPException(409, "原面板的适配依据已失效，请重新核实")
        if not variant and data["panels"]:
            data["reply"] = _text(f"请看一下 {bundle['model_code']} 面板上的图案，和{'、'.join(data['panels'])}相符吗？都不像或看不清也可以告诉我。")
        else:
            data["reply"] = _text(result.answer)
    else:
        if variant:
            raise HTTPException(409, "当前无可核实的适配依据")
        data["reply"] = ""
    return data


@router.post("/products/{product_id}/assist")
async def assist(product_id: str, req: Assist, auth: Auth, db: Session, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if has_private_text(req.question) and not is_hazard(req.question):
        raise HTTPException(422, "请先删除联系方式、订单号或链接，只保留脱敏的问题")
    bundle, data = await _reading(
        db, auth[1], product_id, req.channel, req.facts.variant if req.confirmed else None, req.event_id,
    )
    observation = H5AiAssistRequest(model_id=product_id, **req.model_dump(exclude={"channel"}))
    result = answer_public(bundle, observation)
    if not req.confirmed or result.reason != "ask_variant":
        data["link"] = None
    text = result.answer
    if result.result == "handoff":
        text = {
            "tried": "您已经按说明试过了，不用再重复操作。我会在这里接着核实。",
            "model": "请先核对完整型号，看不清也可以告诉我，我来帮您确认。",
            "unknown_variant": "这款还需要核实。请保留现有包装，我会在这里继续帮您确认。",
        }.get(result.reason, "这项情况还没有可核实的依据，我会在这里帮您继续核实。")
    elif result.reason == "ask_variant":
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
