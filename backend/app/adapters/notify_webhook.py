from __future__ import annotations

import httpx


async def push_voucher_webhook(
    webhook_url: str | None,
    *,
    voucher_no: str,
    model_code: str,
    spare_name: str,
    dup_claim_count: int,
    magic_url: str,
) -> None:
    """Fire-and-forget WeCom / Feishu bot notification if configured on tenant."""
    if not webhook_url or not webhook_url.startswith("http"):
        return
    dup_warn = f"\n⚠️ 提醒：该设备30天内已有 {dup_claim_count} 次申领记录" if dup_claim_count > 0 else ""
    text = (
        f"📦 新补发凭证【{voucher_no}】\n"
        f"型号：{model_code}\n"
        f"建议配件：{spare_name}{dup_warn}\n"
        f"手机免登核销：{magic_url}"
    )
    payload = {"msgtype": "text", "text": {"content": text}}
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            await client.post(webhook_url, json=payload)
    except Exception:
        return
