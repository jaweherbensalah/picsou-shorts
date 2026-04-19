import wave
import logging

import numpy as np

from src.services.ffmpeg import convert_to_wav

logger = logging.getLogger(__name__)


def get_amplitude_per_frame(audio_path: str, fps: int = 30) -> list[float]:
    """Extract RMS amplitude for each video frame from an audio file."""
    # Convert to WAV (mono, 16kHz) if not already WAV
    if not audio_path.endswith(".wav"):
        wav_path = audio_path.rsplit(".", 1)[0] + "_analysis.wav"
        convert_to_wav(audio_path, wav_path)
    else:
        wav_path = audio_path

    with wave.open(wav_path, "rb") as wf:
        sample_rate = wf.getframerate()
        n_channels = wf.getnchannels()
        sample_width = wf.getsampwidth()
        n_frames = wf.getnframes()
        raw_data = wf.readframes(n_frames)

    if sample_width == 2:
        dtype = np.int16
    elif sample_width == 4:
        dtype = np.int32
    else:
        dtype = np.uint8

    samples = np.frombuffer(raw_data, dtype=dtype).astype(np.float64)

    # Take first channel if stereo
    if n_channels > 1:
        samples = samples[::n_channels]

    # Normalize to [-1, 1]
    max_val = float(np.iinfo(dtype).max)
    samples = samples / max_val

    # Calculate RMS per frame
    samples_per_frame = int(sample_rate / fps)
    amplitudes = []

    for i in range(0, len(samples), samples_per_frame):
        chunk = samples[i : i + samples_per_frame]
        if len(chunk) == 0:
            break
        rms = float(np.sqrt(np.mean(chunk**2)))
        amplitudes.append(rms)

    logger.info(f"Extracted {len(amplitudes)} amplitude values at {fps} FPS")
    return amplitudes


def compute_adaptive_threshold(amplitudes: list[float], factor: float = 0.6) -> float:
    """Compute adaptive threshold based on mean amplitude."""
    if not amplitudes:
        return 0.0
    mean_amp = sum(amplitudes) / len(amplitudes)
    threshold = mean_amp * factor
    logger.info(
        f"Adaptive threshold: {threshold:.6f} (mean={mean_amp:.6f}, factor={factor})"
    )
    return threshold


def get_mouth_states(
    amplitudes: list[float], threshold: float | None = None
) -> list[bool]:
    """Return list of booleans: True = mouth open, False = mouth closed."""
    if threshold is None:
        threshold = compute_adaptive_threshold(amplitudes)
    return [amp > threshold for amp in amplitudes]
