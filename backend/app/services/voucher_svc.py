from __future__ import annotations

from datetime import datetime, timedelta, timezone
import secrets
from typing import Any
import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.notify_webhook import push_voucher_webhook
from app.core.config import settings
from app.core.security import generate_short_voucher_code, hash_magic_token, sign_voucher_hmac
from app.models.db_models import InspectLog, Product, Tenant, Voucher
from app.schemas.guide import VoucherIssueRequest, VoucherIssueResponse


async def issue_voucher(
    db: AsyncSession,
    *,
    session_claims: dict[str, Any],
    req: VoucherIssueRequest,
) -> VoucherIssueResponse:
    res = await db.execute(select(InspectLog).where(InspectLog.id == req.inspect_log_id))
    rec = res.scalar_one_or_none()
    if not rec or rec.session_id != session_claims["sid"]:
        raise HTTPException(status_code=403, detail="Invalid or unbound inspect_log_id")

    if rec.verdict not in ("PART_DEFECT", "MANUAL_EVIDENCE", "UNCERTAIN", "PASS"):
        raise HTTPException(status_code=400, detail="Inspect verdict not eligible for voucher issuance")

    tid = session_claims["tid"]
    pid = session_claims["pid"]
    did_hash = session_claims["did"]

    p_res = await db.execute(select(Product).where(Product.id == pid))
    product = p_res.scalar_one()
    t_res = await db.execute(select(Tenant).where(Tenant.id == tid))
    tenant = t_res.scalar_one()

    compliance = session_claims.get("cp", "STANDARD_DIRECT")
    spare_sku = req.matched_spare_sku or rec.matched_spare_sku
    spare_name = None
    spare_cost = 0.0
    for sp in product.spares_json or []:
        if sp["sku"] == spare_sku:
            spare_name = sp["name_i18n"].get(req.lang) or sp["name_i18n"].get("en")
            spare_cost = float(sp.get("part_cost", 0.0))
            break

    # Active 4-char code uniqueness per tenant
    existing_res = await db.execute(select(Voucher.voucher_no).where(Voucher.tenant_id == tid))
    existing_codes = {row[0] for row in existing_res.all()}
    voucher_no = generate_short_voucher_code(existing_codes)

    # Quiet duplicate-claim counter over past 30 days (front-end never rejects buyer!)
    cutoff_30d = datetime.now(timezone.utc) - timedelta(days=30)
    dup_res = await db.execute(
        select(Voucher.id).where(
            Voucher.tenant_id == tid,
            Voucher.device_fp_hash == did_hash,
            Voucher.created_at >= cutoff_30d,
        )
    )
    dup_count = len(dup_res.all())

    return_loss = float(product.unit_return_loss)
    net_saved = max(return_loss - spare_cost, 0.0)
    sig = sign_voucher_hmac(voucher_no, product.id, rec.guide_id, spare_sku)
    magic_token = secrets.token_urlsafe(24)
    magic_hash = hash_magic_token(magic_token)
    now_dt = datetime.now(timezone.utc)
    created_iso = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    model_code = product.model_code

    rec.bound_to_voucher = True
    v = Voucher(
        id=str(uuid.uuid4()),
        voucher_no=voucher_no,
        tenant_id=tid,
        product_id=product.id,
        guide_id=rec.guide_id,
        inspect_log_id=rec.id,
        device_fp_hash=did_hash,
        dup_claim_count=dup_count,
        voucher_type=req.voucher_type,
        matched_spare_sku=spare_sku,
        proof_image_key=rec.raw_image_key,
        currency=product.currency,
        return_loss_avoided=return_loss,
        spare_part_cost=spare_cost,
        net_saved_amount=net_saved,
        outcome="UNVERIFIED",
        hmac_sig=sig,
        magic_token_hash=magic_hash,
        magic_expires_at=now_dt + timedelta(days=7),
        created_at=now_dt,
        updated_at=now_dt,
    )
    db.add(v)
    await db.commit()

    await push_voucher_webhook(
        tenant.notify_webhook_url,
        voucher_no=voucher_no,
        model_code=model_code,
        spare_name=spare_name or spare_sku or "Small Part",
        dup_claim_count=dup_count,
        magic_url=f"{settings.public_base_url.rstrip('/')}/m/v/{magic_token}",
    )

    if req.lang == "zh":
        neutral_notice = (
            f"AI 初筛疑似【{spare_name or spare_sku or '小配件'}】异常或缺失 · 请复制口令发原购买店铺客服复核补寄"
        )
        copy_text = (
            f"【售后补发核销口令: {voucher_no}】型号 {model_code}，"
            f"建议核查补发配件：{spare_name or spare_sku or '详见实拍图'}（已附现场照片，无需退整机）。"
        )
        return_guide = (
            "打开您下单的购物 App（淘宝/京东/拼多多）→【我的订单】→【联系卖家】粘贴发送上方口令即可，不用退回整机。"
            if compliance == "STANDARD_DIRECT"
            else "请打开购买店铺订单页 →【联系卖家】粘贴发送上方口令，由品牌官方客服核实补寄。"
        )
    elif req.lang == "de":
        neutral_notice = (
            f"Vorab-Prüfung: Mögliches Teilproblem ({spare_name or spare_sku or 'Ersatzteil'}) · Bitte Code an Verkäufer senden"
        )
        copy_text = (
            f"[Service-Code: {voucher_no}] Modell {model_code}, "
            f"Geprüftes Teil: {spare_name or spare_sku or 'Siehe Foto'} (Bitte über Bestell-Chat prüfen)."
        )
        return_guide = "Öffnen Sie Ihre Bestellungen (z.B. Amazon -> Verkäufer kontaktieren) und fügen Sie diesen Code ein."
    else:
        neutral_notice = (
            f"Preliminary Check: Suspected [{spare_name or spare_sku or 'Small Part'}] issue · Share code with Seller Support to confirm"
        )
        copy_text = (
            f"[Parts Support Code: {voucher_no}] Model {model_code} | "
            f"Suggested Part: {spare_name or spare_sku or 'See inspection photo'} (Photo verified, avoid whole-unit return)."
        )
        return_guide = (
            "Open your Amazon Orders -> Contact Seller (or your original store order chat) and paste this code — no need to return the whole unit."
            if compliance == "AMAZON_PURE_SUPPORT"
            else "Open your original order chat and paste this code to confirm fast replacement dispatch."
        )

    return VoucherIssueResponse(
        voucher_no=voucher_no,
        voucher_type=req.voucher_type,
        matched_spare_sku=spare_sku,
        matched_spare_name=spare_name,
        proof_image_url=f"/uploads/{rec.raw_image_key}",
        verdict=rec.verdict,  # type: ignore[arg-type]
        neutral_notice=neutral_notice,
        copy_payload_text=copy_text,
        return_channel_guide=return_guide,
        hmac_sig=sig,
        created_at=created_iso,
    )
