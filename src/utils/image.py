import os
import logging

from PIL import Image, ImageDraw, ImageFont

from src import PROJECT_ROOT

logger = logging.getLogger(__name__)

WIDTH = 1080
HEIGHT = 1920

# Outline offsets for text readability
_OUTLINE_OFFSETS = [
    (-2, -2), (-2, 0), (-2, 2),
    (0, -2),           (0, 2),
    (2, -2),  (2, 0),  (2, 2),
    (-3, 0),  (3, 0),  (0, -3), (0, 3),
]


def get_font(size: int = 58) -> ImageFont.FreeTypeFont:
    """Load Montserrat-Bold or best available fallback."""
    font_paths = [
        os.path.join(PROJECT_ROOT, "assets", "fonts", "Montserrat-Bold.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for path in font_paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    logger.warning("No bold font found, using default")
    return ImageFont.load_default(size=size)


def create_background(
    color: tuple[int, int, int] = (25, 20, 50),
    width: int = WIDTH,
    height: int = HEIGHT,
) -> Image.Image:
    """Create a gradient background image."""
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        ratio = y / height
        r = int(color[0] + (color[0] * 0.8) * ratio)
        g = int(color[1] + (color[1] * 0.6) * ratio)
        b = int(color[2] + (color[2] * 1.2) * ratio)
        draw.line(
            [(0, y), (width, y)],
            fill=(min(255, r), min(255, g), min(255, b)),
        )
    return img


def composite_character(
    background: Image.Image,
    character: Image.Image,
    x_center: int | None = None,
    y_bottom: int | None = None,
) -> Image.Image:
    """Overlay character on background."""
    result = background.copy()
    if x_center is None:
        x_center = result.width // 2
    if y_bottom is None:
        y_bottom = int(result.height * 0.73)

    x = x_center - character.width // 2
    y = y_bottom - character.height

    if character.mode == "RGBA":
        result.paste(character, (x, y), character)
    else:
        result.paste(character, (x, y))
    return result


def draw_subtitle_text(
    img: Image.Image,
    words: list[dict],
    active_word_idx: int | None,
    font: ImageFont.FreeTypeFont,
    y_position: int | None = None,
) -> Image.Image:
    """Draw subtitle text with highlighted active word on the image."""
    result = img.copy()
    draw = ImageDraw.Draw(result)

    if not words:
        return result

    if y_position is None:
        y_position = int(result.height * 0.82)

    texts = [w["word"] for w in words]
    full_text = "  ".join(texts)

    # Center horizontally
    bbox = draw.textbbox((0, 0), full_text, font=font)
    text_width = bbox[2] - bbox[0]
    x = max(20, (result.width - text_width) // 2)

    for i, word_text in enumerate(texts):
        is_active = i == active_word_idx
        fill_color = (255, 255, 0) if is_active else (255, 255, 255)

        # Draw black outline for readability
        for dx, dy in _OUTLINE_OFFSETS:
            draw.text((x + dx, y_position + dy), word_text, font=font, fill=(0, 0, 0))

        # Draw the word
        draw.text((x, y_position), word_text, font=font, fill=fill_color)

        # Advance x position
        word_bbox = draw.textbbox((0, 0), word_text + "  ", font=font)
        x += word_bbox[2] - word_bbox[0]

    return result
