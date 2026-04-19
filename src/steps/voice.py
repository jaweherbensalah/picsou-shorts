import os
import logging

from src.services.tts import TTSService
from src.services.ffmpeg import get_audio_duration
from src.types.pipeline import PipelineContext, VoiceResult

logger = logging.getLogger(__name__)


def generate_voice(
    ctx: PipelineContext, tts: TTSService | None = None
) -> PipelineContext:
    """Step 2: Generate TTS audio from the script."""
    logger.info("[2/5] Generating voice...")

    if ctx.script is None:
        raise RuntimeError("Script must be generated before voice (step 1 missing)")

    if tts is None:
        tts = TTSService()

    audio_path = os.path.join(ctx.work_dir, "voice.mp3")
    tts.generate(ctx.script.text, audio_path)

    # Validate output
    if not os.path.exists(audio_path):
        raise RuntimeError("TTS failed to produce audio file")

    duration = get_audio_duration(audio_path)
    if duration <= 0:
        raise RuntimeError(f"Generated audio has invalid duration: {duration}")

    ctx.voice = VoiceResult(
        audio_path=audio_path,
        duration_seconds=duration,
    )

    logger.info(f"  ✓ Voice generated ({audio_path}, {duration:.1f}s)")
    return ctx
