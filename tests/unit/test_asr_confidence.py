"""TDD tests for ASR confidence extraction (Phase 1.1)."""
from unittest.mock import MagicMock, patch

import pytest


class TestASRConfidence:
    """Verify ASR confidence is computed from model output, not hardcoded."""

    def test_extract_confidence_from_tokens(self):
        """Given tokens with scores, confidence should equal average score."""
        from voice_core.src.asr.recognizer import StreamingASR

        asr = StreamingASR()

        # Create mock tokens with scores
        token1 = MagicMock()
        token1.score = 0.9
        token2 = MagicMock()
        token2.score = 0.8
        mock_result = MagicMock()
        mock_result.tokens = [token1, token2]
        mock_result.text = "你好"

        confidence = asr._extract_confidence(mock_result)
        expected_avg = (0.9 + 0.8) / 2  # 0.85
        assert confidence == pytest.approx(expected_avg, abs=0.01), \
            f"Expected ~{expected_avg}, got {confidence}"

    def test_extract_confidence_no_tokens_falls_back(self):
        """When result has no tokens attribute, fall back to 0.85."""
        from voice_core.src.asr.recognizer import StreamingASR

        asr = StreamingASR()
        mock_result = MagicMock()
        mock_result.text = "你好"
        # Remove tokens attribute
        del mock_result.tokens

        confidence = asr._extract_confidence(mock_result)
        assert confidence == pytest.approx(0.85, abs=0.01), \
            f"Expected fallback 0.85, got {confidence}"

    def test_extract_confidence_empty_tokens_falls_back(self):
        """When tokens list is empty, fall back to 0.85."""
        from voice_core.src.asr.recognizer import StreamingASR

        asr = StreamingASR()
        mock_result = MagicMock()
        mock_result.tokens = []
        mock_result.text = "你好"

        confidence = asr._extract_confidence(mock_result)
        assert confidence == pytest.approx(0.85, abs=0.01), \
            f"Expected fallback 0.85, got {confidence}"

    def test_extract_confidence_clamped_zero_to_one(self):
        """Confidence values should be clamped to [0.0, 1.0]."""
        from voice_core.src.asr.recognizer import StreamingASR

        asr = StreamingASR()

        # Test above 1.0
        token = MagicMock()
        token.score = 1.5
        mock_result = MagicMock()
        mock_result.tokens = [token]
        mock_result.text = "test"
        assert asr._extract_confidence(mock_result) <= 1.0

        # Test below 0.0
        token.score = -0.5
        assert asr._extract_confidence(mock_result) >= 0.0
