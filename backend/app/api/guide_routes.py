"""L07 导入、私稿和人工核准。没有冻结或发布入口。"""
from __future__ import annotations

from typing import Annotated, Literal
from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.merchant_routes import require_owner_auth
from app.core.database import get_db
from app.models.db_models import Merchant, MerchantUser
from app.services.guide_intake_svc import GuideIntake


def private(response: Response):
    response.headers["Cache-Control"] = "private, no-store"


router = APIRouter(prefix="/api/v1/merchant", tags=["guide-intake"], dependencies=[Depends(private)])
Owner = Annotated[tuple[MerchantUser, Merchant], Depends(require_owner_auth)]
Session = Annotated[AsyncSession, Depends(get_db)]
Id = Annotated[str, Field(min_length=1, max_length=64)]
ReqKey = Annotated[str, Field(min_length=1, max_length=128)]
Text = Annotated[str, Field(max_length=500)]
Short = Annotated[str, Field(max_length=120)]
Position = Annotated[float, Field(ge=0, le=100, allow_inf_nan=False)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Grant(Strict):
    binding_id: Id
    grant_rev: int = Field(ge=1)


class Inspect(Strict):
    bindings: list[Grant] = Field(min_length=1, max_length=16)
    consent: bool
    model_code: Id | None = None


class Step(Strict):
    title: Short
    instruction: Text
    expected_result: Text
    x: Position | None = None
    y: Position | None = None
    location: Short | None = None
    help_question: Short | None = None
    help_text: Text | None = None


class Target(Strict):
    key: ReqKey
    binding_id: Id
    line: int = Field(ge=1)
    category: Literal["install", "use", "manual", "fault"]
    kind: Literal["action", "checklist", "professional", "diagram", "reference", "diagnose"]
    title: Short
    summary: Text
    prerequisite: Text
    aliases: list[Short] = Field(max_length=12)
    steps: list[Step] = Field(min_length=1, max_length=20)
    failure: Text
    scope: Literal["product", "accessory"]
    related: ReqKey | None = None
    photo_id: Id | None = None
    wrong_id: Id | None = None
    wrong_step: int | None = Field(default=None, ge=0, lt=20)
    visibility: list[Literal["public", "assistant"]] = Field(default_factory=list, max_length=2)


class Replacement(Strict):
    item_id: Id
    expected_rev: int = Field(ge=1)
    replace_restricted: bool | None = None


class Adopt(Inspect):
    model_code: Id
    name: Short
    brand: Short
    digest: str = Field(min_length=64, max_length=64)
    request_key: ReqKey
    targets: list[Target] = Field(min_length=1, max_length=40)
    manual_keys: list[ReqKey] | None = Field(default=None, max_length=40)
    layout_checks: dict[Id, list[int]] | None = Field(default=None, max_length=16)
    replacements: dict[ReqKey, Replacement] | None = Field(default=None, min_length=1, max_length=40)
    product_id: Id | None = None
    expected_revision: int | None = Field(default=None, ge=0)
    device_id: Id | None = None


class Edit(Strict):
    request_key: ReqKey
    target: Target
    expected_revision: int = Field(ge=0)
    replacement: Grant | None = None


class Decision(Strict):
    item_id: Id
    rev: int = Field(ge=1)
    confirmed: bool
    visibility: list[Literal["public", "assistant"]] = Field(default_factory=list, max_length=2)
    duties: list[Id] = Field(min_length=1, max_length=5)
    person: ReqKey
    receipt_id: Id | None = None
    receipt_line: int | None = Field(default=None, ge=1)


class Review(Strict):
    request_key: ReqKey
    items: list[Decision] = Field(min_length=1, max_length=40)


@router.post("/guide-intake/inspect")
async def inspect(req: Inspect, auth: Owner, db: Session):
    return await GuideIntake(db, *auth).inspect(req.model_dump(exclude_none=True))


@router.post("/guide-intake/adopt")
async def adopt(req: Adopt, auth: Owner, db: Session):
    return await GuideIntake(db, *auth).write("adopt", req.product_id, req.model_dump(exclude_none=True))


@router.get("/products/{product_id}/guide-draft")
async def draft(product_id: str, auth: Owner, db: Session):
    return await GuideIntake(db, *auth).draft(product_id)


@router.post("/products/{product_id}/guide-edit")
async def edit(product_id: str, req: Edit, auth: Owner, db: Session):
    return await GuideIntake(db, *auth).write("edit", product_id, req.model_dump(exclude_none=True))


@router.post("/products/{product_id}/guide-review")
async def review(product_id: str, req: Review, auth: Owner, db: Session):
    return await GuideIntake(db, *auth).write("review", product_id, req.model_dump(exclude_none=True))
