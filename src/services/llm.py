import os
import time
import re
import logging

logger = logging.getLogger(__name__)


class LLMService:
    """Multi-provider LLM client supporting Anthropic, OpenAI, and Google.

    Provider selection:
    - google: Google Gemini 2.0 Flash (free tier, fast, good French creative text)
    - anthropic: Claude Sonnet (paid, excellent quality)
    - openai: GPT-4o (paid, very good quality)

    Auto-detection picks the first provider whose API key is present in .env.
    """

    def __init__(self, provider: str | None = None):
        self.provider = provider or os.getenv("LLM_PROVIDER") or self._detect_provider()
        self._init_client()

    @staticmethod
    def _detect_provider() -> str:
        if os.getenv("GOOGLE_AI_API_KEY") and os.getenv("GOOGLE_AI_API_KEY") != "AI...":
            return "google"
        if os.getenv("ANTHROPIC_API_KEY") and os.getenv("ANTHROPIC_API_KEY") != "sk-ant-...":
            return "anthropic"
        if os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_API_KEY") != "sk-...":
            return "openai"
        raise RuntimeError(
            "No valid API key found. Set GOOGLE_AI_API_KEY, ANTHROPIC_API_KEY, or OPENAI_API_KEY in .env"
        )

    def _init_client(self):
        if self.provider == "anthropic":
            import anthropic
            self.client = anthropic.Anthropic()
        elif self.provider == "openai":
            import openai
            self.client = openai.OpenAI()
        elif self.provider == "google":
            from google import genai
            self.client = genai.Client(api_key=os.getenv("GOOGLE_AI_API_KEY"))
        else:
            raise ValueError(f"Unknown LLM provider: {self.provider}")
        logger.info(f"LLM provider: {self.provider}")

    @staticmethod
    def _extract_retry_delay(error_msg: str) -> int | None:
        """Extract the API-suggested retry delay from a 429 error message."""
        match = re.search(r'retry in (\d+)', str(error_msg))
        if match:
            return int(match.group(1))
        return None

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.8,
        max_tokens: int = 1024,
    ) -> str:
        """Generate text with retry logic and exponential backoff.

        On 429 (rate limit) errors, respects the API-suggested retry delay
        instead of using a fixed backoff, which avoids wasting retries.
        """
        last_error = None
        for attempt in range(3):
            try:
                return self._call(system_prompt, user_prompt, temperature, max_tokens)
            except Exception as e:
                last_error = e
                # Use API-suggested delay for rate limits, otherwise exponential backoff
                suggested = self._extract_retry_delay(str(e))
                wait = suggested if suggested else 2 ** attempt
                logger.warning(f"LLM call failed (attempt {attempt+1}/3): {e}, retrying in {wait}s...")
                time.sleep(wait)
        raise RuntimeError(f"LLM generation failed after 3 attempts: {last_error}")

    def _call(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> str:
        if self.provider == "anthropic":
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
            )
            return response.content[0].text

        elif self.provider == "openai":
            response = self.client.chat.completions.create(
                model="gpt-4o",
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            return response.choices[0].message.content

        elif self.provider == "google":
            # gemini-2.0-flash: free tier, fast, good for creative French text.
            # New google-genai SDK (replaces deprecated google-generativeai).
            from google.genai import types
            response = self.client.models.generate_content(
                model="gemini-2.0-flash",
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                ),
            )
            return response.text
