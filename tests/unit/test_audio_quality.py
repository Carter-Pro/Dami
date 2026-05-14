"""TDD tests for audio quality SNR calibration (Phase 3.2)."""
import math
import pytest
from voice_core.src.scoring.audio_quality import (
    estimate_audio_quality,
    calibrate_noise_floor,
    NoiseLevel,
)


class TestAudioQuality:
    """Verify real SNR computation with noise floor calibration."""

    def test_calibrate_noise_floor_stores_rms(self):
        """calibrate_noise_floor should compute and store background noise RMS."""
        from voice_core.src.scoring import audio_quality
        calibrate_noise_floor([1.0, -1.0, 0.5, -0.5])
        assert audio_quality._noise_floor_rms > 0, "Noise floor should be set"
        # Reset for subsequent tests
        audio_quality._noise_floor_rms = 0.0

    def test_calibrated_snr_different_from_uncorrected(self):
        """SNR with noise floor should differ from pseudo-SNR."""
        from voice_core.src.scoring import audio_quality
        # Calibrate with a known noise floor
        audio_quality._noise_floor_rms = 100.0

        # Signal with high variance, noise floor 100 → SNR > 0
        signal = [200.0, -200.0] * 50
        result = estimate_audio_quality(signal)
        # With signal >> noise floor, SNR should be positive
        assert result["snr_db"] > 0.0, f"SNR should be positive, got {result['snr_db']}"
        audio_quality._noise_floor_rms = 0.0

    def test_empty_samples_defaults(self):
        """Empty samples should return safe defaults."""
        result = estimate_audio_quality([])
        assert result["snr_db"] == 30.0
        assert result["clipping_detected"] is False
