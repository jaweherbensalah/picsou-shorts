import os
import json
import shutil
import time
import logging
from datetime import datetime

from src.types.pipeline import (
    PipelineContext,
    ScriptResult,
    VoiceResult,
    VisualsResult,
    SubtitlesResult,
    SubtitleGroup,
    WordTiming,
)
from src.services.llm import LLMService
from src.services.tts import TTSService
from src.steps.script import generate_script
from src.steps.voice import generate_voice
from src.steps.visuals import prepare_visuals
from src.steps.subtitles import generate_subtitles
from src.steps.compose import compose_video

logger = logging.getLogger(__name__)


def run_pipeline(
    prompt: str,
    output_dir: str = "./output",
    work_dir: str | None = None,
    from_step: int = 1,
    language: str = "fr",
    voice: str | None = None,
    provider: str | None = None,
    keep_temp: bool = False,
) -> PipelineContext:
    """Run the full video generation pipeline."""

    # Create work directory
    if work_dir is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        work_dir = os.path.join("tmp", f"gen_{timestamp}")
    os.makedirs(work_dir, exist_ok=True)

    logger.info(f"Pipeline started")
    logger.info(f"  Work dir:   {os.path.abspath(work_dir)}")
    logger.info(f"  Output dir: {os.path.abspath(output_dir)}")
    if from_step > 1:
        logger.info(f"  Resuming from step {from_step}")
    logger.info("")

    ctx = PipelineContext(prompt=prompt, work_dir=work_dir, language=language)

    # If resuming, load existing intermediate files
    if from_step > 1:
        ctx = _load_existing_context(ctx)

    # Initialize services
    llm = LLMService(provider=provider)
    tts = TTSService(voice=voice)

    total_start = time.time()

    # Step 1: Script generation
    if from_step <= 1:
        step_start = time.time()
        ctx = generate_script(ctx, llm)
        logger.info(f"  Step 1 completed in {time.time() - step_start:.1f}s\n")

    # Step 2: Voice generation
    if from_step <= 2:
        step_start = time.time()
        ctx = generate_voice(ctx, tts)
        logger.info(f"  Step 2 completed in {time.time() - step_start:.1f}s\n")

    # Step 3: Visual assets
    if from_step <= 3:
        step_start = time.time()
        ctx = prepare_visuals(ctx)
        logger.info(f"  Step 3 completed in {time.time() - step_start:.1f}s\n")

    # Step 4: Subtitles
    if from_step <= 4:
        step_start = time.time()
        ctx = generate_subtitles(ctx)
        logger.info(f"  Step 4 completed in {time.time() - step_start:.1f}s\n")

    # Step 5: Video composition
    if from_step <= 5:
        step_start = time.time()
        ctx = compose_video(ctx, output_dir)
        logger.info(f"  Step 5 completed in {time.time() - step_start:.1f}s\n")

    total_duration = time.time() - total_start
    logger.info(f"✅ Pipeline completed in {total_duration:.1f}s")
    if ctx.output:
        logger.info(f"   Video: {ctx.output.video_path}")

    # Cleanup frames (heaviest temp data) unless --keep-temp
    if not keep_temp:
        frames_dir = os.path.join(work_dir, "frames")
        if os.path.exists(frames_dir):
            shutil.rmtree(frames_dir)
            logger.info("   Cleaned up temporary frames")

    return ctx


def _load_existing_context(ctx: PipelineContext) -> PipelineContext:
    """Load previously generated intermediate files for pipeline resumption."""

    # Load script
    script_path = os.path.join(ctx.work_dir, "script.json")
    if os.path.exists(script_path):
        with open(script_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        ctx.script = ScriptResult(
            text=data["script"],
            background_description=data.get("background_description", ""),
            mood=data.get("mood", ""),
            word_count=len(data["script"].split()),
        )
        logger.info(f"  Loaded existing script ({ctx.script.word_count} words)")

    # Load voice
    voice_path = os.path.join(ctx.work_dir, "voice.mp3")
    if os.path.exists(voice_path):
        from src.services.ffmpeg import get_audio_duration

        ctx.voice = VoiceResult(
            audio_path=voice_path,
            duration_seconds=get_audio_duration(voice_path),
        )
        logger.info(f"  Loaded existing voice ({ctx.voice.duration_seconds:.1f}s)")

    # Load visuals
    closed_path = os.path.join(ctx.work_dir, "picsou_mouth_closed.png")
    open_path = os.path.join(ctx.work_dir, "picsou_mouth_open.png")
    bg_path = os.path.join(ctx.work_dir, "background.png")
    if all(os.path.exists(p) for p in [closed_path, open_path, bg_path]):
        ctx.visuals = VisualsResult(
            background_path=bg_path,
            mouth_closed_path=closed_path,
            mouth_open_path=open_path,
        )
        logger.info("  Loaded existing visuals")

    # Load subtitles
    ts_path = os.path.join(ctx.work_dir, "timestamps.json")
    if os.path.exists(ts_path):
        with open(ts_path, "r", encoding="utf-8") as f:
            raw_words = json.load(f)
        word_timings = [
            WordTiming(
                word=w["word"].strip(),
                start_ms=int(w["start"] * 1000),
                end_ms=int(w["end"] * 1000),
            )
            for w in raw_words
            if w.get("word", "").strip()
        ]
        groups = []
        for i in range(0, len(word_timings), 4):
            chunk = word_timings[i : i + 4]
            groups.append(
                SubtitleGroup(
                    words=chunk,
                    start_ms=chunk[0].start_ms,
                    end_ms=chunk[-1].end_ms,
                )
            )
        ctx.subtitles = SubtitlesResult(groups=groups, word_timings=word_timings)
        logger.info(f"  Loaded existing subtitles ({len(word_timings)} words)")

    return ctx
