"""旧版批次的工作稿与确认边界。只做内存计算，写入和入口激活由商家服务一次提交。"""
from __future__ import annotations

from hashlib import sha256
import json

from app.schemas.guide import ProductUpdateRequest

SHARED_FIELDS = ("spares", "emergency_contact", "service_commitments", "safety_notice_preset", "safety_notice_custom")


def review_digest(pm, merchant, cfg, batch) -> str:
    """本批次和全款共用信息影响确认。其他批次独立编辑、不相关的运营数据不影响本项。"""
    basis = {
        "tenant": pm.merchant_id, "product": pm.id, "code": pm.code, "batch": batch,
        "mode": merchant.cross_border_mode,
        "options": (merchant.deploy_config_json or {}).get("compliance_options"),
        "product_fields": {k: cfg.get(k) for k in (*SHARED_FIELDS, "draft_commercials", "brand_name",
            "product_name", "channel_compliance_profile", "compliance_options", "template_type",
            "unit_return_loss", "loss_confirmed_by")},
    }
    return sha256(json.dumps(basis, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def stage_commercials(cfg: dict, req: ProductUpdateRequest) -> bool:
    """已核准过的批次即使暂时停用，重新启用也不能带入未核准的服务信息。"""
    cfg["unit_return_loss"] = float(req.unit_return_loss)
    cfg["loss_confirmed_by"] = req.loss_confirmed_by.strip() if req.loss_confirmed_by else None
    changes = dict(cfg.get("draft_commercials") or {})
    payload = req.model_dump()
    changes.update({k: payload[k] for k in SHARED_FIELDS if payload.get(k) is not None})
    staged = any(str(b.get("content_confirmed_at") or "").strip() for b in cfg.get("batches") or [])
    if staged:
        cfg["draft_commercials"] = changes
    else:
        cfg.update(changes)
        cfg.pop("draft_commercials", None)
    return staged
