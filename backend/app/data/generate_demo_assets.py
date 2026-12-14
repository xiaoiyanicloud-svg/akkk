from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from app.core.config import GENERATED_CDN_DIR


def _load_font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    for candidate in (
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ):
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _save_webp(img: Image.Image, filename: str) -> None:
    out = GENERATED_CDN_DIR / filename
    img.convert("RGB").save(out, format="WEBP", quality=90)


def _blueprint_canvas(w: int = 800, h: int = 480) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (w, h), "#111318")
    d = ImageDraw.Draw(img)
    for x in range(0, w, 24):
        d.line((x, 0, x, h), fill="#1B1F27", width=1)
    for y in range(0, h, 24):
        d.line((0, y, w, y), fill="#1B1F27", width=1)
    # Corner registration ticks
    d.line((18, 18, 38, 18), fill="#52525B", width=2)
    d.line((18, 18, 18, 38), fill="#52525B", width=2)
    d.line((w - 38, h - 18, w - 18, h - 18), fill="#52525B", width=2)
    d.line((w - 18, h - 38, w - 18, h - 18), fill="#52525B", width=2)
    return img, d


def ensure_demo_assets() -> None:
    """Generate clean dark architectural CAD & studio macro reference photos."""
    f_lg = _load_font(22)
    f_md = _load_font(17)
    f_sm = _load_font(14)

    # 1. RO-600G Step 1: Cold Pipe + Brass Tee + CW PTFE schematic
    img, d = _blueprint_canvas(800, 480)
    d.text((34, 28), "RO-600G / ASSY-01 · 3-WAY BRASS VALVE", fill="#A1A1AA", font=f_sm)
    d.rounded_rectangle((96, 172, 236, 308), radius=8, fill="#52525B", outline="#A1A1AA", width=2)
    d.text((120, 230), "COLD PIPE", fill="#F4F4F5", font=f_sm)
    d.rounded_rectangle((236, 194, 484, 286), radius=8, fill="#D97706", outline="#FBBF24", width=2)
    for offset in range(290, 354, 14):
        d.line((offset, 192, offset + 12, 288), fill="#F8FAFC", width=4)
    d.rounded_rectangle((336, 128, 380, 194), radius=6, fill="#2563EB", outline="#60A5FA", width=2)
    d.rounded_rectangle((484, 214, 704, 266), radius=6, fill="#E2E8F0", outline="#94A3B8", width=2)
    d.text((540, 231), "3/8 PE TUBE", fill="#18181B", font=f_sm)
    d.ellipse((280, 178, 376, 298), outline="#F59E0B", width=3)
    d.text((34, 424), "CALLOUT 01 · WRAP PTFE 12-15 TURNS CLOCKWISE BEFORE TIGHTENING", fill="#FBBF24", font=f_sm)
    _save_webp(img, "ro_s1_diagram.webp")

    # 2. RO-600G Step 2: Quick clip PASS vs FAIL macro
    for is_pass in (True, False):
        im, dr = _blueprint_canvas(600, 420)
        accent = "#10B981" if is_pass else "#EF4444"
        tag = "PASS · C-CLIP LOCKED / ZERO GAP" if is_pass else "FAIL · TUBE GAP EXPOSED"
        dr.text((28, 24), tag, fill=accent, font=f_md)
        # Collet body
        dr.rounded_rectangle((56, 140, 250, 284), radius=10, fill="#3F3F46", outline="#A1A1AA", width=2)
        dr.rounded_rectangle((250, 152, 274, 272), radius=3, fill="#E4E4E7")
        tube_x0 = 274 if is_pass else 326
        dr.rounded_rectangle((tube_x0, 176, 548, 248), radius=6, fill="#E2E8F0", outline="#94A3B8", width=2)
        if is_pass:
            dr.rounded_rectangle((264, 144, 282, 280), radius=4, fill="#2563EB", outline="#60A5FA", width=2)
            dr.ellipse((218, 124, 326, 300), outline="#10B981", width=4)
            dr.text((28, 372), "BLUE C-CLIP SEATED BEHIND COLLAR · NO EXPOSURE", fill="#A7F3D0", font=f_sm)
        else:
            dr.line((278, 166, 318, 258), fill="#EF4444", width=5)
            dr.line((318, 166, 278, 258), fill="#EF4444", width=5)
            dr.ellipse((240, 134, 348, 290), outline="#EF4444", width=4)
            dr.text((28, 372), "5MM SHOULDER GAP · CLIP MISSING -> HIGH PRESSURE LEAK", fill="#FCA5A5", font=f_sm)
        _save_webp(im, "ro_s2_pass.webp" if is_pass else "ro_s2_fail.webp")

    # 3. RO-600G Diagram Series + Batch Icons
    for name, code, desc in (
        ("ro_s2_diagram.webp", "RO-600G / ASSY-02", "PUSH 18MM PAST O-RING + LOCK BLUE C-CLIP"),
        ("ro_s3_diagram.webp", "RO-600G / ASSY-03", "OPEN TANK VALVE + FLUSH 3 MINS UNTIL CLEAR"),
        ("ro_ops_filter.webp", "RO-600G / CARE-01", "TWIST FILTER 90 DEG + HOLD RESET 3 SEC"),
        ("ro_batch_clip.webp", "BATCH RO-2026-CLIP", "WHITE PUSH-FIT COLLET + BLUE C-CLIP"),
        ("ro_batch_screw.webp", "BATCH RO-2025-SCREW", "HEX COMPRESSION COLLAR NUT"),
    ):
        im, dr = _blueprint_canvas(800, 480)
        dr.text((34, 28), code, fill="#38BDF8", font=f_sm)
        dr.rounded_rectangle((110, 120, 690, 340), radius=14, fill="#18181B", outline="#3F3F46", width=2)
        dr.line((150, 230, 650, 230), fill="#38BDF8", width=4)
        dr.ellipse((346, 176, 454, 284), outline="#F59E0B", width=3)
        dr.text((130, 154), desc, fill="#F4F4F5", font=f_md)
        _save_webp(im, name)

    # 4. Heater H1-5KW Fuel Barb PASS/FAIL Macro + Diagrams
    for is_pass in (True, False):
        im, dr = _blueprint_canvas(600, 420)
        accent = "#10B981" if is_pass else "#EF4444"
        tag = "PASS · TUBE SEATED OVER BRASS BARB" if is_pass else "FAIL · BRASS BARB RING EXPOSED"
        dr.text((28, 24), tag, fill=accent, font=f_md)
        dr.rounded_rectangle((56, 174, 180, 248), radius=6, fill="#3F3F46", outline="#71717A", width=2)
        dr.polygon([(180, 178), (274, 168), (274, 254), (180, 244)], fill="#D97706", outline="#FBBF24")
        tube_x = 186 if is_pass else 284
        dr.rounded_rectangle((tube_x, 174, 544, 248), radius=6, fill="#94A3B8", outline="#E2E8F0", width=2)
        if is_pass:
            dr.rounded_rectangle((222, 166, 242, 256), radius=3, fill="#E4E4E7", outline="#FFFFFF", width=2)
            dr.ellipse((190, 128, 304, 294), outline="#10B981", width=4)
            dr.text((28, 372), "WORM CLAMP LOCKED ON INNER GROOVE · ZERO AIR LEAK", fill="#A7F3D0", font=f_sm)
        else:
            dr.line((254, 162, 296, 260), fill="#EF4444", width=5)
            dr.line((296, 162, 254, 260), fill="#EF4444", width=5)
            dr.ellipse((220, 134, 326, 290), outline="#EF4444", width=4)
            dr.text((28, 372), "EXPOSED BRASS BARB SUCKS AIR · TRIGGERS E08", fill="#FCA5A5", font=f_sm)
        _save_webp(im, "h1_s1_pass.webp" if is_pass else "h1_s1_fail.webp")

    for name, code, desc in (
        ("h1_s1_diagram.webp", "H1-5KW / FUEL-01", "WARM TUBE 10S -> SEAT PAST BRASS BARB -> LOCK CLAMP"),
        ("h1_s2_diagram.webp", "H1-5KW / EXHAUST-02", "SLOPE EXHAUST DOWNWARD · INTAKE GAP >= 20CM"),
        ("h1_ops_dryout.webp", "H1-5KW / COOLDOWN", "ALLOW 5 MIN FAN PURGE BEFORE BATTERY CUTOFF"),
        ("h1_batch_std.webp", "BATCH H1-2026-STD", "ROTARY CONTROLLER · ALUMINUM BODY"),
    ):
        im, dr = _blueprint_canvas(800, 480)
        dr.text((34, 28), code, fill="#F59E0B", font=f_sm)
        dr.rounded_rectangle((110, 120, 690, 340), radius=14, fill="#18181B", outline="#3F3F46", width=2)
        dr.line((150, 230, 650, 230), fill="#F59E0B", width=4)
        dr.ellipse((346, 176, 454, 284), outline="#38BDF8", width=3)
        dr.text((130, 154), desc, fill="#F4F4F5", font=f_md)
        _save_webp(im, name)

    # 5. Clean Technical Part Thumbnails
    for name, code, label, accent in (
        ("part_host.webp", "01", "MAIN CHASSIS", "#E4E4E7"),
        ("part_tube.webp", "02", "PE / FUEL LINE", "#38BDF8"),
        ("part_clip.webp", "03", "C-LOCK CLIP x6", "#60A5FA"),
        ("part_valve.webp", "04", "3-WAY TEE", "#FBBF24"),
        ("part_glow.webp", "05", "GLOW PLUG KIT", "#F59E0B"),
        ("part_clamp.webp", "06", "FUEL CLAMP x2", "#A78BFA"),
    ):
        im, dr = _blueprint_canvas(240, 180)
        dr.rounded_rectangle((16, 16, 224, 164), radius=10, fill="#18181B", outline="#3F3F46", width=2)
        dr.text((30, 30), code, fill=accent, font=f_lg)
        dr.text((30, 118), label, fill="#F4F4F5", font=f_sm)
        _save_webp(im, name)
