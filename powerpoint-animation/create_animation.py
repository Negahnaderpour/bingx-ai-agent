#!/usr/bin/env python3
"""Generate BingX AI Agent intro animation for PowerPoint (MP4 + GIF)."""

from __future__ import annotations

import math
import os
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
FPS = 30
DURATION = 5.0  # seconds
N_FRAMES = int(FPS * DURATION)

OUT_DIR = Path(__file__).resolve().parent
FRAMES_DIR = Path("/tmp/ppt-anim-frames")
# Optional Cursor agent output dir — skip if missing/unwritable
ARTIFACTS = Path("/opt/cursor/artifacts")

FONT_EN = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_EN_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_FA = "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"
FONT_FA_REG = "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf"

BG = (7, 11, 20)
BLUE = (59, 130, 246)
PURPLE = (139, 92, 246)
CYAN = (6, 182, 212)
GREEN = (16, 185, 129)
WHITE = (226, 232, 240)
MUTED = (100, 116, 139)


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 3 * t * t - 2 * t * t * t


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_color(c1, c2, t: float):
    t = max(0.0, min(1.0, t))
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def fa(text: str) -> str:
    # Pillow + Noto Sans Arabic already shapes RTL correctly;
    # do not apply python-bidi (it reverses the glyphs).
    return text


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def draw_radial_glow(base: Image.Image, cx: int, cy: int, radius: int, color, alpha: float):
    """Soft radial glow blended onto base."""
    if alpha <= 0.01:
        return
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    r, g, b = color
    steps = 28
    for i in range(steps, 0, -1):
        frac = i / steps
        a = int(alpha * 55 * (1 - frac) ** 1.6)
        rr = int(radius * frac)
        draw.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(r, g, b, a))
    base.alpha_composite(overlay)


def draw_particles(draw: ImageDraw.ImageDraw, t: float, alpha: float):
    rng = np.random.default_rng(42)
    for i in range(48):
        seed = rng.random(4)
        x = seed[0] * W
        y = (seed[1] * H + t * (20 + seed[2] * 40)) % (H + 40) - 20
        size = 1.5 + seed[3] * 3
        a = int(alpha * (80 + seed[2] * 100))
        col = lerp_color(BLUE, PURPLE, seed[0])
        draw.ellipse((x - size, y - size, x + size, y + size), fill=(*col, a))


def chart_points(t: float, n: int = 90):
    pts = []
    for i in range(n):
        x = 260 + i * ((W - 520) / (n - 1))
        wave = math.sin(i * 0.16 + t * 3.0) * 42
        trend = (i / n) * 55
        noise = math.sin(i * 0.55 + t * 1.4) * 12
        # Keep chart in lower band so it never covers title/subtitle
        y = H * 0.70 - wave - trend - noise
        pts.append((x, y))
    return pts


def draw_chart(draw: ImageDraw.ImageDraw, t: float, reveal: float, alpha: float):
    if reveal <= 0.01 or alpha <= 0.01:
        return
    pts = chart_points(t)
    n_vis = max(2, int(len(pts) * reveal))
    visible = pts[:n_vis]
    a = int(200 * alpha)
    # soft area fill under line (low opacity)
    fill_pts = visible + [(visible[-1][0], H * 0.86), (visible[0][0], H * 0.86)]
    draw.polygon(fill_pts, fill=(*BLUE, int(28 * alpha)))
    # glow then crisp line
    draw.line(visible, fill=(*BLUE, int(70 * alpha)), width=10)
    draw.line(visible, fill=(*CYAN, a), width=3)
    # tip dot
    x, y = visible[-1]
    r = 6
    draw.ellipse((x - r - 8, y - r - 8, x + r + 8, y + r + 8), fill=(*GREEN, int(50 * alpha)))
    draw.ellipse((x - r, y - r, x + r, y + r), fill=(*GREEN, a))


def draw_hex_logo(draw: ImageDraw.ImageDraw, cx: int, cy: int, size: float, rotation: float, alpha: float):
    if alpha <= 0.01:
        return
    pts = []
    for i in range(6):
        ang = math.radians(60 * i - 90 + rotation)
        pts.append((cx + size * math.cos(ang), cy + size * math.sin(ang)))
    a = int(255 * alpha)
    # outer ring
    draw.polygon(pts, outline=(*BLUE, a), width=5)
    # inner hex
    inner = []
    for i in range(6):
        ang = math.radians(60 * i - 90 + rotation)
        inner.append((cx + size * 0.62 * math.cos(ang), cy + size * 0.62 * math.sin(ang)))
    draw.polygon(inner, fill=(*BLUE, int(40 * alpha)), outline=(*PURPLE, a), width=3)
    # center AI node
    r = size * 0.18
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*CYAN, a))
    # connection spokes
    for i in range(6):
        ang = math.radians(60 * i - 90 + rotation)
        x2 = cx + size * 0.55 * math.cos(ang)
        y2 = cy + size * 0.55 * math.sin(ang)
        draw.line([(cx, cy), (x2, y2)], fill=(*WHITE, int(120 * alpha)), width=2)
        nr = 5
        draw.ellipse((x2 - nr, y2 - nr, x2 + nr, y2 + nr), fill=(*PURPLE, a))


def text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont):
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def draw_centered_text(draw, text, y, font, fill, alpha: float):
    if alpha <= 0.01:
        return
    tw, th = text_size(draw, text, font)
    x = (W - tw) // 2
    a = int(255 * alpha)
    color = (*fill[:3], a) if len(fill) == 3 else (*fill[:3], int(fill[3] * alpha))
    draw.text((x, y), text, font=font, fill=color)


def render_frame(i: int) -> Image.Image:
    t = i / FPS
    progress = i / max(1, N_FRAMES - 1)

    img = Image.new("RGBA", (W, H), (*BG, 255))
    draw = ImageDraw.Draw(img, "RGBA")

    # Background gradient orbs
    orb_a = ease_out_cubic(min(1.0, t / 0.8))
    draw_radial_glow(img, int(W * 0.28), int(H * 0.35), 520, BLUE, 0.55 * orb_a)
    draw_radial_glow(img, int(W * 0.75), int(H * 0.68), 480, PURPLE, 0.45 * orb_a)
    draw = ImageDraw.Draw(img, "RGBA")

    # Floating particles
    part_a = ease_out_cubic(min(1.0, max(0.0, (t - 0.2) / 0.6)))
    draw_particles(draw, t, part_a)

    # Chart reveal (starts mid)
    chart_reveal = ease_out_cubic(min(1.0, max(0.0, (t - 1.4) / 1.6)))
    chart_alpha = ease_in_out(min(1.0, max(0.0, (t - 1.3) / 0.5))) * 0.85
    draw_chart(draw, t, chart_reveal, chart_alpha)

    # Logo appear
    logo_t = ease_out_cubic(min(1.0, max(0.0, (t - 0.3) / 0.9)))
    logo_scale = lerp(0.3, 1.0, logo_t)
    logo_alpha = logo_t
    logo_rot = lerp(-25, 0, logo_t) + math.sin(t * 1.2) * 3
    logo_y = int(H * 0.28 + (1 - logo_t) * 40)
    logo_size = 95 * logo_scale
    draw_radial_glow(img, W // 2, logo_y, int(180 * logo_scale), CYAN, 0.35 * logo_alpha)
    draw = ImageDraw.Draw(img, "RGBA")
    draw_hex_logo(draw, W // 2, logo_y, logo_size, logo_rot, logo_alpha)

    # Title
    title_t = ease_out_cubic(min(1.0, max(0.0, (t - 1.0) / 0.7)))
    title_y = int(H * 0.42 + (1 - title_t) * 30)
    font_title = load_font(FONT_EN, 72)
    # Gradient-ish title: draw twice with slight offset colors
    draw_centered_text(draw, "BingX AI Agent", title_y + 2, font_title, PURPLE, title_t * 0.5)
    draw_centered_text(draw, "BingX AI Agent", title_y, font_title, WHITE, title_t)

    # Pro badge
    badge_t = ease_out_cubic(min(1.0, max(0.0, (t - 1.35) / 0.5)))
    if badge_t > 0.01:
        font_badge = load_font(FONT_EN, 28)
        badge = "PRO"
        bw, bh = text_size(draw, badge, font_badge)
        bx = W // 2 + 280
        by = title_y + 18
        pad_x, pad_y = 16, 6
        draw.rounded_rectangle(
            (bx - pad_x, by - pad_y, bx + bw + pad_x, by + bh + pad_y),
            radius=10,
            fill=(*BLUE, int(200 * badge_t)),
        )
        draw.text((bx, by), badge, font=font_badge, fill=(255, 255, 255, int(255 * badge_t)))

    # Persian subtitle (above chart band)
    sub_t = ease_out_cubic(min(1.0, max(0.0, (t - 1.7) / 0.7)))
    font_fa = load_font(FONT_FA, 44)
    subtitle = fa("دستیار هوشمند معاملات ارز دیجیتال")
    draw_centered_text(draw, subtitle, int(H * 0.52), font_fa, (148, 163, 184), sub_t)

    # Feature chips (bottom, clear of chart)
    chips_t = ease_out_cubic(min(1.0, max(0.0, (t - 2.3) / 0.6)))
    if chips_t > 0.01:
        font_chip = load_font(FONT_FA, 28)
        chips = [fa("تحلیل هوشمند"), fa("سیگنال لحظه‌ای"), fa("مدیریت ریسک")]
        colors = [BLUE, CYAN, GREEN]
        total_w = 0
        sizes = []
        for c in chips:
            tw, th = text_size(draw, c, font_chip)
            sizes.append((tw, th))
            total_w += tw + 48
        total_w += 36 * (len(chips) - 1)
        x = (W - total_w) // 2
        y = int(H * 0.88)
        for (chip, (tw, th), col) in zip(chips, sizes, colors):
            a = int(230 * chips_t)
            draw.rounded_rectangle(
                (x, y - 12, x + tw + 48, y + th + 12),
                radius=20,
                fill=(13, 18, 32, int(220 * chips_t)),
                outline=(*col, a),
                width=2,
            )
            draw.text((x + 24, y), chip, font=font_chip, fill=(*WHITE, a))
            x += tw + 48 + 36

    # Thin progress line at bottom
    line_w = int(W * ease_out_cubic(min(1.0, t / DURATION)))
    draw.rectangle((0, H - 4, line_w, H), fill=(*BLUE, 200))
    draw.rectangle((line_w, H - 4, W, H), fill=(26, 34, 54, 255))

    # Soft vignette
    vignette = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vignette)
    for i_v in range(12):
        a = int(18 * (i_v / 12))
        inset = i_v * 18
        vd.rectangle((inset, inset, W - inset, H - inset), outline=(0, 0, 0, a), width=18)
    img = Image.alpha_composite(img, vignette.filter(ImageFilter.GaussianBlur(8)))

    return img.convert("RGB")


def _maybe_copy_artifacts(*pairs: tuple[Path, str]) -> None:
    """Best-effort copy into ARTIFACTS; never required for a successful run."""
    try:
        ARTIFACTS.mkdir(parents=True, exist_ok=True)
    except OSError:
        return
    for src, name in pairs:
        try:
            shutil.copy2(src, ARTIFACTS / name)
        except OSError:
            return


def main():
    # Wipe stale frames so a shorter re-run cannot pick up leftover PNGs
    if FRAMES_DIR.exists():
        shutil.rmtree(FRAMES_DIR)
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Rendering {N_FRAMES} frames at {W}x{H} @ {FPS}fps ...")
    frame_paths = []
    for i in range(N_FRAMES):
        frame = render_frame(i)
        path = FRAMES_DIR / f"frame_{i:04d}.png"
        frame.save(path, "PNG")
        frame_paths.append(path)
        if i % 15 == 0 or i == N_FRAMES - 1:
            print(f"  frame {i+1}/{N_FRAMES}")

    mp4_path = OUT_DIR / "BingX_AI_Agent_Intro.mp4"
    gif_path = OUT_DIR / "BingX_AI_Agent_Intro.gif"
    preview_path = OUT_DIR / "preview.png"

    # MP4 via ffmpeg (only frames written this run exist under FRAMES_DIR)
    os.system(
        f'ffmpeg -y -framerate {FPS} -i "{FRAMES_DIR}/frame_%04d.png" '
        f'-c:v libx264 -pix_fmt yuv420p -crf 18 -movflags +faststart '
        f'"{mp4_path}"'
    )

    # GIF — every 2nd frame for smaller size, 15fps feel
    gif_frames = []
    for i in range(0, N_FRAMES, 2):
        im = Image.open(frame_paths[i]).convert("P", palette=Image.ADAPTIVE, colors=128)
        gif_frames.append(im)
    gif_frames[0].save(
        gif_path,
        save_all=True,
        append_images=gif_frames[1:],
        duration=int(1000 / (FPS / 2)),
        loop=0,
        optimize=True,
    )

    preview = Image.open(frame_paths[-1])
    preview.save(preview_path)
    _maybe_copy_artifacts(
        (mp4_path, "BingX_AI_Agent_Intro.mp4"),
        (gif_path, "BingX_AI_Agent_Intro.gif"),
        (preview_path, "BingX_AI_Agent_Intro_preview.png"),
    )

    print("Done:")
    print(f"  MP4: {mp4_path} ({mp4_path.stat().st_size / 1e6:.2f} MB)")
    print(f"  GIF: {gif_path} ({gif_path.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
