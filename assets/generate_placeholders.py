#!/usr/bin/env python3
"""Generate placeholder character assets for Picsou Shorts.

Creates two PNG images with transparent backgrounds:
  - picsou_mouth_closed.png
  - picsou_mouth_open.png

These are simplified cartoon placeholders. Replace with actual
character artwork for production quality.

Usage:
    python assets/generate_placeholders.py
"""

import os
from PIL import Image, ImageDraw, ImageFont

ASSETS_DIR = os.path.dirname(os.path.abspath(__file__))
WIDTH = 500
HEIGHT = 700


def _try_font(size: int) -> ImageFont.FreeTypeFont:
    for path in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size=size)


def draw_character(draw: ImageDraw.Draw, mouth_open: bool = False):
    """Draw a simplified Uncle Scrooge character."""
    cx, cy = WIDTH // 2, HEIGHT // 2

    # Colors
    body_yellow = (255, 220, 100)
    coat_red = (140, 40, 40)
    coat_dark = (100, 25, 25)
    hat_black = (35, 35, 35)
    hat_band_red = (180, 50, 50)
    beak_orange = (255, 170, 50)
    beak_dark = (220, 130, 20)
    eye_white = (255, 255, 255)
    eye_pupil = (10, 10, 10)
    glasses_gray = (100, 100, 100)
    gold = (255, 215, 0)

    # ── Body / Coat ──
    draw.polygon(
        [(cx - 130, cy + 60), (cx + 130, cy + 60),
         (cx + 170, cy + 320), (cx - 170, cy + 320)],
        fill=coat_red, outline=coat_dark, width=3,
    )
    # Coat lapels
    draw.polygon(
        [(cx - 70, cy + 60), (cx, cy + 130), (cx + 70, cy + 60)],
        fill=(255, 255, 255),
    )
    # Dollar sign on coat
    font_dollar = _try_font(48)
    draw.text((cx - 15, cy + 160), "$", fill=gold, font=font_dollar)

    # ── Head ──
    head_y = cy - 30
    head_r = 100
    draw.ellipse(
        [cx - head_r, head_y - head_r, cx + head_r, head_y + head_r],
        fill=body_yellow, outline=(210, 180, 60), width=2,
    )

    # ── Sideburns / cheek tufts ──
    for side in [-1, 1]:
        sx = cx + side * 85
        for i in range(3):
            y_off = head_y + 20 + i * 12
            draw.ellipse(
                [sx - 20, y_off - 8, sx + 15, y_off + 8],
                fill=(240, 240, 240),
            )

    # ── Glasses ──
    g_r = 30
    for gx in [cx - 35, cx + 5]:
        draw.ellipse(
            [gx, head_y - 18, gx + g_r * 2, head_y - 18 + g_r * 2],
            outline=glasses_gray, width=4,
        )
    # Bridge
    draw.line([(cx - 5, head_y + 12), (cx + 5, head_y + 12)],
              fill=glasses_gray, width=3)
    # Temples
    draw.line([(cx - 35, head_y + 5), (cx - 80, head_y - 15)],
              fill=glasses_gray, width=3)
    draw.line([(cx + 65, head_y + 5), (cx + 110, head_y - 15)],
              fill=glasses_gray, width=3)

    # ── Eyes (behind glasses) ──
    for ex, pupil_off in [(cx - 22, -3), (cx + 18, 3)]:
        draw.ellipse([ex - 12, head_y - 5, ex + 12, head_y + 18], fill=eye_white)
        draw.ellipse(
            [ex - 5 + pupil_off, head_y + 2, ex + 5 + pupil_off, head_y + 12],
            fill=eye_pupil,
        )

    # ── Beak ──
    beak_y = head_y + 45
    if mouth_open:
        # Upper beak
        draw.polygon(
            [(cx - 50, beak_y), (cx + 50, beak_y),
             (cx + 40, beak_y + 22), (cx - 40, beak_y + 22)],
            fill=beak_orange, outline=beak_dark, width=2,
        )
        # Mouth cavity
        draw.polygon(
            [(cx - 32, beak_y + 22), (cx + 32, beak_y + 22),
             (cx + 28, beak_y + 40), (cx - 28, beak_y + 40)],
            fill=(60, 15, 15),
        )
        # Lower beak
        draw.polygon(
            [(cx - 38, beak_y + 40), (cx + 38, beak_y + 40),
             (cx + 22, beak_y + 58), (cx - 22, beak_y + 58)],
            fill=(255, 155, 30), outline=beak_dark, width=2,
        )
    else:
        # Closed beak
        draw.polygon(
            [(cx - 50, beak_y), (cx + 50, beak_y),
             (cx + 22, beak_y + 35), (cx - 22, beak_y + 35)],
            fill=beak_orange, outline=beak_dark, width=2,
        )
        # Beak line
        draw.line(
            [(cx - 42, beak_y + 14), (cx + 42, beak_y + 14)],
            fill=beak_dark, width=2,
        )

    # ── Top hat ──
    hat_base_y = head_y - head_r + 5
    # Brim (ellipse)
    draw.ellipse(
        [cx - 115, hat_base_y + 50, cx + 115, hat_base_y + 95],
        fill=hat_black, outline=(20, 20, 20), width=2,
    )
    # Hat cylinder
    draw.rectangle(
        [cx - 72, hat_base_y - 50, cx + 72, hat_base_y + 75],
        fill=hat_black, outline=(20, 20, 20), width=2,
    )
    # Hat band
    draw.rectangle(
        [cx - 73, hat_base_y + 40, cx + 73, hat_base_y + 58],
        fill=hat_band_red,
    )
    # Hat top (ellipse)
    draw.ellipse(
        [cx - 72, hat_base_y - 60, cx + 72, hat_base_y - 40],
        fill=hat_black, outline=(20, 20, 20), width=2,
    )


def generate():
    """Generate both mouth-closed and mouth-open character PNGs."""
    for mouth_open, suffix in [(False, "closed"), (True, "open")]:
        img = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw_character(draw, mouth_open=mouth_open)
        path = os.path.join(ASSETS_DIR, f"picsou_mouth_{suffix}.png")
        img.save(path)
        print(f"✓ Generated: {path}")

    print("\nPlaceholder assets ready. Replace with actual artwork for better quality.")


if __name__ == "__main__":
    generate()
