"""
Florix Cloud Daily Publisher (GitHub Actions -> Zapier Next Gen Workflow).

Runs completely unattended on GitHub Actions at peak Nepal times (Asia/Kathmandu):
  - 03:45 UTC (09:30 NPT) -> LinkedIn Company Page (144109864)
  - 07:15 UTC (13:00 NPT) -> Facebook Pages (576708245528430)
  - 13:15 UTC (19:00 NPT) -> Instagram for Business (17841428719947007)
  - 14:45 UTC (20:30 NPT) -> TikTok via Buffer (6b15c9155ead0a865d383f99)

Strictly enforces:
  - 1 non-test post per platform per Nepal date (state/post-history.json)
  - Unified daily campaign across all 4 platforms (daily-campaigns/<YYYY-MM-DD>.json)
  - Never uses "Florix Store" (always "Florix")
  - Zero credentials in git (uses ZAPIER_FLORIX_WEBHOOK_URL secret env var)
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
BRAND_DIR = REPO_ROOT / "brand-assets"
STATE_FILE = REPO_ROOT / "state" / "post-history.json"
CAMPAIGNS_DIR = REPO_ROOT / "daily-campaigns"
POSTS_DIR = REPO_ROOT / "posts"
SCRIPTS_DIR = REPO_ROOT / "tiktok-scripts"
QUEUE_FILE = REPO_ROOT / "catalog" / "queue.json"

RAW_BASE = "https://raw.githubusercontent.com/technosid11/florix-social-assets/main"
FLORIX_API_URL = "https://www.florix.com.np/api/products"
FLORIX_SITE_URL = "https://www.florix.com.np/"

try:
    NPT = ZoneInfo("Asia/Kathmandu")
except Exception:
    NPT = dt.timezone(dt.timedelta(hours=5, minutes=45))

CRON_TO_PLATFORM = {
    "45 3 * * *": "linkedin",
    "15 7 * * *": "facebook",
    "15 13 * * *": "instagram",
    "45 14 * * *": "tiktok",
}

PLATFORM_LABEL = {
    "linkedin": "LinkedIn",
    "facebook": "Facebook Pages",
    "instagram": "Instagram for Business",
    "tiktok": "TikTok",
}

PLATFORM_TARGET_ID = {
    "linkedin": "144109864",
    "facebook": "576708245528430",
    "instagram": "17841428719947007",
    "tiktok": "6b15c9155ead0a865d383f99",
}

PALETTES = {
    "sage": {
        "wall_top": [248.0, 251.0, 249.0],
        "wall_mid": [228.0, 240.0, 234.0],
        "floor_top": [220.0, 234.0, 227.0],
        "floor_bot": [206.0, 224.0, 216.0],
        "arch_top": [243.0, 250.0, 246.0],
        "arch_bot": [216.0, 236.0, 227.0],
        "plinth": [241.0, 247.0, 244.0],
        "suit_bg": (232, 246, 239, 255),
        "suit_border": (176, 212, 194, 255),
        "suit_fg": (28, 96, 66, 255),
    },
    "blush": {
        "wall_top": [253.0, 248.0, 249.0],
        "wall_mid": [247.0, 232.0, 236.0],
        "floor_top": [241.0, 224.0, 229.0],
        "floor_bot": [230.0, 209.0, 216.0],
        "arch_top": [254.0, 245.0, 248.0],
        "arch_bot": [244.0, 220.0, 228.0],
        "plinth": [251.0, 244.0, 246.0],
        "suit_bg": (253, 236, 244, 255),
        "suit_border": (244, 194, 216, 255),
        "suit_fg": (196, 22, 92, 255),
    },
    "ivory": {
        "wall_top": [252.0, 250.0, 245.0],
        "wall_mid": [243.0, 236.0, 225.0],
        "floor_top": [237.0, 228.0, 215.0],
        "floor_bot": [226.0, 214.0, 198.0],
        "arch_top": [252.0, 248.0, 241.0],
        "arch_bot": [238.0, 227.0, 213.0],
        "plinth": [248.0, 243.0, 236.0],
        "suit_bg": (250, 242, 232, 255),
        "suit_border": (228, 208, 186, 255),
        "suit_fg": (118, 72, 34, 255),
    },
}

S = 2
W, H = 1344 * S, 1680 * S


def pick_font(candidates: list[str]) -> str:
    for path in candidates:
        if Path(path).exists():
            return path
    raise FileNotFoundError(f"No usable font found among: {candidates}")


FONT_SERIF_BOLD = pick_font([
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    r"C:\Windows\Fonts\GeorgiaPro-Bold.ttf",
    r"C:\Windows\Fonts\georgiab.ttf",
])
FONT_SANS_BOLD = pick_font([
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    r"C:\Windows\Fonts\segoeuib.ttf",
])
FONT_SANS_SEMI = pick_font([
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    r"C:\Windows\Fonts\seguisb.ttf",
])
FONT_SANS_REG = pick_font([
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
])


def font(path: str, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, int(round(size * S)))


def font_px(path: str, px: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, int(round(px)))


def s_val(v: float) -> int:
    return int(round(v * S))


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sanitize_brand(text: str) -> str:
    return text.replace("Florix Store", "Florix").replace("florix store", "Florix")


def build_backdrop(pal: dict[str, Any]) -> Image.Image:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx, ny = xx / W, yy / H
    wt = np.array(pal["wall_top"], dtype=np.float32)
    wm = np.array(pal["wall_mid"], dtype=np.float32)
    ft = np.array(pal["floor_top"], dtype=np.float32)
    fb = np.array(pal["floor_bot"], dtype=np.float32)

    wall = wt * (1.0 - np.clip(ny / 0.68, 0, 1)[..., None]) + wm * np.clip(ny / 0.68, 0, 1)[..., None]
    floor = ft * (1.0 - np.clip((ny - 0.66) / 0.34, 0, 1)[..., None]) + fb * np.clip((ny - 0.66) / 0.34, 0, 1)[..., None]
    blend = np.clip((ny - 0.65) / 0.03, 0, 1)[..., None]
    bg = wall * (1.0 - blend) + floor * blend

    d1 = np.sqrt(((nx - 0.25) * 0.9) ** 2 + ((ny - 0.16) * 1.1) ** 2)
    bg += np.clip(1.0 - d1 * 1.2, 0, 1)[..., None] * 6.0

    rng = np.random.default_rng(24)
    bg = np.clip(bg + rng.normal(0.0, 1.0, (H, W, 1)).astype(np.float32), 0, 255).astype(np.uint8)
    img = Image.fromarray(bg, mode="RGB").convert("RGBA")

    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    for poly in [
        [(s_val(80), 0), (s_val(290), 0), (s_val(830), s_val(1150)), (s_val(610), s_val(1150))],
        [(s_val(450), 0), (s_val(690), 0), (s_val(1220), s_val(1150)), (s_val(960), s_val(1150))],
    ]:
        sd.polygon(poly, fill=(80, 90, 86, 14))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=s_val(28)))
    return Image.alpha_composite(img, sh)


def draw_rounded_shadow_card(canvas, box, radius, fill, outline=None, outline_w=1, shadow_offset=(0, 14), shadow_blur=28, shadow_alpha=32):
    x0, y0, x1, y1 = [s_val(v) for v in box]
    r = s_val(radius)
    ox, oy = s_val(shadow_offset[0]), s_val(shadow_offset[1])
    blur = s_val(shadow_blur)
    pad = blur * 2 + max(abs(ox), abs(oy))
    sh = Image.new("RGBA", ((x1 - x0) + pad * 2, (y1 - y0) + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad + ox, pad + oy, pad + (x1 - x0) + ox, pad + (y1 - y0) + oy], radius=r, fill=(52, 46, 48, shadow_alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=blur))
    canvas.alpha_composite(sh, (x0 - pad, y0 - pad))
    ImageDraw.Draw(canvas).rounded_rectangle([x0, y0, x1, y1], radius=r, fill=fill, outline=outline, width=s_val(outline_w) if outline else 0)


def draw_plinth(canvas, pal, cx_p, y_top, pw, ph):
    cx, yt, w, h, ry = s_val(cx_p), s_val(y_top), s_val(pw), s_val(ph), s_val(20)
    aw, ah = s_val(292), s_val(860)
    ax0, ay0 = cx - aw // 2, s_val(518)
    ay, _ = np.mgrid[0:ah, 0:aw].astype(np.float32)
    t_a = (ay / ah)[..., None]
    at = np.array(pal["arch_top"], dtype=np.float32)
    ab = np.array(pal["arch_bot"], dtype=np.float32)
    arch_img = Image.fromarray((at * (1 - t_a) + ab * t_a).astype(np.uint8), "RGB").convert("RGBA")
    am = Image.new("L", (aw, ah), 0)
    amd = ImageDraw.Draw(am)
    amd.ellipse([0, 0, aw, aw], fill=255)
    amd.rectangle([0, aw // 2, aw, ah], fill=255)
    arch_img.putalpha(am)
    canvas.alpha_composite(arch_img, (ax0, ay0))
    ImageDraw.Draw(canvas).arc([ax0, ay0, ax0 + aw, ay0 + aw], start=180, end=360, fill=(255, 255, 255, 215), width=s_val(2.5))

    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([cx - w // 2 - s_val(26), yt + h - s_val(12), cx + w // 2 + s_val(38), yt + h + s_val(26)], fill=(60, 52, 54, 68))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=s_val(14))))

    px = np.arange(w, dtype=np.float32)
    nx = (px / (w - 1)) * 2.0 - 1.0
    light = 0.91 + 0.09 * np.cos((nx + 0.25) * 1.45) - 0.11 * np.maximum(0, nx - 0.15)
    shade = np.clip(light + 0.022 * np.sin(nx * math.pi * 16.0) * (1.0 - 0.4 * np.abs(nx)), 0.72, 1.03)
    body_rgb = np.clip(np.array(pal["plinth"], dtype=np.float32)[None, :] * shade[:, None], 0, 255).astype(np.uint8)
    body_arr = np.broadcast_to(body_rgb[None, :, :], (h + ry * 2, w, 3)).copy()
    plinth = Image.fromarray(body_arr, "RGB").convert("RGBA")
    pm = Image.new("L", (w, h + ry * 2), 0)
    pmd = ImageDraw.Draw(pm)
    pmd.rectangle([0, ry, w, h + ry], fill=255)
    pmd.ellipse([0, h, w, h + ry * 2], fill=255)
    plinth.putalpha(pm)
    td = ImageDraw.Draw(plinth)
    td.ellipse([0, 0, w, ry * 2], fill=(255, 255, 255, 255), outline=(222, 224, 222, 255), width=s_val(2))
    canvas.alpha_composite(plinth, (cx - w // 2, yt - ry))


def draw_icons(draw):
    # Heart
    cx, cy, r = s_val(1082), s_val(88), s_val(14)
    pts = [(cx + 16 * (math.sin(math.radians(a)) ** 3) * r / 16.0, cy - (13 * math.cos(math.radians(a)) - 5 * math.cos(2 * math.radians(a)) - 2 * math.cos(3 * math.radians(a)) - math.cos(4 * math.radians(a))) * r / 16.0) for a in range(0, 360, 6)]
    draw.polygon(pts, fill=(227, 6, 19, 255))
    # Comment
    cx, cy, r, w = s_val(1156), s_val(87), s_val(13), s_val(2.8)
    draw.arc([cx - r, cy - r, cx + r, cy + r], start=140, end=105, fill=(42, 34, 36, 255), width=w)
    draw.line([(cx - int(r * 0.78), cy + int(r * 0.58)), (cx - int(r * 0.95), cy + int(r * 0.98)), (cx - int(r * 0.25), cy + int(r * 0.88))], fill=(42, 34, 36, 255), width=w)
    # Bookmark
    cx, cy, hw, hh = s_val(1230), s_val(87), s_val(10), s_val(12)
    draw.line([(cx - hw, cy - hh), (cx + hw, cy - hh), (cx + hw, cy + hh), (cx, cy + int(hh * 0.35)), (cx - hw, cy + hh), (cx - hw, cy - hh)], fill=(42, 34, 36, 255), width=w)


def build_phone_screen(product_img: Image.Image, item: dict[str, Any]) -> Image.Image:
    SW, SH = 1024, 2180
    PINK = (252, 39, 121, 255)
    scr = Image.new("RGBA", (SW, SH), (255, 255, 255, 255))
    d = ImageDraw.Draw(scr)
    d.rectangle([0, 0, SW, 124], fill=PINK)
    d.text((112, 50), "9:41", font=font_px(FONT_SANS_BOLD, 36), fill=(255, 255, 255, 255))
    for i, bh in enumerate([12, 18, 24, 30]):
        d.rounded_rectangle([738 + i * 13, 82 - bh, 746 + i * 13, 82], radius=2, fill=(255, 255, 255, 255))
    d.rounded_rectangle([846, 54, 900, 82], radius=7, outline=(255, 255, 255, 230), width=3)
    d.rounded_rectangle([851, 59, 894, 77], radius=4, fill=(255, 255, 255, 255))

    app_hdr = Image.open(BRAND_DIR / "florix-app-header.png").convert("RGBA")
    if app_hdr.size != (1024, 98):
        app_hdr = app_hdr.resize((1024, 98), Image.Resampling.LANCZOS)
    scr.alpha_composite(app_hdr, (0, 124))
    d.rectangle([0, 222, SW, 246], fill=PINK)
    d.rounded_rectangle([0, 232, SW, SH + 60], radius=42, fill=(255, 255, 255, 255))

    # Product-only showcase frame (NO footer, NO navigation bar!)
    fx0, fy0, fx1, fy1 = 48, 276, 976, 1236
    d.rounded_rectangle([fx0, fy0, fx1, fy1], radius=34, fill=(251, 247, 249, 255), outline=(238, 224, 230, 255), width=3)

    d.rounded_rectangle([76, 304, 272, 356], radius=26, fill=PINK)
    d.text((100, 315), item["category"].upper()[:12], font=font_px(FONT_SANS_BOLD, 24), fill=(255, 255, 255, 255))

    target_pbh = 790
    target_pbw = int(target_pbh * product_img.width / product_img.height)
    if target_pbw > 640:
        target_pbw = 640
        target_pbh = int(target_pbw * product_img.height / product_img.width)
    p_prod = product_img.resize((target_pbw, target_pbh), Image.Resampling.LANCZOS)
    pbx = (SW - target_pbw) // 2
    pby = 382 + (800 - target_pbh) // 2
    scr.alpha_composite(p_prod, (pbx, pby))

    d.text((54, 1278), f"{item['brand'].upper()}  •  {item['category'].upper()}", font=font_px(FONT_SANS_BOLD, 26), fill=PINK)
    short_title = item["product_name"].replace(item["brand"], "").strip()
    d.text((54, 1324), short_title[:28], font=font_px(FONT_SANS_BOLD, 50), fill=(28, 22, 24, 255))
    d.text((54, 1400), f"{item['size_label']}  •  Available at Florix", font=font_px(FONT_SANS_REG, 30), fill=(104, 84, 92, 255))
    d.line([(54, 1464), (SW - 54, 1464)], fill=(242, 228, 234, 255), width=3)

    px = 54
    for ptxt in item.get("phone_pills", [])[:3]:
        f_pt = font_px(FONT_SANS_SEMI, 25)
        tb = d.textbbox((0, 0), ptxt, font=f_pt)
        pw_p = tb[2] - tb[0] + 44
        d.rounded_rectangle([px, 1498, px + pw_p, 1558], radius=30, fill=(255, 242, 247, 255), outline=(252, 198, 220, 255), width=2)
        d.text((px + 22, 1511), ptxt, font=f_pt, fill=(196, 22, 92, 255))
        px += pw_p + 14

    d.rounded_rectangle([54, 1592, SW - 54, 1742], radius=26, fill=(252, 246, 248, 255), outline=(238, 220, 228, 255), width=2)
    d.text((84, 1620), item.get("phone_blurb_1", ""), font=font_px(FONT_SANS_SEMI, 28), fill=(46, 34, 38, 255))
    d.text((84, 1668), item.get("phone_blurb_2", ""), font=font_px(FONT_SANS_REG, 26), fill=(98, 80, 88, 255))

    d.rounded_rectangle([54, 1812, SW - 54, 1948], radius=68, fill=PINK)
    f_cta = font_px(FONT_SANS_BOLD, 42)
    ctb = d.textbbox((0, 0), "SHOP NOW", font=f_cta)
    d.text(((SW - (ctb[2] - ctb[0])) // 2, 1856), "SHOP NOW", font=f_cta, fill=(255, 255, 255, 255))
    d.rounded_rectangle([SW // 2 - 160, 2110, SW // 2 + 160, 2124], radius=7, fill=(40, 34, 36, 175))
    return scr


def composite_iphone(screen_rgba: Image.Image) -> Image.Image:
    UP = 3
    phone_bgr = cv2.imread(str(BRAND_DIR / "florix-iphone-mockup.jpg"))
    phone_cutout = Image.open(BRAND_DIR / "florix-iphone-cutout.png").convert("RGBA")
    ph, pw = phone_bgr.shape[:2]
    cut_arr = np.array(phone_cutout)
    gray_orig = cv2.cvtColor(phone_bgr, cv2.COLOR_BGR2GRAY)
    b, g, _ = cv2.split(phone_bgr)
    for y in range(958, ph):
        cut_arr[y, (gray_orig[y] > 165) & (b[y].astype(np.int16) > g[y].astype(np.int16) + 2), 3] = 0
    cut_arr[982:, :, 3] = 0
    up_w, up_h = pw * UP, ph * UP
    phone_up = Image.fromarray(cut_arr).resize((up_w, up_h), Image.Resampling.LANCZOS)
    orig_up = cv2.resize(phone_bgr, (up_w, up_h), interpolation=cv2.INTER_CUBIC)
    gray_up = cv2.cvtColor(orig_up, cv2.COLOR_BGR2GRAY)
    _, _, r_u = cv2.split(orig_up)

    dst_quad = np.array([[171.5 * UP, 80.5 * UP], [550.0 * UP, 23.0 * UP], [487.5 * UP, 949.0 * UP], [79.5 * UP, 963.0 * UP]], dtype=np.float32)
    sw, sh = screen_rgba.size
    src_quad = np.array([[0, 0], [sw - 1, 0], [sw - 1, sh - 1], [0, sh - 1]], dtype=np.float32)
    M = cv2.getPerspectiveTransform(src_quad, dst_quad)
    warped = cv2.warpPerspective(cv2.cvtColor(np.array(screen_rgba), cv2.COLOR_RGBA2BGRA), M, (up_w, up_h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_TRANSPARENT)

    poly_mask = np.zeros((up_h, up_w), dtype=np.uint8)
    cv2.fillConvexPoly(poly_mask, dst_quad.astype(np.int32), 255)
    is_dark = ((gray_up < 96) & (r_u < 160)).astype(np.uint8)
    _, lbl = cv2.connectedComponents(cv2.bitwise_or(255 - poly_mask, is_dark), connectivity=4)
    screen_mask = cv2.erode(((poly_mask > 0) & (lbl != lbl[0, 0])).astype(np.uint8) * 255, np.ones((3, 3), np.uint8), iterations=4)
    di_roi = np.zeros((up_h, up_w), dtype=np.uint8)
    di_roi[36 * UP:92 * UP, 280 * UP:412 * UP] = 255
    di_mask = cv2.dilate(cv2.bitwise_and(((gray_up < 75) & (r_u < 120)).astype(np.uint8) * 255, di_roi), np.ones((3, 3), np.uint8), iterations=1)
    screen_mask = cv2.GaussianBlur(cv2.bitwise_and(screen_mask, 255 - di_mask), (5, 5), 1.0)

    warped_rgba = cv2.cvtColor(warped, cv2.COLOR_BGRA2RGBA)
    phone_arr = np.array(phone_up).astype(np.float32)
    alpha_m = (screen_mask.astype(np.float32) / 255.0)[..., None]
    out_rgb = warped_rgba[:, :, :3].astype(np.float32) * alpha_m + phone_arr[:, :, :3] * (1.0 - alpha_m)
    return Image.fromarray(np.dstack([np.clip(out_rgb, 0, 255).astype(np.uint8), phone_arr[:, :, 3].astype(np.uint8)]))


def render_campaign_image(item: dict[str, Any], out_path: Path) -> None:
    pal = PALETTES.get(item.get("palette", "sage"), PALETTES["sage"])
    canvas = build_backdrop(pal)

    logo_raw = Image.open(BRAND_DIR / "florix-logo.jpg").convert("RGBA")
    lw = s_val(186)
    logo_r = logo_raw.resize((lw, int(lw * logo_raw.height / logo_raw.width)), Image.Resampling.LANCZOS)
    draw_rounded_shadow_card(canvas, (56, 38, 274, 168), 24, (255, 255, 255, 255), shadow_offset=(0, 8), shadow_blur=18, shadow_alpha=24)
    canvas.alpha_composite(logo_r, (s_val(72), s_val(50)))

    draw_rounded_shadow_card(canvas, (1024, 54, 1288, 120), 33, (255, 255, 255, 248), shadow_offset=(0, 8), shadow_blur=18, shadow_alpha=24)
    d = ImageDraw.Draw(canvas)
    draw_icons(d)

    pill_text = f"{item['category'].upper()}  •  {item['brand'].upper()}"
    f_pill = font(FONT_SANS_BOLD, 24)
    tb = d.textbbox((0, 0), pill_text, font=f_pill)
    px0, py0 = s_val(56), s_val(184)
    d.rounded_rectangle([px0, py0, px0 + (tb[2] - tb[0]) + s_val(48), py0 + s_val(54)], radius=s_val(27), fill=(255, 252, 252, 248), outline=(227, 6, 19, 255), width=s_val(2.6))
    d.text((px0 + s_val(24), py0 + s_val(12)), pill_text, font=f_pill, fill=(212, 8, 20, 255))

    f_h1 = font(FONT_SERIF_BOLD, 78)
    d.text((s_val(56), s_val(252)), item["headline_line1"], font=f_h1, fill=(28, 24, 24, 255))
    d.text((s_val(56), s_val(342)), item["headline_line2"], font=f_h1, fill=(28, 24, 24, 255))
    d.text((s_val(56), s_val(448)), item["subhead"], font=font(FONT_SANS_SEMI, 34), fill=(76, 68, 66, 255))

    # Left Benefit Card
    draw_rounded_shadow_card(canvas, (56, 518, 572, 908), 30, (255, 254, 254, 248), outline=(226, 224, 222, 255), outline_w=2.0, shadow_offset=(0, 14), shadow_blur=26, shadow_alpha=26)
    d = ImageDraw.Draw(canvas)
    suit_txt = item["suitability_pill"]
    f_suit = font(FONT_SANS_BOLD, 24)
    tbs = d.textbbox((0, 0), suit_txt, font=f_suit)
    d.rounded_rectangle([s_val(80), s_val(542), s_val(80) + (tbs[2] - tbs[0]) + s_val(44), s_val(594)], radius=s_val(26), fill=pal["suit_bg"], outline=pal["suit_border"], width=s_val(1.8))
    d.text((s_val(102), s_val(553)), suit_txt, font=f_suit, fill=pal["suit_fg"])

    by = 614
    for btitle, bdesc in item["benefits"][:3]:
        d.rounded_rectangle([s_val(80), s_val(by), s_val(548), s_val(by + 84)], radius=s_val(18), fill=(250, 250, 249, 255), outline=(232, 230, 228, 255), width=s_val(1.5))
        d.rounded_rectangle([s_val(94), s_val(by + 14), s_val(103), s_val(by + 70)], radius=s_val(4), fill=(227, 6, 19, 255))
        d.text((s_val(118), s_val(by + 10)), btitle, font=font(FONT_SANS_BOLD, 28), fill=(28, 24, 24, 255))
        d.text((s_val(118), s_val(by + 46)), bdesc, font=font(FONT_SANS_REG, 26), fill=(84, 78, 76, 255))
        by += 94

    # Left How-to-Use Card
    draw_rounded_shadow_card(canvas, (56, 930, 572, 1312), 30, (255, 254, 254, 248), outline=(226, 224, 222, 255), outline_w=2.0, shadow_offset=(0, 14), shadow_blur=26, shadow_alpha=26)
    d = ImageDraw.Draw(canvas)
    d.text((s_val(80), s_val(952)), item["steps_heading"], font=font(FONT_SANS_BOLD, 26), fill=(212, 8, 20, 255))
    sy = 1004
    for num, stxt, active in item["steps"][:3]:
        d.rounded_rectangle([s_val(80), s_val(sy), s_val(548), s_val(sy + 84)], radius=s_val(20), fill=(253, 234, 238, 255) if active else (248, 248, 246, 255))
        d.rounded_rectangle([s_val(94), s_val(sy + 14), s_val(158), s_val(sy + 70)], radius=s_val(16), fill=(227, 6, 19, 255) if active else (46, 44, 44, 255))
        d.text((s_val(108), s_val(sy + 26)), num, font=font(FONT_SANS_BOLD, 26), fill=(255, 255, 255, 255))
        d.text((s_val(174), s_val(sy + 26)), stxt, font=font(FONT_SANS_SEMI, 26), fill=(28, 24, 24, 255))
        sy += 98

    # Product image & plinth
    prod_raw = Image.open(REPO_ROOT / item["image_file"]).convert("RGBA")
    draw_plinth(canvas, pal, 736, 1248, 264, 68)

    phone_3d = composite_iphone(build_phone_screen(prod_raw, item))
    tph = s_val(800)
    tpw = int(tph * phone_3d.width / phone_3d.height)
    phone_r = phone_3d.resize((tpw, tph), Image.Resampling.LANCZOS)
    canvas.alpha_composite(phone_r, (s_val(872), s_val(506)))

    tbh = s_val(700)
    tbw = int(tbh * prod_raw.width / prod_raw.height)
    if tbw > s_val(235):
        tbw = s_val(235)
        tbh = int(tbw * prod_raw.height / prod_raw.width)
    prod_r = prod_raw.resize((tbw, tbh), Image.Resampling.LANCZOS)
    bx, by_p = s_val(736) - tbw // 2, s_val(1254) - tbh
    csh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(csh).ellipse([bx + s_val(8), by_p + tbh - s_val(10), bx + tbw + s_val(6), by_p + tbh + s_val(14)], fill=(48, 42, 42, 110))
    canvas.alpha_composite(csh.filter(ImageFilter.GaussianBlur(radius=s_val(8))))
    canvas.alpha_composite(prod_r, (bx, by_p))

    # Bottom conversion stage
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([0, s_val(1346), W, H + s_val(60)], radius=s_val(44), fill=(255, 255, 255, 255))
    d.rounded_rectangle([s_val(608), s_val(1364), s_val(736), s_val(1372)], radius=s_val(4), fill=(228, 224, 224, 255))

    d.rounded_rectangle([s_val(156), s_val(1394), s_val(1188), s_val(1480)], radius=s_val(43), fill=(255, 255, 255, 255), outline=(227, 6, 19, 255), width=s_val(3))
    # Vector lock icon
    lcx, lcy = s_val(218), s_val(1437)
    d.arc([lcx - s_val(9), lcy - s_val(15), lcx + s_val(9), lcy + s_val(2)], start=180, end=360, fill=(227, 6, 19, 255), width=s_val(3))
    d.rounded_rectangle([lcx - s_val(12), lcy - s_val(4), lcx + s_val(12), lcy + s_val(13)], radius=s_val(3), fill=(227, 6, 19, 255))
    d.ellipse([lcx - s_val(2.5), lcy + s_val(1.5), lcx + s_val(2.5), lcy + s_val(6.5)], fill=(255, 255, 255, 255))
    d.text((s_val(258), s_val(1418)), "https://www.florix.com.np", font=font(FONT_SANS_BOLD, 34), fill=(24, 22, 22, 255))
    d.rounded_rectangle([s_val(948), s_val(1407), s_val(1170), s_val(1467)], radius=s_val(30), fill=(253, 234, 236, 255))
    d.text((s_val(978), s_val(1424)), "OFFICIAL SITE", font=font(FONT_SANS_BOLD, 22), fill=(227, 6, 19, 255))

    draw_rounded_shadow_card(canvas, (316, 1502, 1028, 1604), 51, (227, 6, 19, 255), shadow_offset=(0, 12), shadow_blur=22, shadow_alpha=64)
    d = ImageDraw.Draw(canvas)
    # Vector bag icon + SHOP NOW + vector right arrow
    bcx, bcy = s_val(472), s_val(1553)
    d.arc([bcx - s_val(10), bcy - s_val(20), bcx + s_val(10), bcy - s_val(2)], start=180, end=360, fill=(255, 255, 255, 255), width=s_val(3.5))
    d.rounded_rectangle([bcx - s_val(17), bcy - s_val(7), bcx + s_val(17), bcy + s_val(19)], radius=s_val(5), fill=(255, 255, 255, 255))
    d.ellipse([bcx - s_val(3.5), bcy + s_val(1), bcx + s_val(3.5), bcy + s_val(8)], fill=(227, 6, 19, 255))
    d.text((s_val(532), s_val(1528)), "SHOP NOW", font=font(FONT_SANS_BOLD, 44), fill=(255, 255, 255, 255))
    acx, acy = s_val(842), s_val(1553)
    d.line([(acx - s_val(21), acy), (acx + s_val(21), acy)], fill=(255, 255, 255, 255), width=s_val(5.5))
    d.line([(acx + s_val(9), acy - s_val(12)), (acx + s_val(21), acy), (acx + s_val(9), acy + s_val(12))], fill=(255, 255, 255, 255), width=s_val(5.5), joint="curve")

    foot = item.get("footer_text", "Authentic Beauty & Personal Care  •  Curated for Nepal  •  Shop Online at Florix")
    f_foot = font(FONT_SANS_REG, 24)
    ftb = d.textbbox((0, 0), foot, font=f_foot)
    d.text(((W - (ftb[2] - ftb[0])) // 2, s_val(1626)), foot, font=f_foot, fill=(84, 78, 76, 255))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").resize((1344, 1680), Image.Resampling.LANCZOS).save(out_path, format="JPEG", quality=98, subsampling=0, optimize=True)


def build_captions(campaign: dict[str, Any], queue_item: dict[str, Any] | None, platform: str) -> dict[str, str]:
    product = campaign["product_name"]
    facts = "\n".join(f"• {f}" for f in campaign.get("official_facts", [])[:4])
    tags_key = {"linkedin": "hashtags_li", "facebook": "hashtags_fb", "instagram": "hashtags_ig", "tiktok": "hashtags_tt"}[platform]
    default_tags = "#Florix #FlorixNepal #SkincareNepal #BeautyNepal"
    tags = (queue_item or {}).get(tags_key, default_tags)

    if platform == "linkedin":
        caption = (
            f"Consistency and thoughtful formulation delivery matter just as much as active ingredients.\n\n"
            f"Featured today at Florix: {product}.\n\n"
            f"{facts}\n\n"
            f"Explore curated beauty and personal care essentials online at {FLORIX_SITE_URL}\n\n{tags}"
        )
    elif platform == "facebook":
        caption = (
            f"Looking for a simple, effective addition to your daily routine?\n\n"
            f"Meet {product}:\n\n"
            f"{facts}\n\n"
            f"Discover curated authentic brands online at Florix: {FLORIX_SITE_URL}\n\n{tags}"
        )
    elif platform == "instagram":
        caption = (
            f"{campaign['topic'].split(' - ')[-1]} ✨\n\n"
            f"{product}\n\n"
            f"{facts}\n\n"
            f"Shop curated beauty essentials at {FLORIX_SITE_URL}\n\n{tags}"
        )
    else:
        caption = (
            f"{campaign['topic'].split(' - ')[-1]} — {product}\n\n"
            f"Key highlights:\n{facts}\n\n"
            f"Explore at Florix: {FLORIX_SITE_URL}\n\n{tags}"
        )

    caption = sanitize_brand(caption)
    return {
        "caption": caption,
        "title": sanitize_brand(f"{product} | Florix Nepal"),
        "description": sanitize_brand(campaign.get("official_facts", ["Explore curated beauty at Florix."])[0]),
        "alt_text": sanitize_brand(f"{product} featured by Florix Nepal ({campaign['category']})"),
    }


def has_posted_today(history: dict[str, Any], date_str: str, platform: str) -> bool:
    label = PLATFORM_LABEL[platform]
    return any(
        p.get("date") == date_str and p.get("platform") == label and not p.get("is_test", False)
        for p in history.get("posts", [])
    )


def git_commit_and_push(paths: list[Path], message: str) -> None:
    rel = [str(p.relative_to(REPO_ROOT)).replace("\\", "/") for p in paths]
    subprocess.run(["git", "add", *rel], cwd=REPO_ROOT, check=True)
    status = subprocess.run(["git", "status", "--porcelain"], cwd=REPO_ROOT, capture_output=True, text=True, check=True)
    if not status.stdout.strip():
        return
    subprocess.run(["git", "commit", "-m", message], cwd=REPO_ROOT, check=True)
    subprocess.run(["git", "push", "origin", "main"], cwd=REPO_ROOT, check=True)


def wait_for_http_200(url: str, timeout_s: int = 60) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "florix-cloud-bot/1.0"})
            with urllib.request.urlopen(req, timeout=10) as r:
                if r.status == 200:
                    print(f"Verified HTTP 200: {url}")
                    return
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(5)
    raise RuntimeError(f"Timed out waiting for HTTP 200 on {url}")


def detect_platform() -> str:
    manual = os.environ.get("MANUAL_PLATFORM", "").strip().lower()
    if manual in PLATFORM_LABEL:
        return manual
    sched = os.environ.get("GITHUB_EVENT_SCHEDULE", "").strip()
    if sched in CRON_TO_PLATFORM:
        return CRON_TO_PLATFORM[sched]
    # Auto fallback based on nearest Nepal hour
    hour = dt.datetime.now(NPT).hour
    if hour < 11:
        return "linkedin"
    if hour < 16:
        return "facebook"
    if hour < 20:
        return "instagram"
    return "tiktok"


def main() -> int:
    today = dt.datetime.now(NPT).strftime("%Y-%m-%d")
    platform = detect_platform()
    dry_run = os.environ.get("DRY_RUN", "false").strip().lower() == "true"
    webhook_url = os.environ.get("ZAPIER_FLORIX_WEBHOOK_URL", "").strip()

    print(f"Florix Cloud Publisher | Date (NPT): {today} | Platform: {platform} | dry_run={dry_run}")

    history = load_json(STATE_FILE)
    if has_posted_today(history, today, platform):
        print(f"Skip: {PLATFORM_LABEL[platform]} already has a non-test post for {today}.")
        return 0

    campaign_path = CAMPAIGNS_DIR / f"{today}.json"
    queue = load_json(QUEUE_FILE).get("products", []) if QUEUE_FILE.exists() else []
    queue_item = None

    if campaign_path.exists():
        campaign = load_json(campaign_path)
        for q in queue:
            if q.get("product_name") == campaign.get("product_name"):
                queue_item = q
                break
        print(f"Reusing existing daily campaign: {campaign['topic']}")
    else:
        posted_topics = {p.get("topic", "").lower() for p in history.get("posts", [])}
        posted_products = {p.get("topic", "").split(" - ")[0].lower() for p in history.get("posts", [])}
        for q in queue:
            if q["topic"].lower() not in posted_topics and q["product_name"].lower() not in posted_products:
                queue_item = q
                break
        if not queue_item:
            print("No unposted products remaining in catalog/queue.json. Add more items to resume.")
            return 0

        img_filename = f"florix_{queue_item['slug']}.jpg"
        local_img = POSTS_DIR / today / img_filename
        render_campaign_image(queue_item, local_img)
        image_url = f"{RAW_BASE}/posts/{today}/{img_filename}"

        campaign = {
            "date": today,
            "brand": queue_item["brand"],
            "category": queue_item["category"],
            "topic": queue_item["topic"],
            "product_name": queue_item["product_name"],
            "official_facts": queue_item["official_facts"],
            "image_url": image_url,
            "website_url": FLORIX_SITE_URL,
        }
        save_json(campaign_path, campaign)

        script_path = SCRIPTS_DIR / f"{today}_{queue_item['slug']}.md"
        script_path.parent.mkdir(parents=True, exist_ok=True)
        script_path.write_text(
            f"# Florix TikTok Script — {today}\n\n"
            f"- **Product:** {queue_item['product_name']}\n"
            f"- **Music Vibe:** {queue_item.get('tiktok_music_mood', 'Soft upbeat beauty track (Commercial Library)')}\n"
            f"- **Hook (0–3s):** {queue_item['headline_line1']} {queue_item['headline_line2']}\n"
            f"- **Body (3–12s):** Show product close-up + key facts + step-by-step usage.\n"
            f"- **CTA (12–15s):** Explore at {FLORIX_SITE_URL}\n",
            encoding="utf-8",
        )
        if not dry_run:
            git_commit_and_push([local_img, campaign_path, script_path], f"Add {today} Florix cloud campaign ({queue_item['brand']})")
            wait_for_http_200(image_url)
        else:
            print(f"DRY RUN: Rendered {local_img} and saved {campaign_path} without pushing.")

    copy = build_captions(campaign, queue_item, platform)
    payload = {
        "platform": platform,
        "date": today,
        "image_url": campaign["image_url"],
        **copy,
    }

    if dry_run or not webhook_url:
        print("DRY RUN / NO WEBHOOK SECRET — Payload ready:")
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=data,
        headers={"Content-Type": "application/json", "User-Agent": "florix-cloud-bot/1.0"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body_text = resp.read().decode("utf-8", errors="replace")
        print(f"Triggered Zapier cloud publisher: HTTP {resp.status} | {body_text[:200]}")

    history["posts"].append({
        "date": today,
        "is_test": False,
        "platform": PLATFORM_LABEL[platform],
        "target_id": PLATFORM_TARGET_ID[platform],
        "post_id": f"cloud_zapier_{today}_{platform}",
        "topic": campaign["topic"],
        "category": campaign["category"],
        "brand": campaign["brand"],
        "image_url": campaign["image_url"],
        "source": "github_actions_zapier_cloud",
    })
    save_json(STATE_FILE, history)
    git_commit_and_push([STATE_FILE], f"Log {today} {PLATFORM_LABEL[platform]} cloud post")
    print("Logged post to state/post-history.json and pushed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
