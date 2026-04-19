import os
import json
import logging
from datetime import datetime

from PIL import Image

from src.utils.audio import (
    get_amplitude_per_frame,
    compute_adaptive_threshold,
    get_mouth_states,
)
from src.utils.image import composite_character, draw_subtitle_text, get_font
from src.services.ffmpeg import assemble_video
from src.types.pipeline import PipelineContext, OutputResult

logger = logging.getLogger(__name__)

FPS = 30


def compose_video(ctx: PipelineContext, output_dir: str = "./output") -> PipelineContext:
    """Step 5: Compose all assets into a final MP4 video."""
    logger.info("[5/5] Composing video...")

    if not all([ctx.voice, ctx.visuals, ctx.subtitles]):
        raise RuntimeError("Steps 2-4 must be completed before composition")

    # Load base images
    bg = Image.open(ctx.visuals.background_path).convert("RGB")
    char_closed = Image.open(ctx.visuals.mouth_closed_path).convert("RGBA")
    char_open = Image.open(ctx.visuals.mouth_open_path).convert("RGBA")

    # Pre-compose the two base frames (background + character)
    base_closed = composite_character(bg, char_closed)
    base_open = composite_character(bg, char_open)

    # Analyze audio amplitude for mouth animation
    amplitudes = get_amplitude_per_frame(ctx.voice.audio_path, fps=FPS)
    threshold = compute_adaptive_threshold(amplitudes)
    mouth_states = get_mouth_states(amplitudes, threshold)

    # Save amplitude data for debugging
    amp_path = os.path.join(ctx.work_dir, "amplitudes.json")
    with open(amp_path, "w") as f:
        json.dump({"threshold": threshold, "count": len(amplitudes)}, f)

    # Prepare frames directory
    frames_dir = os.path.join(ctx.work_dir, "frames")
    os.makedirs(frames_dir, exist_ok=True)

    # Load subtitle font
    font = get_font(size=58)

    total_frames = int(ctx.voice.duration_seconds * FPS)
    # Ensure we don't exceed amplitude data
    total_frames = min(total_frames, len(amplitudes))

    logger.info(f"  Generating {total_frames} frames at {FPS} FPS...")

    for frame_idx in range(total_frames):
        # Select mouth state
        is_open = mouth_states[frame_idx] if frame_idx < len(mouth_states) else False
        frame = base_open.copy() if is_open else base_closed.copy()

        # Current time in milliseconds
        time_ms = int(frame_idx * 1000 / FPS)

        # Find active subtitle group and highlighted word
        active_group = None
        active_word_idx = None
        for group in ctx.subtitles.groups:
            if group.start_ms <= time_ms <= group.end_ms:
                active_group = group
                for wi, word in enumerate(group.words):
                    if word.start_ms <= time_ms <= word.end_ms:
                        active_word_idx = wi
                        break
                break

        # Draw subtitles on frame
        if active_group:
            words_data = [{"word": w.word} for w in active_group.words]
            frame = draw_subtitle_text(frame, words_data, active_word_idx, font)

        # Save frame
        frame_path = os.path.join(frames_dir, f"frame_{frame_idx:05d}.jpg")
        frame.save(frame_path, "JPEG", quality=92)

        if (frame_idx + 1) % 150 == 0 or frame_idx == total_frames - 1:
            logger.info(f"  Progress: {frame_idx + 1}/{total_frames} frames")

    # Assemble frames + audio into MP4
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = os.path.join(output_dir, f"video_{timestamp}.mp4")

    assemble_video(frames_dir, ctx.voice.audio_path, output_path, fps=FPS)

    ctx.output = OutputResult(
        video_path=os.path.abspath(output_path),
        resolution="1080x1920",
        duration_seconds=ctx.voice.duration_seconds,
    )

    logger.info(
        f"  ✓ Video composed ({output_path}, 1080x1920, {ctx.voice.duration_seconds:.1f}s)"
    )
    return ctx
