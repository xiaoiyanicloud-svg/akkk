from __future__ import annotations

import re
from xml.sax.saxutils import escape

from fastapi import HTTPException
import qrcode
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.db_models import Product, QrChannel, Tenant
from app.schemas.guide import ChannelComplianceProfile, LangCode

AMAZON_FORBIDDEN_WORDS = re.compile(
    r"(好评|五星|返现|红包|礼品卡|coupon|cashback|gift\s*card|5[\s-]*star|review|free\s*gift)",
    re.I,
)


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


def render_sticker_svg_from_data(
    *,
    short_code: str,
    model_code: str,
    region_profile: str,
    compliance: ChannelComplianceProfile,
    sticker_cfg: dict,
    size_preset: str = "50x30",
    lang: LangCode | None = None,
) -> str:
    target_lang: str = lang or ("en" if region_profile == "global" else "zh")
    title_map = sticker_cfg.get("title", {})
    hook_title = title_map.get(target_lang) or title_map.get("en") or title_map.get("zh") or "Setup & Support"
    anti_mix_tag = sticker_cfg.get("anti_mix_tag") or f"{model_code} · SINGLE FLAT LABEL"

    if compliance == "AMAZON_PURE_SUPPORT" and AMAZON_FORBIDDEN_WORDS.search(hook_title):
        hook_title = "Setup Help / Error Fix / Replacement Parts"

    base = settings.entry_short_base_url.rstrip("/")
    scan_url = f"{base}/{short_code}"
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
        f'font-size="{headline_font}" font-weight="bold" fill="{"#0F172A" if i == 0 else "#1D4ED8"}">{escape(line)}</text>'
        for i, line in enumerate(headline_lines)
    )
    sub_base_y = vh - 114 if len(sub_lines) > 1 else vh - 96
    sub_svg = "".join(
        f'<text x="{text_x}" y="{sub_base_y + i * (sub_font + 6)}" font-family="Microsoft YaHei, Arial, sans-serif" '
        f'font-size="{sub_font}" fill="#475569">{escape(line)}</text>'
        for i, line in enumerate(sub_lines)
    )

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm}mm" height="{h_mm}mm" viewBox="0 0 {vw} {vh}">
  <rect x="4" y="4" width="{vw - 8}" height="{vh - 8}" rx="20" ry="20" fill="#FFFFFF" stroke="#0F172A" stroke-width="4"/>
  <g transform="translate(20, 20) scale({qr_scale:.4f})">
    {qr_rects}
  </g>
  {headline_svg}
  {sub_svg}
  <rect x="4" y="{vh - 64}" width="{vw - 8}" height="60" rx="12" fill="#0F172A"/>
  <text x="{vw / 2}" y="{vh - 25}" text-anchor="middle" font-family="Microsoft YaHei, Arial, sans-serif" font-size="{22 if w_mm == 50 else 26}" font-weight="bold" fill="#FFFFFF">{escape(anti_mix_tag)}</text>
</svg>'''


async def generate_sticker_svg_db(
    db: AsyncSession,
    *,
    short_code: str,
    size_preset: str = "50x30",
    lang: LangCode | None = None,
    compliance_override: ChannelComplianceProfile | None = None,
) -> str:
    ch_res = await db.execute(select(QrChannel).where(QrChannel.short_code == short_code))
    channel = ch_res.scalar_one_or_none()
    if not channel:
        raise HTTPException(status_code=404, detail="QR channel not found")

    p_res = await db.execute(select(Product).where(Product.id == channel.product_id))
    product = p_res.scalar_one()
    t_res = await db.execute(select(Tenant).where(Tenant.id == channel.tenant_id))
    tenant = t_res.scalar_one()

    compliance: ChannelComplianceProfile = compliance_override or channel.channel_compliance_profile  # type: ignore[assignment]
    return render_sticker_svg_from_data(
        short_code=channel.short_code,
        model_code=product.model_code,
        region_profile=tenant.region_profile,
        compliance=compliance,
        sticker_cfg=channel.sticker_config_json or {},
        size_preset=size_preset,
        lang=lang,
    )
