from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import SEEDS_DIR
from app.core.security import hash_password
from app.models.db_models import Merchant, MerchantUser, ProductModel


async def upsert_merchant_seed(db: AsyncSession, payload: dict[str, Any]) -> dict[str, Any]:
    """Idempotently create or update a merchant, its users, and its product models from a JSON dict."""
    m_data = payload["merchant"]
    merchant_id = str(m_data["id"]).strip()

    m_res = await db.execute(select(Merchant).where(Merchant.id == merchant_id))
    merchant = m_res.scalar_one_or_none()
    if merchant is None:
        merchant = Merchant(
            id=merchant_id,
            name=str(m_data["name"]).strip(),
            unit_save_cost=float(m_data.get("unit_save_cost", 300.0)),
            currency=str(m_data.get("currency", "CNY")).strip(),
            cross_border_mode=bool(m_data.get("cross_border_mode", False)),
        )
        db.add(merchant)
    else:
        merchant.name = str(m_data["name"]).strip()
        merchant.unit_save_cost = float(m_data.get("unit_save_cost", merchant.unit_save_cost))
        merchant.currency = str(m_data.get("currency", merchant.currency)).strip()
        merchant.cross_border_mode = bool(m_data.get("cross_border_mode", merchant.cross_border_mode))

    users_summary: list[dict[str, str]] = []
    for u_data in payload.get("users", []):
        username = str(u_data["username"]).strip()
        role = str(u_data.get("role", "cs")).strip()
        if role not in ("owner", "cs"):
            raise ValueError(f"Unsupported user role '{role}' for user '{username}'")

        u_res = await db.execute(select(MerchantUser).where(MerchantUser.username == username))
        user = u_res.scalar_one_or_none()
        raw_pw = u_data.get("password")
        pw_hash = str(u_data["password_hash"]) if u_data.get("password_hash") else hash_password(str(raw_pw or "akkk2026"))

        if user is None:
            user = MerchantUser(
                id=str(u_data.get("id") or f"usr_{uuid.uuid4().hex[:12]}"),
                merchant_id=merchant_id,
                username=username,
                password_hash=pw_hash,
                role=role,
            )
            db.add(user)
        else:
            user.merchant_id = merchant_id
            user.role = role
            if raw_pw or u_data.get("password_hash"):
                user.password_hash = pw_hash
        users_summary.append({"username": username, "role": role})

    models_summary: list[dict[str, str]] = []
    for p_data in payload.get("models", []):
        model_id = str(p_data["id"]).strip()
        model_code = str(p_data["code"]).strip()
        config_json = dict(p_data["config_json"])
        default_confirmed_at = config_json.get("content_confirmed_at") or "2026-12-15T00:00:00Z"
        config_json["content_confirmed_at"] = default_confirmed_at
        for b in config_json.get("batches", []):
            if "is_active" not in b:
                b["is_active"] = True
            if not b.get("content_confirmed_at"):
                b["content_confirmed_at"] = default_confirmed_at
            if not b.get("content_confirmed_by"):
                b["content_confirmed_by"] = "seed-init"

        pm_res = await db.execute(select(ProductModel).where(ProductModel.id == model_id))
        pm = pm_res.scalar_one_or_none()
        if pm is None:
            pm = ProductModel(
                id=model_id,
                merchant_id=merchant_id,
                code=model_code,
                config_json=config_json,
            )
            db.add(pm)
        else:
            pm.merchant_id = merchant_id
            pm.code = model_code
            pm.config_json = config_json
        models_summary.append({"id": model_id, "code": model_code})

    await db.commit()
    return {
        "merchant_id": merchant_id,
        "merchant_name": merchant.name,
        "users": users_summary,
        "models": models_summary,
    }


async def seed_default_merchants_if_empty(db: AsyncSession, seeds_dir: Path | None = None) -> list[dict[str, Any]]:
    existing = await db.execute(select(Merchant.id).limit(1))
    if existing.scalar_one_or_none() is not None:
        return []

    target_dir = seeds_dir or SEEDS_DIR
    if not target_dir.exists():
        return []

    results: list[dict[str, Any]] = []
    for json_path in sorted(target_dir.glob("*.json")):
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        results.append(await upsert_merchant_seed(db, payload))
    return results
