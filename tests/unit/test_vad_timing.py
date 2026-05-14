"""TDD tests for VAD wall-clock timing fix (Phase 1.2)."""
import time
from unittest.mock import MagicMock, patch

import pytest
from voice_core.src.vad.detector import VADDetector


class TestVADTiming:
    """Verify VAD uses wall-clock time for timeouts, not frame counts."""

    @pytest.fixture
    def detector(self):
        d = VADDetector()
        d._loaded = True
        d._detector = MagicMock()
        d._detector.accept_waveform.return_value = None
        return d

    def test_silence_timeout_when_deadline_passed(self, detector):
        """is_speech_timeout returns True after silence_timeout has elapsed."""
        detector._silence_start = 100.0
        with patch.object(time, "monotonic", return_value=100.0 + detector.silence_timeout + 0.01):
            assert detector.is_speech_timeout()

    def test_silence_timeout_not_before_deadline(self, detector):
        """is_speech_timeout returns False before silence_timeout elapses."""
        detector._silence_start = 100.0
        with patch.object(time, "monotonic", return_value=100.0 + detector.silence_timeout - 0.01):
            assert not detector.is_speech_timeout()

    def test_max_duration_when_deadline_passed(self, detector):
        """is_max_duration returns True when max speech duration exceeded."""
        detector._speech_start = 100.0
        with patch.object(time, "monotonic", return_value=100.0 + detector.max_speech_duration_sec + 0.01):
            assert detector.is_max_duration()

    def test_no_timeout_when_timestamp_zero(self, detector):
        """When timestamps are 0.0 (never set), no timeout fires."""
        detector._silence_start = 0.0
        detector._speech_start = 0.0
        assert not detector.is_speech_timeout()
        assert not detector.is_max_duration()

    def test_reset_clears_timestamps(self, detector):
        """reset() clears all wall-clock timestamps."""
        detector._silence_start = 10.0
        detector._speech_start = 10.0
        detector.reset()
        assert detector._silence_start == 0.0
        assert detector._speech_start == 0.0
        assert not detector.is_speech_timeout()
        assert not detector.is_max_duration()

    def test_process_sets_speech_start(self, detector):
        """process() sets _speech_start on speech detection."""
        detector._detector.is_speech_detected.return_value = True
        detector.process([0.1] * 512)
        assert detector._speech_start > 0.0
        assert detector._silence_start == 0.0  # Reset in speech branch

    def test_process_sets_silence_start(self, detector):
        """process() sets _silence_start on silence."""
        detector._detector.is_speech_detected.return_value = False
        detector.process([0.0] * 512)
        assert detector._silence_start > 0.0
        assert detector._speech_start == 0.0
