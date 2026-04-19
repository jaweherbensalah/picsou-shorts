import os
import json
import logging

from src.types.pipeline import (
    PipelineContext,
    SubtitlesResult,
    SubtitleGroup,
    WordTiming,
)

logger = logging.getLogger(__name__)

WORDS_PER_GROUP = 4


def _has_openai_key() -> bool:
    key = os.getenv("OPENAI_API_KEY", "")
    return bool(key) and key != "sk-..."


def _estimate_word_timings(text: str, duration_seconds: float) -> list[dict]:
    """Fallback: estimate word timings by dividing duration equally."""
    words = text.split()
    if not words:
        return []
    duration_ms = duration_seconds * 1000
    word_duration = duration_ms / len(words)
    return [
        {
            "word": word,
            "start": i * word_duration / 1000,
            "end": (i + 1) * word_duration / 1000,
        }
        for i, word in enumerate(words)
    ]


def generate_subtitles(
    ctx: PipelineContext, whisper=None
) -> PipelineContext:
    """Step 4: Generate word-level subtitle timings via Whisper or estimation."""
    logger.info("[4/5] Generating subtitles...")

    if ctx.voice is None:
        raise RuntimeError("Voice must be generated before subtitles (step 2 missing)")

    # Try Whisper for real timestamps only if OpenAI key is available
    raw_words = []
    if _has_openai_key():
        try:
            if whisper is None:
                from src.services.whisper_svc import WhisperService
                whisper = WhisperService()
            raw_words = whisper.transcribe_with_timestamps(
                ctx.voice.audio_path, ctx.language
            )
        except Exception as e:
            logger.warning(f"  Whisper failed ({e}), falling back to estimation")
    else:
        logger.info("  No OpenAI key — skipping Whisper, using estimated timestamps")

    # Fallback to estimation if Whisper returned nothing
    if not raw_words and ctx.script:
        logger.info("  Using estimated word timings (fallback)")
        raw_words = _estimate_word_timings(
            ctx.script.text, ctx.voice.duration_seconds
        )

    # Save raw timestamps
    ts_path = os.path.join(ctx.work_dir, "timestamps.json")
    with open(ts_path, "w", encoding="utf-8") as f:
        json.dump(raw_words, f, ensure_ascii=False, indent=2)

    # Convert to WordTiming objects
    word_timings = [
        WordTiming(
            word=w["word"].strip(),
            start_ms=int(w["start"] * 1000),
            end_ms=int(w["end"] * 1000),
        )
        for w in raw_words
        if w.get("word", "").strip()
    ]

    # Group words into subtitle display groups
    groups = []
    for i in range(0, len(word_timings), WORDS_PER_GROUP):
        chunk = word_timings[i : i + WORDS_PER_GROUP]
        groups.append(
            SubtitleGroup(
                words=chunk,
                start_ms=chunk[0].start_ms,
                end_ms=chunk[-1].end_ms,
            )
        )

    ctx.subtitles = SubtitlesResult(
        groups=groups,
        word_timings=word_timings,
    )

    logger.info(
        f"  ✓ Subtitles generated ({len(word_timings)} words, {len(groups)} groups)"
    )
    return ctx
