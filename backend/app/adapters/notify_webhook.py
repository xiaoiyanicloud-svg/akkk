from __future__ import annotations

import ipaddress
import socket
from typing import Any
from urllib.parse import urlparse
import httpx


_BLOCKED_HOSTNAMES = {"localhost", "metadata.google.internal", "169.254.169.254", "100.100.100.200"}
_CGNAT_NET = ipaddress.ip_network("100.64.0.0/10")


def _is_forbidden_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped:
        ip_obj = ip_obj.ipv4_mapped
    if (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    ):
        return True
    if isinstance(ip_obj, ipaddress.IPv4Address) and ip_obj in _CGNAT_NET:
        return True
    return False


def _detect_webhook_platform(cleaned_url: str, platform: str) -> str:
    if platform == "feishu" or "feishu.cn" in cleaned_url or "larksuite.com" in cleaned_url:
        return "feishu"
    return "wecom"


def _validate_webhook_url(webhook_url: str | None, platform: str) -> tuple[str | None, dict[str, Any] | None]:
    cleaned_url = (webhook_url or "").strip()
    if not cleaned_url or not cleaned_url.startswith(("http://", "https://")):
        return None, {
            "ok": False,
            "platform": platform,
            "http_status": None,
            "provider_code": "INVALID_URL",
            "provider_message": "Webhook URL 不能为空且必须以 http:// 或 https:// 开头",
            "raw_response": "",
        }
    parsed = urlparse(cleaned_url)
    host = (parsed.hostname or "").strip().lower()
    if not host or host in _BLOCKED_HOSTNAMES or host.endswith(".local") or host.endswith(".internal"):
        return None, {
            "ok": False,
            "platform": platform,
            "http_status": None,
            "provider_code": "SSRF_BLOCKED",
            "provider_message": "禁止向内网、回环或云元数据地址发送 Webhook",
            "raw_response": "",
        }
    try:
        ip_literal = ipaddress.ip_address(host)
        if _is_forbidden_ip(ip_literal):
            return None, {
                "ok": False,
                "platform": platform,
                "http_status": None,
                "provider_code": "SSRF_BLOCKED",
                "provider_message": "禁止向内网、回环或云元数据 IP 发送 Webhook",
                "raw_response": "",
            }
    except ValueError:
        try:
            infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
            for info in infos:
                addr_str = info[4][0].split("%")[0]
                if _is_forbidden_ip(ipaddress.ip_address(addr_str)):
                    return None, {
                        "ok": False,
                        "platform": platform,
                        "http_status": None,
                        "provider_code": "SSRF_BLOCKED",
                        "provider_message": "目标域名解析至内网或保留地址，已拒绝发送",
                        "raw_response": "",
                    }
        except OSError:
            pass
    return cleaned_url, None


async def _post_webhook_payload(
    cleaned_url: str,
    detected_platform: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    try:
        async with httpx.AsyncClient(timeout=6.0, follow_redirects=False) as client:
            resp = await client.post(cleaned_url, json=payload)
    except Exception as exc:
        return {
            "ok": False,
            "platform": detected_platform,
            "http_status": None,
            "provider_code": type(exc).__name__,
            "provider_message": f"网络请求失败：{exc}",
            "raw_response": "",
        }

    raw_text = resp.text[:400]
    if resp.status_code < 200 or resp.status_code >= 300:
        return {
            "ok": False,
            "platform": detected_platform,
            "http_status": resp.status_code,
            "provider_code": resp.status_code,
            "provider_message": f"HTTP {resp.status_code}：{raw_text or resp.reason_phrase}",
            "raw_response": raw_text,
        }

    try:
        body = resp.json()
    except Exception:
        return {
            "ok": True,
            "platform": detected_platform,
            "http_status": resp.status_code,
            "provider_code": 0,
            "provider_message": f"HTTP {resp.status_code} 推送已送达",
            "raw_response": raw_text,
        }

    if isinstance(body, dict):
        if "errcode" in body:
            code = body.get("errcode")
            msg = str(body.get("errmsg") or "")
            if code != 0:
                return {
                    "ok": False,
                    "platform": detected_platform,
                    "http_status": resp.status_code,
                    "provider_code": code,
                    "provider_message": f"企微返回错误 ({code})：{msg}",
                    "raw_response": raw_text,
                }
            return {
                "ok": True,
                "platform": detected_platform,
                "http_status": resp.status_code,
                "provider_code": 0,
                "provider_message": f"企微接收成功 ({msg or 'ok'})",
                "raw_response": raw_text,
            }

        if "code" in body or "StatusCode" in body:
            code = body.get("code", body.get("StatusCode"))
            msg = str(body.get("msg") or body.get("StatusMessage") or "")
            if code != 0:
                return {
                    "ok": False,
                    "platform": detected_platform,
                    "http_status": resp.status_code,
                    "provider_code": code,
                    "provider_message": f"飞书返回错误 ({code})：{msg}",
                    "raw_response": raw_text,
                }
            return {
                "ok": True,
                "platform": detected_platform,
                "http_status": resp.status_code,
                "provider_code": 0,
                "provider_message": f"飞书接收成功 ({msg or 'success'})",
                "raw_response": raw_text,
            }

    return {
        "ok": True,
        "platform": detected_platform,
        "http_status": resp.status_code,
        "provider_code": 0,
        "provider_message": "推送已送达",
        "raw_response": raw_text,
    }


async def send_webhook_notification(
    webhook_url: str | None,
    *,
    platform: str = "wecom",
    title: str,
    model_code: str,
    voucher_no: str,
    part_or_reason: str,
    verify_url: str,
    extra_note: str = "",
) -> dict[str, Any]:
    """Send a real WeCom or Feishu bot card message and return exact HTTP / provider status."""
    cleaned_url, err = _validate_webhook_url(webhook_url, platform)
    if err or not cleaned_url:
        return err  # type: ignore[return-value]

    detected_platform = _detect_webhook_platform(cleaned_url, platform)

    if detected_platform == "feishu":
        md_lines = [
            f"**机型**：{model_code}",
            f"**核销短码**：`{voucher_no}`",
            f"**申请/故障详情**：{part_or_reason}",
        ]
        if extra_note:
            md_lines.append(f"**补充说明**：{extra_note}")
        md_lines.append(f"[点击打开工作台/核销入口]({verify_url})")
        payload: dict[str, Any] = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": title},
                    "template": "blue",
                },
                "elements": [
                    {"tag": "markdown", "content": "\n".join(md_lines)},
                ],
            },
        }
    else:
        note_line = f"\n> 补充：{extra_note}" if extra_note else ""
        content = (
            f"### {title}\n"
            f"> 机型：<font color=\"info\">{model_code}</font>\n"
            f"> 核销短码：**{voucher_no}**\n"
            f"> 申请/故障：**{part_or_reason}**{note_line}\n"
            f"> [点击查看/核销处理]({verify_url})"
        )
        payload = {"msgtype": "markdown", "markdown": {"content": content}}

    return await _post_webhook_payload(cleaned_url, detected_platform, payload)


async def send_markdown_webhook(
    webhook_url: str | None,
    *,
    platform: str = "wecom",
    title: str,
    markdown_body: str,
    action_url: str,
    action_label: str = "打开省钱看板",
) -> dict[str, Any]:
    """Send a rich markdown weekly boss report to WeCom or Feishu."""
    cleaned_url, err = _validate_webhook_url(webhook_url, platform)
    if err or not cleaned_url:
        return err  # type: ignore[return-value]

    detected_platform = _detect_webhook_platform(cleaned_url, platform)
    if detected_platform == "feishu":
        payload: dict[str, Any] = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": title},
                    "template": "blue",
                },
                "elements": [
                    {"tag": "markdown", "content": f"{markdown_body}\n\n[{action_label}]({action_url})"},
                ],
            },
        }
    else:
        payload = {
            "msgtype": "markdown",
            "markdown": {
                "content": f"### {title}\n{markdown_body}\n> [{action_label}]({action_url})",
            },
        }

    return await _post_webhook_payload(cleaned_url, detected_platform, payload)


async def push_voucher_webhook(
    webhook_url: str | None,
    *,
    voucher_no: str,
    model_code: str,
    spare_name: str,
    dup_claim_count: int = 0,
    magic_url: str,
    platform: str = "wecom",
) -> dict[str, Any]:
    dup_note = f"该设备30天内已有 {dup_claim_count} 次申领记录" if dup_claim_count > 0 else ""
    return await send_webhook_notification(
        webhook_url,
        platform=platform,
        title="新补发核销单提醒",
        model_code=model_code,
        voucher_no=voucher_no,
        part_or_reason=spare_name,
        verify_url=magic_url,
        extra_note=dup_note,
    )
