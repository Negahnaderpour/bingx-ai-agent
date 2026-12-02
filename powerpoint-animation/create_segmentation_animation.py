#!/usr/bin/env python3
"""Customer segmentation + AI intro animation for PowerPoint (German)."""

from __future__ import annotations

import math
import os
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
FPS = 30
DURATION = 8.0
N_FRAMES = int(FPS * DURATION)

OUT_DIR = Path(__file__).resolve().parent
FRAMES_DIR = Path("/tmp/seg-anim-frames")
# Optional Cursor agent output dir — skip if missing/unwritable
ARTIFACTS = Path("/opt/cursor/artifacts")

FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# Clean corporate palette (navy / teal / coral) — classroom-friendly
BG_TOP = (245, 248, 252)
BG_BOT = (230, 238, 247)
NAVY = (15, 40, 75)
TEAL = (14, 140, 140)
TEAL_L = (56, 189, 180)
CORAL = (232, 93, 74)
AMBER = (230, 160, 40)
GREEN = (46, 160, 100)
SLATE = (90, 110, 135)
WHITE = (255, 255, 255)
SOFT = (210, 222, 235)


def clamp(t: float) -> float:
    return max(0.0, min(1.0, t))


def ease_out(t: float) -> float:
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in_out(t: float) -> float:
    t = clamp(t)
    return 3 * t * t - 2 * t * t * t


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_rgb(c1, c2, t):
    t = clamp(t)
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def font(path: str, size: int):
    return ImageFont.truetype(path, size)


def text_wh(draw, text, fnt):
    b = draw.textbbox((0, 0), text, font=fnt)
    return b[2] - b[0], b[3] - b[1]


def draw_text(draw, xy, text, fnt, fill, anchor="lt"):
    draw.text(xy, text, font=fnt, fill=fill, anchor=anchor)


def rounded_rect(draw, box, r, fill=None, outline=None, width=2):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def person_icon(draw, cx, cy, scale, color, alpha=255):
    """Simple person silhouette."""
    s = scale
    col = (*color, alpha) if len(color) == 3 else color
    # head
    r = 10 * s
    draw.ellipse((cx - r, cy - 28 * s - r, cx + r, cy - 28 * s + r), fill=col)
    # body
    body = [
        (cx, cy - 16 * s),
        (cx - 18 * s, cy + 22 * s),
        (cx + 18 * s, cy + 22 * s),
    ]
    draw.polygon(body, fill=col)


def gradient_bg():
    ys = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    xs = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
    top = np.array(BG_TOP, dtype=np.float32).reshape(1, 1, 3)
    bot = np.array(BG_BOT, dtype=np.float32).reshape(1, 1, 3)
    base = top + (bot - top) * ys
    wobble = 0.04 * np.sin(xs * W / 280.0) * np.sin(ys * H / 200.0)
    wobble = np.clip(wobble, 0, None)
    rgb = base * (1 - wobble) + 255.0 * wobble
    arr = np.clip(rgb, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB").convert("RGBA")


_BG_CACHE = None


def soft_blob(base, cx, cy, radius, color, alpha):
    if alpha < 0.02:
        return
    # Draw a single soft disk then blur — much faster than many ellipses
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    a = int(alpha * 70)
    d.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=(*color, a))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius // 3))
    base.alpha_composite(overlay)


def cached_bg():
    global _BG_CACHE
    if _BG_CACHE is None:
        img = gradient_bg()
        soft_blob(img, 320, 220, 340, TEAL_L, 0.35)
        soft_blob(img, 1600, 780, 420, (120, 160, 210), 0.3)
        soft_blob(img, 960, 540, 500, (255, 200, 160), 0.12)
        _BG_CACHE = img
    return _BG_CACHE.copy()


def scene_progress(t: float):
    """Return which scene elements are visible based on time."""
    return {
        "title": ease_out((t - 0.2) / 0.6),
        "crowd": ease_out((t - 0.8) / 0.7),
        "arrows": ease_out((t - 1.8) / 0.5),
        "segments": ease_out((t - 2.2) / 0.8),
        "abc": ease_out((t - 3.6) / 0.8),
        "ai": ease_out((t - 5.0) / 0.8),
        "footer": ease_out((t - 6.2) / 0.6),
    }


def render_frame(i: int) -> Image.Image:
    t = i / FPS
    img = cached_bg()
    draw = ImageDraw.Draw(img, "RGBA")

    p = scene_progress(t)

    # Header bar
    if p["title"] > 0.01:
        a = int(255 * p["title"])
        # top accent strip
        draw.rectangle((0, 0, W, 8), fill=(*TEAL, a))
        title = "Kundensegmentierung & Künstliche Intelligenz"
        f_title = font(FONT_B, 46)
        tw, th = text_wh(draw, title, f_title)
        draw_text(draw, ((W - tw) // 2, 36), title, f_title, (*NAVY, a))
        sub = "Arbeitsauftrag · Kundenanalyse · ABC · KI"
        f_sub = font(FONT_R, 24)
        sw, _ = text_wh(draw, sub, f_sub)
        draw_text(draw, ((W - sw) // 2, 96), sub, f_sub, (*SLATE, a))

    # --- LEFT: Crowd of customers ---
    if p["crowd"] > 0.01:
        a = int(255 * p["crowd"])
        f_lab = font(FONT_B, 22)
        draw_text(draw, (120, 180), "1. Kundenstruktur", f_lab, (*NAVY, a))
        draw_text(draw, (120, 212), "Wer sind die Kunden?", font(FONT_R, 18), (*SLATE, a))

        # grid of people icons appearing with stagger
        colors = [NAVY, TEAL, CORAL, AMBER, GREEN, SLATE, (70, 90, 130), (40, 110, 150)]
        rng = np.random.default_rng(7)
        idx = 0
        for row in range(4):
            for col in range(5):
                appear = ease_out((t - 0.9 - idx * 0.03) / 0.35)
                if appear > 0.01:
                    cx = 150 + col * 70
                    cy = 300 + row * 70
                    jitter = (rng.random() - 0.5) * 8
                    person_icon(
                        draw,
                        cx + jitter,
                        cy,
                        1.0,
                        colors[idx % len(colors)],
                        int(230 * appear * p["crowd"]),
                    )
                idx += 1

        # criteria chips
        crit_a = ease_out((t - 1.5) / 0.5) * p["crowd"]
        if crit_a > 0.01:
            chips = ["Alter", "Motive", "Verhalten", "Wert"]
            x0 = 120
            y0 = 590
            f_chip = font(FONT_R, 16)
            for ci, chip in enumerate(chips):
                ca = ease_out((t - 1.55 - ci * 0.08) / 0.35) * crit_a
                if ca < 0.01:
                    continue
                cw, ch = text_wh(draw, chip, f_chip)
                box = (x0, y0, x0 + cw + 28, y0 + ch + 16)
                rounded_rect(
                    draw,
                    box,
                    14,
                    fill=(255, 255, 255, int(230 * ca)),
                    outline=(*TEAL, int(220 * ca)),
                    width=2,
                )
                draw_text(draw, (x0 + 14, y0 + 8), chip, f_chip, (*NAVY, int(255 * ca)))
                x0 += cw + 40

    # --- CENTER arrows / funnel ---
    if p["arrows"] > 0.01:
        a = int(220 * p["arrows"])
        # three chevrons pointing right
        for k in range(3):
            ka = ease_out((t - 1.85 - k * 0.1) / 0.3) * p["arrows"]
            if ka < 0.01:
                continue
            x = 520 + k * 36
            y = 380
            pts = [(x, y - 28), (x + 28, y), (x, y + 28), (x + 10, y), (x, y - 28)]
            # simpler chevron
            draw.polygon(
                [(x, y - 30), (x + 26, y), (x, y + 30), (x + 8, y + 18), (x + 18, y), (x + 8, y - 18)],
                fill=(*TEAL, int(200 * ka)),
            )

    # --- SEGMENTS boxes ---
    if p["segments"] > 0.01:
        a = int(255 * p["segments"])
        f_lab = font(FONT_B, 22)
        draw_text(draw, (680, 180), "2. Kundensegmente", f_lab, (*NAVY, a))
        draw_text(
            draw,
            (680, 212),
            "eigene Segmentierung (Motive & Typen)",
            font(FONT_R, 18),
            (*SLATE, a),
        )

        segments = [
            ("Premium", CORAL, "hohe Bindung"),
            ("Standard", TEAL, "regelmäßige Käufe"),
            ("Gelegenheit", AMBER, "preisorientiert"),
        ]
        for si, (name, col, desc) in enumerate(segments):
            sa = ease_out((t - 2.3 - si * 0.18) / 0.45) * p["segments"]
            if sa < 0.01:
                continue
            y = 270 + si * 120
            # card
            rounded_rect(
                draw,
                (680, y, 1080, y + 100),
                16,
                fill=(255, 255, 255, int(240 * sa)),
                outline=(*col, int(220 * sa)),
                width=3,
            )
            # left color bar
            draw.rounded_rectangle((680, y, 696, y + 100), radius=8, fill=(*col, int(255 * sa)))
            # people in segment
            for pi in range(3):
                person_icon(draw, 740 + pi * 40, y + 52, 0.85, col, int(230 * sa))
            draw_text(draw, (880, y + 28), name, font(FONT_B, 24), (*NAVY, int(255 * sa)))
            draw_text(draw, (880, y + 60), desc, font(FONT_R, 18), (*SLATE, int(255 * sa)))

    # --- ABC Analysis ---
    if p["abc"] > 0.01:
        a = int(255 * p["abc"])
        f_lab = font(FONT_B, 22)
        draw_text(draw, (1180, 180), "3. ABC-Analyse", f_lab, (*NAVY, a))
        draw_text(draw, (1180, 212), "Wert der Kundenbasis", font(FONT_R, 18), (*SLATE, a))

        # Pyramid / stacked trapezoids
        abc = [
            ("A", "hohe Umsätze", CORAL, 0.22),
            ("B", "mittlerer Wert", TEAL, 0.33),
            ("C", "viele / niedriger Wert", AMBER, 0.45),
        ]
        base_y = 300
        cx = 1480
        max_w = 420
        y = base_y
        for bi, (letter, label, col, height_frac) in enumerate(abc):
            ba = ease_out((t - 3.7 - bi * 0.2) / 0.5) * p["abc"]
            if ba < 0.01:
                continue
            h_band = int(280 * height_frac)
            # width grows downward
            w_top = int(max_w * (0.35 + bi * 0.22))
            w_bot = int(max_w * (0.45 + bi * 0.28))
            # slide in from right
            offset = int((1 - ba) * 40)
            pts = [
                (cx - w_top // 2 + offset, y),
                (cx + w_top // 2 + offset, y),
                (cx + w_bot // 2 + offset, y + h_band),
                (cx - w_bot // 2 + offset, y + h_band),
            ]
            draw.polygon(pts, fill=(*col, int(200 * ba)))
            # letter + label
            mid_y = y + h_band // 2 - 12
            draw_text(
                draw,
                (cx - 10 + offset, mid_y),
                f"{letter}  ·  {label}",
                font(FONT_B, 20),
                (*WHITE, int(255 * ba)),
                anchor="mm",
            )
            y += h_band + 8

    # --- AI box ---
    if p["ai"] > 0.01:
        a = int(255 * p["ai"])
        # bottom panel
        panel_y = 700
        rise = int((1 - p["ai"]) * 40)
        rounded_rect(
            draw,
            (120, panel_y + rise, W - 120, 1000 + rise),
            24,
            fill=(15, 40, 75, int(235 * a / 255)),
            outline=(*TEAL_L, a),
            width=3,
        )
        # AI chip
        badge = "KI / AI"
        f_badge = font(FONT_B, 22)
        bw, bh = text_wh(draw, badge, f_badge)
        bx, by = 160, panel_y + 28 + rise
        rounded_rect(
            draw,
            (bx, by, bx + bw + 36, by + bh + 16),
            12,
            fill=(*TEAL_L, a),
        )
        draw_text(draw, (bx + 18, by + 8), badge, f_badge, (*NAVY, a))

        f_ai = font(FONT_B, 28)
        draw_text(
            draw,
            (bx + bw + 56, by + 6),
            "Wie kann KI helfen?",
            f_ai,
            (*WHITE, a),
        )

        # two AI use cases
        items = [
            ("①", "Kundschaft automatisch in Segmente teilen"),
            ("②", "Segmente unterschiedlich ansprechen & bedienen"),
        ]
        for ii, (num, text) in enumerate(items):
            ia = ease_out((t - 5.3 - ii * 0.25) / 0.45) * p["ai"]
            if ia < 0.01:
                continue
            iy = panel_y + 100 + rise + ii * 55
            draw_text(draw, (170, iy), num, font(FONT_B, 26), (*TEAL_L, int(255 * ia)))
            draw_text(draw, (230, iy + 2), text, font(FONT_R, 24), (*WHITE, int(255 * ia)))

        # small neural-ish nodes on the right of AI panel
        node_a = p["ai"]
        if node_a > 0.01:
            nodes = [(1500, 780), (1580, 820), (1660, 760), (1740, 830), (1620, 900)]
            for ni, (nx, ny) in enumerate(nodes):
                na = ease_out((t - 5.2 - ni * 0.08) / 0.3) * node_a
                if na < 0.01:
                    continue
                r = 10
                draw.ellipse(
                    (nx - r, ny - r + rise, nx + r, ny + r + rise),
                    fill=(*TEAL_L, int(230 * na)),
                )
            # connections
            for n1, n2 in [(0, 1), (0, 2), (1, 3), (2, 3), (1, 4), (3, 4)]:
                x1, y1 = nodes[n1]
                x2, y2 = nodes[n2]
                draw.line(
                    (x1, y1 + rise, x2, y2 + rise),
                    fill=(*TEAL_L, int(120 * node_a)),
                    width=2,
                )

    # --- Footer takeaway ---
    if p["footer"] > 0.01:
        a = int(255 * p["footer"])
        msg = "Segmentieren → verstehen → gezielt handeln  ·  mit KI noch smarter"
        f_msg = font(FONT_B, 26)
        mw, _ = text_wh(draw, msg, f_msg)
        draw_text(draw, ((W - mw) // 2, 1030), msg, f_msg, (*NAVY, a))

    # Progress bar
    prog = clamp(t / DURATION)
    draw.rectangle((0, H - 6, int(W * prog), H), fill=(*TEAL, 220))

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

    print(f"Rendering {N_FRAMES} frames @ {W}x{H} {FPS}fps ...")
    paths = []
    for i in range(N_FRAMES):
        frame = render_frame(i)
        path = FRAMES_DIR / f"frame_{i:04d}.png"
        frame.save(path)
        paths.append(path)
        if i % 30 == 0 or i == N_FRAMES - 1:
            print(f"  {i+1}/{N_FRAMES}")

    mp4 = OUT_DIR / "Kundensegmentierung_KI_Intro.mp4"
    gif = OUT_DIR / "Kundensegmentierung_KI_Intro.gif"
    preview = OUT_DIR / "Kundensegmentierung_KI_preview.png"

    os.system(
        f'ffmpeg -y -framerate {FPS} -i "{FRAMES_DIR}/frame_%04d.png" '
        f'-c:v libx264 -pix_fmt yuv420p -crf 18 -movflags +faststart "{mp4}"'
    )

    # GIF every 2nd frame
    gframes = []
    for i in range(0, N_FRAMES, 2):
        im = Image.open(paths[i]).resize((1280, 720), Image.Resampling.LANCZOS)
        gframes.append(im.convert("P", palette=Image.ADAPTIVE, colors=160))
    gframes[0].save(
        gif,
        save_all=True,
        append_images=gframes[1:],
        duration=int(1000 / (FPS / 2)),
        loop=0,
        optimize=True,
    )

    Image.open(paths[-1]).save(preview)
    artifact_pairs = [
        (mp4, "Kundensegmentierung_KI_Intro.mp4"),
        (gif, "Kundensegmentierung_KI_Intro.gif"),
        (preview, "Kundensegmentierung_KI_preview.png"),
    ]
    for idx, tag in [(60, "early"), (120, "mid"), (180, "late")]:
        if idx < len(paths):
            artifact_pairs.append((paths[idx], f"Kundensegmentierung_KI_{tag}.png"))
    _maybe_copy_artifacts(*artifact_pairs)

    print("Done:")
    print(f"  MP4 {mp4} ({mp4.stat().st_size/1e6:.2f} MB)")
    print(f"  GIF {gif} ({gif.stat().st_size/1e6:.2f} MB)")


if __name__ == "__main__":
    main()
