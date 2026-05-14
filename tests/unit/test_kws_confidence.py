"""TDD tests for KWS confidence heuristic (Phase 3.1)."""
import numpy as np
from unittest.mock import MagicMock

import pytest


class TestKWSConfidence:
    """Verify KWS confidence ramps up with consecutive detections."""

    @pytest.fixture
    def spotter(self):
        """Create a KeywordSpotter with mocked sherpa-onnx internals."""
        from voice_core.src.kws.spotter import KeywordSpotter
        ks = KeywordSpotter()
        ks._loaded = True
        # Mock the internal sherpa-onnx spotter
        mock_inner = MagicMock()
        mock_inner.is_ready.return_value = False
        ks._spotter = mock_inner
        ks._stream = MagicMock()
        return ks

    def test_confidence_not_always_one(self, spotter):
        """First detection should have confidence < 1.0."""
        spotter._spotter.get_result.return_value = "大米大米"
        spotter._spotter.is_ready.return_value = False
        # Feed some audio to trigger detection
        detected, confidence = spotter.detect([0.1] * 512)
        assert detected
        assert confidence < 1.0, f"First detection confidence {confidence} should be < 1.0"

    def test_confidence_increases_with_consecutive_detections(self, spotter):
        """Multiple consecutive detections should increase confidence."""
        spotter._spotter.get_result.return_value = "大米大米"
        spotter._spotter.is_ready.return_value = False

        confidences = []
        for _ in range(4):
            detected, conf = spotter.detect([0.1] * 512)
            if detected:
                confidences.append(conf)

        assert len(confidences) >= 2, "Need at least 2 detections to compare"
        assert confidences[-1] > confidences[0], (
            f"Last confidence {confidences[-1]} should exceed first {confidences[0]}"
        )

    def test_non_detection_decreases_count(self, spotter):
        """Non-detection should decrement consecutive count."""
        # First, accumulate some detections
        spotter._spotter.get_result.return_value = "大米大米"
        spotter._spotter.is_ready.return_value = False
        for _ in range(3):
            spotter.detect([0.1] * 512)

        # Then return empty result (non-detection)
        spotter._spotter.get_result.return_value = ""
        spotter._spotter.is_ready.return_value = False
        spotter.detect([0.1] * 512)

        # Next detection should start lower again
        spotter._spotter.get_result.return_value = "大米大米"
        detected, confidence = spotter.detect([0.1] * 512)
        assert confidence < 1.0, (
            f"After a non-detection, confidence {confidence} should be lowered"
        )

    def test_reset_clears_consecutive_count(self, spotter):
        """reset() should clear consecutive detection counter."""
        spotter._spotter.get_result.return_value = "大米大米"
        spotter._spotter.is_ready.return_value = False
        for _ in range(4):
            spotter.detect([0.1] * 512)

        spotter.reset()
        spotter._spotter.get_result.return_value = "大米大米"
        detected, confidence = spotter.detect([0.1] * 512)
        assert confidence < 0.6, (
            f"After reset, confidence {confidence} should be low (first detection)"
        )
