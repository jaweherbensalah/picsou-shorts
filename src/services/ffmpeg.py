import subprocess
import shutil
import logging

logger = logging.getLogger(__name__)


def check_ffmpeg():
    """Verify FFmpeg is installed and accessible."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError(
            "FFmpeg not found in PATH. Install it:\n"
            "  Linux:   apt install ffmpeg\n"
            "  macOS:   brew install ffmpeg\n"
            "  Windows: choco install ffmpeg"
        )
    if not shutil.which("ffprobe"):
        raise RuntimeError("ffprobe not found in PATH. Install FFmpeg with all tools.")


def get_audio_duration(audio_path: str) -> float:
    """Get audio duration in seconds using ffprobe."""
    result = subprocess.run(
        [
            "ffprobe", "-v", "quiet",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            audio_path,
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {result.stderr}")
    return float(result.stdout.strip())


def convert_to_wav(input_path: str, output_path: str) -> str:
    """Convert audio file to mono 16kHz WAV for analysis."""
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", input_path,
            "-ar", "16000", "-ac", "1", "-f", "wav",
            output_path,
        ],
        capture_output=True,
        check=True,
    )
    return output_path


def assemble_video(
    frames_dir: str,
    audio_path: str,
    output_path: str,
    fps: int = 30,
) -> str:
    """Assemble JPEG frames + audio into an MP4 video."""
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(fps),
        "-i", f"{frames_dir}/frame_%05d.jpg",
        "-i", audio_path,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        output_path,
    ]
    logger.info("Assembling video with FFmpeg...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg assembly failed:\n{result.stderr[-1000:]}")
    logger.info(f"Video assembled: {output_path}")
    return output_path
