"""样贴核验只证明本入口被访问，实物仍由商家核实。平台复核与厂家登记分开。"""
from datetime import datetime, timezone
import hmac

from sqlalchemy import select, update

from app.core.config import settings
from app.models.db_models import ProductModel, ReleaseCheck

INSPECTION = "sticker_inspection"
REASONS = {"entry": "机身码与入口不一致", "layout": "版式与样贴不符", "version": "版本或批次需重验"}


async def lock_product(db, product_id, merchant_id=None):
    """样贴、平台复核与批印共用同一产品行锁，覆盖 SQLite 与 PG。"""
    stmt = update(ProductModel).where(ProductModel.id == product_id)
    if merchant_id is not None:
        stmt = stmt.where(ProductModel.merchant_id == merchant_id)
    await db.execute(stmt.values(code=ProductModel.code).execution_options(synchronize_session=False))


async def history_by_scope(db, model, pub, *, entry=None, batch=None):
    stmt = select(ReleaseCheck).where(
        ReleaseCheck.merchant_id == model.merchant_id, ReleaseCheck.product_id == model.id,
        ReleaseCheck.snapshot_id == pub.snapshot_id, ReleaseCheck.executor_kind.in_(("sample_sticker", INSPECTION)),
        ReleaseCheck.case_key.like("sticker:%"),
    ).order_by(ReleaseCheck.checked_at.desc(), ReleaseCheck.check_id.desc())
    rows = await db.scalars(stmt)
    grouped = {}
    for row in rows:
        obs = row.observed or {}
        if (not row.case_key.startswith("sticker:") or obs.get("basis") != "entry_scan_v2"
                or obs.get("publication_id") != pub.event_id):
            continue
        scope = obs.get("entry_code"), obs.get("batch_code")
        if (entry is None or entry == scope[0]) and (batch is None or batch == scope[1]):
            grouped.setdefault(scope, []).append(row)
    return grouped


async def records(db, state, batch):
    entry = state.entry.token_key
    history = await history_by_scope(db, state.model, state.publication, entry=entry, batch=batch)
    return history.get((entry, batch), [])


def receipt(row):
    if not row or row.executor_kind != "sample_sticker" or row.result != "blocked":
        return ""
    age = datetime.now(timezone.utc) - row.checked_at.replace(tzinfo=timezone.utc)
    if not 0 <= age.total_seconds() <= 600:
        return ""
    return hmac.digest(settings.app_secret.encode(), ("sample:" + row.check_id + row.case_key).encode(), "sha256").hex()[:10].upper()


def status(history):
    """一个入口一个批次只采信最近的商家登记。退回后须重新开始，换版式也不能跳过复核。"""
    scan = next((x for x in history if x.executor_kind == "sample_sticker"), None)
    review = next((x for x in history if x.executor_kind == INSPECTION), None)
    report = scan.result if scan else "missing"
    if report == "blocked":
        report = "waiting" if receipt(scan) else "expired"
    phase = ""
    if review and review.result == "blocked":
        if not scan or scan.observed.get("review_ref") != review.check_id:
            report = "missing"
        phase = "ready" if report == "pass" else "flagged"
    elif review and scan and review.reused_check_id == scan.check_id and scan.result == "pass":
        phase = "closed"
    return {
        "review": phase, "reason": REASONS.get(review.observed.get("reason"), "") if review and phase else "",
        "review_ref": review.check_id if phase in ("ready", "flagged") else None,
        "status": report, "case": scan.case_key if scan else "",
        "size": scan.observed.get("size") if scan else None,
        "lang": scan.observed.get("lang") if scan else None,
        "printable": report == "pass" and phase in ("", "closed"),
    }
