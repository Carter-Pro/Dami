from __future__ import annotations
"""Audio quality estimation: SNR, noise level, clipping detection."""
import math
from enum import Enum

_noise_floor_rms: float = 0.0


class NoiseLevel(Enum):
    QUIET = "quiet"
    MODERATE = "moderate"
    LOUD = "loud"


def calibrate_noise_floor(samples: list[float]) -> None:
    """Calibrate background noise floor from idle audio samples."""
    global _noise_floor_rms
    if not samples:
        return
    n = len(samples)
    mean_val = sum(samples) / n
    variance = sum((s - mean_val) ** 2 for s in samples) / n
    _noise_floor_rms = math.sqrt(variance) if variance > 0 else 0.0


def estimate_audio_quality(samples: list[float]) -> dict[str, float | str]:
    if not samples:
        return {"snr_db": 30.0, "noise_level": NoiseLevel.QUIET.value, "clipping_detected": False}
    n = len(samples)
    mean_val = sum(samples) / n
    variance = sum((s - mean_val) ** 2 for s in samples) / n
    rms = math.sqrt(variance) if variance > 0 else 0.0

    # Use calibrated noise floor for real SNR, fall back to pseudo-SNR
    if rms <= 0:
        snr_db = 0.0
    elif _noise_floor_rms > 0:
        snr_db = 20 * math.log10(rms / _noise_floor_rms)
    else:
        snr_db = 20 * math.log10(rms / 32768.0) + 96
    snr_db = max(0.0, min(snr_db, 60.0))

    if snr_db > 30:
        noise = NoiseLevel.QUIET
    elif snr_db > 15:
        noise = NoiseLevel.MODERATE
    else:
        noise = NoiseLevel.LOUD

    max_abs = max(abs(s) for s in samples) if samples else 0
    clipping = max_abs > 32760

    quality = min(snr_db / 40.0, 1.0)

    return {
        "snr_db": round(snr_db, 1),
        "noise_level": noise.value,
        "clipping_detected": clipping,
        "quality_score": round(quality, 3),
    }
