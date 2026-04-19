import os
import logging

logger = logging.getLogger(__name__)


class TTSService:
    """Multi-provider TTS client.

    Providers:
    - openai: OpenAI TTS (paid, high quality)
      Voices: onyx (grave), fable (expressive), nova (female), echo (neutral)
    - gtts: Google Text-to-Speech (free, decent quality)
      No voice selection — uses default French voice.
    """

    def __init__(self, voice: str | None = None, provider: str | None = None):
        self.provider = provider or os.getenv("TTS_PROVIDER") or self._detect_provider()
        self.voice = voice or os.getenv("TTS_VOICE", "onyx")
        logger.info(f"TTS provider: {self.provider}")

    @staticmethod
    def _detect_provider() -> str:
        if os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_API_KEY") != "sk-...":
            return "openai"
        return "gtts"

    def generate(self, text: str, output_path: str) -> str:
        if self.provider == "openai":
            return self._generate_openai(text, output_path)
        elif self.provider == "gtts":
            return self._generate_gtts(text, output_path)
        else:
            raise ValueError(f"Unknown TTS provider: {self.provider}")

    def _generate_openai(self, text: str, output_path: str) -> str:
        from openai import OpenAI

        logger.info(f"Generating TTS with OpenAI voice '{self.voice}' ({len(text)} chars)")
        client = OpenAI()
        response = client.audio.speech.create(
            model="tts-1-hd",
            voice=self.voice,
            input=text,
            response_format="mp3",
        )
        response.stream_to_file(output_path)
        logger.info(f"Audio saved to {output_path}")
        return output_path

    def _generate_gtts(self, text: str, output_path: str) -> str:
        from gtts import gTTS

        logger.info(f"Generating TTS with gTTS (free) ({len(text)} chars)")
        tts = gTTS(text=text, lang="fr", slow=False)
        tts.save(output_path)
        logger.info(f"Audio saved to {output_path}")
        return output_path
