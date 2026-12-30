from __future__ import annotations

import re
import unicodedata
from urllib.parse import quote
from xml.sax.saxutils import escape

import qrcode
from fastapi import HTTPException

from app.core.config import settings
from app.models.db_models import Merchant, ProductModel
from app.services.public_copy import outside_contact, promises_free

AMAZON_FORBIDDEN_WORDS = re.compile(
    r"(好评|五星|返现|红包|礼品卡|淘宝|天猫|京东|拼多多|coupon|cashback|gift\s*card|5[\s-]*star|review|free\s*gift)",
    re.I,
)


def sticker_issue(value: object, restricted: bool, *, identifier=False) -> str:
    if not isinstance(value, str) or len(value) > 120:
        return "请填写不超过 120 字的贴纸文字"
    text = unicodedata.normalize("NFKC", value)
    # 永久纸贴无法随临时政策撤回，也不能保证某个批次的所有买家都符合条件。
    if promises_free(text) or re.search(r"免退|无需退|no\s*return|required\s*no\s*return|ohne\s*rück", text, re.I):
        return "贴纸不能承诺免费、包邮或免退，请改为引导买家查看指南或联系店铺核实"
    if restricted:
        if AMAZON_FORBIDDEN_WORDS.search(text):
            return "平台渠道禁止在贴纸中使用好评、返现或礼品卡等诱导文字"
        # 工厂编码中可能有长数字序列。只对白名单格式的实际机型或批次豁免手机号匹配。
        if identifier and re.fullmatch(r"[A-Za-z0-9_/-]+", text):
            text = re.sub(r"[0-9-]{7,}", "#", text)
        if outside_contact(text):
            return "此渠道只提供站内支持，请移除贴纸中的链接和站外联系信息"
    return ""


def _wrap_by_display_width(text: str, max_units: int, max_lines: int) -> list[str]:
    lines: list[str] = []
    cur = ""
    cur_units = 0
    for ch in text.strip():
        w = 2 if ord(ch) > 127 else 1
        if cur_units + w > max_units and cur:
            lines.append(cur)
            cur = ch
            cur_units = w
            if len(lines) == max_lines:
                return lines
        else:
            cur += ch
            cur_units += w
    if cur and len(lines) < max_lines:
        lines.append(cur)
    return lines


def _qr_svg_path(url: str) -> tuple[str, int]:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_Q,
        box_size=1,
        border=1,
    )
    qr.add_data(url)
    qr.make(fit=True)
    matrix = qr.get_matrix()
    size = len(matrix)
    rects = "".join(
        f'<rect x="{c_idx}" y="{r_idx}" width="1" height="1" fill="#0F172A"/>'
        for r_idx, row in enumerate(matrix)
        for c_idx, cell in enumerate(row)
        if cell
    )
    return rects, size


def build_sticker_entry_url(
    short_code: str,
    *,
    base_url: str | None = None,
    batch_code: str | None = None,
    show_batch: bool = True,
) -> str:
    """Build physical sticker QR URL pointing strictly at the 302 short-entry domain."""
    entry_base = (base_url or settings.entry_short_base_url).rstrip("/")
    scan_url = f"{entry_base}/{quote(short_code.strip(), safe='')}"
    if show_batch and batch_code and batch_code.strip():
        scan_url = f"{scan_url}?batch={quote(batch_code.strip(), safe='')}"
    return scan_url


def _xml_escape(text: str) -> str:
    return escape(text, {'"': "&quot;", "'": "&apos;"})


def render_sticker_svg_from_data(
    *,
    short_code: str,
    model_code: str,
    region_profile: str,
    compliance: str,
    sticker_cfg: dict,
    size_preset: str = "50x30",
    lang: str | None = None,
    base_url: str | None = None,
    batch_code: str | None = None,
    tagline: str | None = None,
    show_batch: bool = True,
) -> str:
    target_lang: str = lang or ("en" if region_profile == "global" else "zh")
    title_map = sticker_cfg.get("title") if isinstance(sticker_cfg.get("title"), dict) else {}
    default_title = title_map.get(target_lang) or title_map.get("en") or title_map.get("zh") or "Setup & Support"
    hook_title = tagline.strip() if (tagline and tagline.strip()) else default_title

    if show_batch and batch_code:
        anti_mix_tag = f"{model_code} · {batch_code}"
    elif not show_batch:
        raw_tag = str(sticker_cfg.get("anti_mix_tag") or "").strip()
        anti_mix_tag = raw_tag if raw_tag else model_code
    else:
        anti_mix_tag = sticker_cfg.get("anti_mix_tag") or f"{model_code} · SINGLE FLAT LABEL"

    restricted = compliance == "AMAZON_PURE_SUPPORT"
    issue = sticker_issue(hook_title, restricted)
    if issue and tagline and tagline.strip():
        raise HTTPException(422, issue)
    if issue:
        hook_title = "扫码查看官方产品使用指南" if target_lang == "zh" else "Scan for product guide"
    if show_batch and batch_code:
        if any(sticker_issue(v, restricted, identifier=True) for v in (model_code, batch_code)):
            raise HTTPException(422, "当前型号或批次含不适宜印刷的文字，请先核对")
    elif sticker_issue(anti_mix_tag, restricted):
        anti_mix_tag = model_code if not sticker_issue(model_code, restricted, identifier=True) else "SINGLE FLAT LABEL"

    scan_url = build_sticker_entry_url(
        short_code,
        base_url=base_url,
        batch_code=batch_code,
        show_batch=show_batch,
    )
    qr_rects, qr_modules = _qr_svg_path(scan_url)

    w_mm, h_mm = (60, 40) if size_preset == "60x40" else (50, 30)
    vw, vh = w_mm * 10, h_mm * 10
    qr_box = vh - 104
    qr_scale = qr_box / qr_modules

    text_x = 22 + qr_box + 16
    headline_lines = _wrap_by_display_width(hook_title, max_units=20 if w_mm == 50 else 22, max_lines=3)
    headline_font = 20 if w_mm == 50 else 25
    line_step = 28 if w_mm == 50 else 34

    sub_raw = (
        "贴于控制面板旁永久平面(禁贴撕膜)"
        if target_lang == "zh"
        else "Stick on permanent flat panel"
    )
    sub_lines = _wrap_by_display_width(sub_raw, max_units=26 if w_mm == 50 else 30, max_lines=2)
    sub_font = 14 if w_mm == 50 else 17

    headline_svg = "".join(
        f'<text x="{text_x}" y="{54 + i * line_step}" font-family="Microsoft YaHei, Arial, sans-serif" '
        f'font-size="{headline_font}" font-weight="bold" fill="{"#0F172A" if i == 0 else "#1D4ED8"}">{_xml_escape(line)}</text>'
        for i, line in enumerate(headline_lines)
    )
    sub_base_y = vh - 114 if len(sub_lines) > 1 else vh - 96
    sub_svg = "".join(
        f'<text x="{text_x}" y="{sub_base_y + i * (sub_font + 6)}" font-family="Microsoft YaHei, Arial, sans-serif" '
        f'font-size="{sub_font}" fill="#475569">{_xml_escape(line)}</text>'
        for i, line in enumerate(sub_lines)
    )

    escaped_scan_attr = _xml_escape(scan_url)
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm}mm" height="{h_mm}mm" viewBox="0 0 {vw} {vh}" data-scan-url="{escaped_scan_attr}">
  <rect x="4" y="4" width="{vw - 8}" height="{vh - 8}" rx="20" ry="20" fill="#FFFFFF" stroke="#0F172A" stroke-width="4"/>
  <g transform="translate(20, 20) scale({qr_scale:.4f})">
    {qr_rects}
  </g>
  {headline_svg}
  {sub_svg}
  <rect x="4" y="{vh - 64}" width="{vw - 8}" height="60" rx="12" fill="#0F172A"/>
  <text x="{vw / 2}" y="{vh - 25}" text-anchor="middle" font-family="Microsoft YaHei, Arial, sans-serif" font-size="{22 if w_mm == 50 else 26}" font-weight="bold" fill="#FFFFFF">{_xml_escape(anti_mix_tag)}</text>
</svg>'''


def render_model_sticker_svg(
    model: ProductModel,
    merchant: Merchant,
    *,
    base_url: str | None = None,
    entry_code: str | None = None,
    channel: str | None = None,
    batch_code: str | None = None,
    size_preset: str = "50x30",
    lang: str | None = None,
    tagline: str | None = None,
    show_batch: bool = True,
) -> str:
    cfg = model.config_json or {}
    restricted = merchant.cross_border_mode or "AMAZON_PURE_SUPPORT" in (
        channel, cfg.get("channel_compliance_profile"), (merchant.deploy_config_json or {}).get("channel_ceiling")
    )
    compliance = "AMAZON_PURE_SUPPORT" if restricted else "STANDARD_DIRECT"
    region_profile = "global" if (merchant.cross_border_mode or compliance == "AMAZON_PURE_SUPPORT") else cfg.get("region_profile", "cn")
    return render_sticker_svg_from_data(
        short_code=entry_code or str(cfg.get("short_code") or model.id),
        model_code=model.code,
        region_profile=region_profile,
        compliance=compliance,
        sticker_cfg=cfg.get("sticker_config") or {},
        size_preset=size_preset,
        lang=lang,
        base_url=base_url,
        batch_code=batch_code,
        tagline=tagline,
        show_batch=show_batch,
    )
