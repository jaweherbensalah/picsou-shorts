import logging

from openai import OpenAI

logger = logging.getLogger(__name__)


class WhisperService:
    """OpenAI Whisper client for word-level timestamp extraction."""

    def __init__(self):
        self.client = OpenAI()

    def transcribe_with_timestamps(
        self, audio_path: str, language: str = "fr"
    ) -> list[dict]:
        logger.info(f"Transcribing {audio_path} with Whisper (lang={language})")
        with open(audio_path, "rb") as f:
            result = self.client.audio.transcriptions.create(
                model="whisper-1",
                file=f,
                response_format="verbose_json",
                timestamp_granularities=["word"],
                language=language,
            )

        words = []
        if hasattr(result, "words") and result.words:
            for w in result.words:
                if isinstance(w, dict):
                    words.append(w)
                else:
                    words.append(
                        {"word": w.word, "start": w.start, "end": w.end}
                    )

        logger.info(f"Got timestamps for {len(words)} words")
        return words
