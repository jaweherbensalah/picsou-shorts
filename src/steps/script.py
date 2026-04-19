import json
import os
import logging
from pathlib import Path

from src.services.llm import LLMService
from src.types.pipeline import PipelineContext, ScriptResult

logger = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).parent.parent / "prompts"


def _load_prompt(filename: str) -> str:
    return (PROMPTS_DIR / filename).read_text(encoding="utf-8")


def _parse_json(text: str) -> dict | None:
    """Extract JSON from LLM response, handling markdown code blocks."""
    text = text.strip()
    # Strip markdown code fences
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        text = text.rsplit("```", 1)[0].strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to find JSON object in text
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0 and end > start:
            try:
                return json.loads(text[start:end])
            except json.JSONDecodeError:
                pass
    return None


def generate_script(
    ctx: PipelineContext, llm: LLMService | None = None
) -> PipelineContext:
    """Step 1: Generate a Picsou monologue script from the user prompt."""
    logger.info("[1/5] Generating script...")

    if llm is None:
        llm = LLMService()

    system_prompt = _load_prompt("script_system.txt")
    user_template = _load_prompt("script_user.txt")
    user_prompt = user_template.replace("{{PROMPT}}", ctx.prompt)
    user_prompt = user_prompt.replace("{{LANGUAGE}}", ctx.language)

    last_valid = None

    for attempt in range(3):
        response = llm.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.8,
            max_tokens=1024,
        )

        data = _parse_json(response)
        if data is None:
            logger.warning(f"  Attempt {attempt+1}: Invalid JSON, retrying...")
            continue

        script_text = data.get("script", "")
        word_count = len(script_text.split())
        last_valid = (data, script_text, word_count)

        if 80 <= word_count <= 200:
            break
        logger.warning(
            f"  Attempt {attempt+1}: Word count {word_count} outside [80-200], retrying..."
        )
    else:
        if last_valid is None:
            raise RuntimeError("Failed to generate a valid script after 3 attempts")

    data, script_text, word_count = last_valid

    if not (80 <= word_count <= 200):
        logger.warning(f"  Using script with {word_count} words (outside ideal range)")

    ctx.script = ScriptResult(
        text=script_text,
        background_description=data.get(
            "background_description", "Fond doré luxueux avec des pièces d'or"
        ),
        mood=data.get("mood", "sarcastique"),
        word_count=word_count,
    )

    # Save intermediate result
    script_path = os.path.join(ctx.work_dir, "script.json")
    with open(script_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    logger.info(f"  ✓ Script generated ({word_count} words, mood: {ctx.script.mood})")
    return ctx
