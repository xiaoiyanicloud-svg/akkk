"""厂家核表与登记。只接受原件行号，标记、答复人和服务结论由服务端读取。"""
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.merchant_routes import require_owner_auth
from app.core.database import get_db
from app.models.db_models import Merchant, MerchantUser
from app.services import lookup_studio_svc


def _private(response: Response):
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(prefix="/api/v1/merchant", tags=["merchant-lookup"], dependencies=[Depends(_private)])
Owner = Annotated[tuple[MerchantUser, Merchant], Depends(require_owner_auth)]
Session = Annotated[AsyncSession, Depends(get_db)]


class Revision(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)
    request_key: str = Field(min_length=1, max_length=128)
    expected_rev: int = Field(ge=0)


class Edit(Revision):
    line: int = Field(ge=1)


class SaveRow(Edit):
    variant: str = Field(min_length=1, max_length=32)
    table_id: str = Field(min_length=1, max_length=64)
    photo_id: str = Field(min_length=1, max_length=64)
    device_id: str | None = Field(default=None, min_length=1, max_length=64)


class RecordReply(Edit):
    duty: Literal["tech", "after_sales"]
    action: Literal["approve", "withdraw"]
    binding_id: str = Field(min_length=1, max_length=64)
    confirmed_display: bool = False
    confirmed_summary: bool = False


class SelectScope(Revision):
    include_service: bool


@router.get("/products/{product_id}/lookups")
async def read_studio(product_id: str, auth: Owner, db: Session):
    return await lookup_studio_svc.read_studio(db, auth[1], product_id)


@router.post("/products/{product_id}/lookups")
async def save_row(product_id: str, req: SaveRow, auth: Owner, db: Session):
    return await lookup_studio_svc.edit_row(db, *auth, product_id, req.model_dump())


@router.post("/products/{product_id}/lookups/{item_id}/review")
async def record_reply(product_id: str, item_id: str, req: RecordReply, auth: Owner, db: Session):
    return await lookup_studio_svc.edit_row(db, *auth, product_id, req.model_dump(), item_id=item_id)


@router.post("/products/{product_id}/lookups/{item_id}/scope")
async def select_scope(product_id: str, item_id: str, req: SelectScope, auth: Owner, db: Session):
    return await lookup_studio_svc.edit_row(db, *auth, product_id, req.model_dump(), item_id=item_id)

