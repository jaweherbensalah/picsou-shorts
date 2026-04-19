#!/usr/bin/env python3
"""Picsou Shorts — AI-powered short video generator.

Usage:
    python -m src.main --prompt "Explique pourquoi il ne faut jamais prêter d'argent"
    python generate.py --prompt "Donne ton avis sur les cryptomonnaies"
"""

import sys
import logging

import click
from dotenv import load_dotenv

from src.pipeline import run_pipeline
from src.services.ffmpeg import check_ffmpeg


@click.command()
@click.option(
    "--prompt", "-p", required=True, help="Text prompt for video generation"
)
@click.option("--voice", "-v", default=None, help="TTS voice (default: onyx)")
@click.option(
    "--provider", default=None, help="LLM provider: anthropic | openai | google"
)
@click.option("--output", "-o", default="./output", help="Output directory")
@click.option(
    "--work-dir", default=None, help="Working directory for intermediate files"
)
@click.option(
    "--from-step",
    default=1,
    type=click.IntRange(1, 5),
    help="Resume pipeline from step N (1-5)",
)
@click.option("--keep-temp", is_flag=True, help="Keep temporary files after generation")
@click.option("--language", "-l", default="fr", help="Language (default: fr)")
@click.option("--verbose", is_flag=True, help="Enable debug logging")
def cli(prompt, voice, provider, output, work_dir, from_step, keep_temp, language, verbose):
    """Picsou Shorts — Generate AI-powered short videos featuring Uncle Scrooge."""

    load_dotenv()

    log_level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )

    # Verify prerequisites
    try:
        check_ffmpeg()
    except RuntimeError as e:
        click.echo(f"❌ {e}", err=True)
        sys.exit(1)

    try:
        ctx = run_pipeline(
            prompt=prompt,
            output_dir=output,
            work_dir=work_dir,
            from_step=from_step,
            language=language,
            voice=voice,
            provider=provider,
            keep_temp=keep_temp,
        )

        if ctx.output:
            click.echo(f"\n✅ Video generated: {ctx.output.video_path}")
        else:
            click.echo("\n❌ Pipeline completed but no video was produced", err=True)
            sys.exit(1)

    except KeyboardInterrupt:
        click.echo("\n\n⚠️  Pipeline interrupted by user", err=True)
        sys.exit(130)
    except Exception as e:
        logging.getLogger(__name__).debug("Pipeline error", exc_info=True)
        click.echo(f"\n❌ Pipeline failed: {e}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    cli()
