"""独立于指南事实的联络方式。所有公开读取都重新检查历史值。"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from typing import Any

from fastapi import HTTPException


# 自由文字不能成为绕开技术、售后核准和签发的第二条发布渠道。
_LABELS = {
    "官方客服", "技术专线", "官方售后技术支持", "官方支持", "官方售后支持", "售后服务热线", "客服中心",
    "Official Support", "Technical Support", "Customer Service", "After-Sales Support",
}
_NOTES = {
    "官方支持", "官方售后支持", "请在原订单内咨询", "请提供产品型号，方便客服核对", "非服务时段可在原订单留言",
    "Official support", "Official after-sales support",
    "Please contact us via your original order",
    "Please provide your product model for faster verification",
    "Leave a message on your original order outside service hours",
}
_PHONE = re.compile(r"\+?[0-9(][0-9 ()-]{4,36}[0-9]")
_EMAIL = re.compile(r"[A-Za-z0-9_+%.-]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9-]{1,63})*\.[A-Za-z]{2,24}")
_TIME = r"(?:[01]?[0-9]|2[0-3]):[0-5][0-9]"
_RANGE = rf"{_TIME} *(?:[-~–—至]|to) *(?:{_TIME}|24:00)"
_DAYS = (
    r"(?:(?:周|星期)[一二三四五六日天](?: *(?:至|到|[-~–—]) *(?:周|星期)?[一二三四五六日天])?"
    r"|每日|每天|工作日|周末|节假日"
    r"|Daily|Everyday|Weekdays|Weekends|Mon(?:day)? *(?:-|–|—|to) *Fri(?:day)?"
    r"|Mon(?:day)? *(?:-|–|—|to) *Sun(?:day)?|Sat(?:urday)? *(?:-|–|—|to) *Sun(?:day)?)"
)
_HOURS = re.compile(rf"(?:全天|24小时|7[×x*]24小时|24/7|(?:{_DAYS} *)?{_RANGE}(?: *[,、;] *(?:{_DAYS} *)?{_RANGE}){{0,3}})", re.I)
_HINTS = {
    "label": "请选择标准客服称谓",
    "phone": "请只填写服务电话，含 6 至 20 位数字",
    "email": "请填写有效服务邮箱",
    "service_hours": "服务时间只填时段，例如工作日 9:00-18:00",
    "note": "请从联络提示中选择。产品操作、费用和补件条件请另行核准发布",
}


def _valid(key: str, value: str) -> bool:
    if key == "phone":
        return bool(_PHONE.fullmatch(value)) and 6 <= sum(c.isdigit() for c in value) <= 20
    if key == "email":
        return len(value) <= 120 and ".." not in value and not value.startswith(".") and bool(_EMAIL.fullmatch(value))
    if key == "service_hours":
        return len(value) <= 80 and bool(_HOURS.fullmatch(value))
    return value in (_NOTES if key == "note" else _LABELS)


def safe_contact(raw: Any, channel: str, *, writing: bool = False) -> dict[str, str]:
    """写入说明具体错误，存量异常字段逐项隐藏，不让不合规旧值导致整款不可查询。"""
    result = {}
    if not isinstance(raw, dict):
        return result
    for key, hint in _HINTS.items():
        if not isinstance(raw.get(key), str):
            continue
        value = raw[key].strip()
        if not value:
            continue
        if channel != "STANDARD_DIRECT":
            if writing:
                raise HTTPException(422, "仅限亚马逊原订单消息，不能单独填写联系方式")
            continue
        if key in {"service_hours", "phone"}:
            value = unicodedata.normalize("NFKC", value)
        if key == "note":
            value = value.rstrip("。")
        if _valid(key, value):
            result[key] = value
        elif writing:
            raise HTTPException(422, hint)
    return result


def contact_info(config: dict, channel: str) -> dict:
    """版本只绑定实际联络记录和渠道，避免无关私稿更新导致误冲突。"""
    raw = config.get("emergency_contact") or {}
    basis = json.dumps([raw, channel], sort_keys=True, ensure_ascii=False).encode()
    return {
        "contact_version": hashlib.sha256(basis).hexdigest(),
        "live_contact": safe_contact(raw, channel),
    }
