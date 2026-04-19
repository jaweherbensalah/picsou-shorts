import os
import logging

from PIL import Image

from src import PROJECT_ROOT
from src.utils.image import create_background, WIDTH, HEIGHT
from src.types.pipeline import PipelineContext, VisualsResult

logger = logging.getLogger(__name__)

ASSETS_DIR = os.path.join(PROJECT_ROOT, "assets")


def prepare_visuals(ctx: PipelineContext) -> PipelineContext:
    """Step 3: Prepare background and character frame assets."""
    logger.info("[3/5] Preparing visuals...")

    # Generate background
    bg_path = os.path.join(ctx.work_dir, "background.png")
    bg = create_background(color=(25, 18, 48))  # Dark rich purple/gold theme
    bg.save(bg_path, "PNG")

    # Load and resize character frames
    closed_src = os.path.join(ASSETS_DIR, "picsou_mouth_closed.png")
    open_src = os.path.join(ASSETS_DIR, "picsou_mouth_open.png")

    if not os.path.exists(closed_src) or not os.path.exists(open_src):
        raise RuntimeError(
            f"Character assets not found in {ASSETS_DIR}/.\n"
            "Run: python assets/generate_placeholders.py"
        )

    closed_dst = os.path.join(ctx.work_dir, "picsou_mouth_closed.png")
    open_dst = os.path.join(ctx.work_dir, "picsou_mouth_open.png")

    for src, dst in [(closed_src, closed_dst), (open_src, open_dst)]:
        img = Image.open(src).convert("RGBA")
        # Scale character to ~45% of video width
        target_width = int(WIDTH * 0.45)
        ratio = target_width / img.width
        target_height = int(img.height * ratio)
        img = img.resize((target_width, target_height), Image.LANCZOS)
        img.save(dst, "PNG")

    ctx.visuals = VisualsResult(
        background_path=bg_path,
        mouth_closed_path=closed_dst,
        mouth_open_path=open_dst,
    )

    logger.info("  ✓ Visuals prepared (background + character frames)")
    return ctx
