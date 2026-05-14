"""TDD tests for LM reasonability fix (Phase 2.2)."""
from unittest.mock import patch, MagicMock

import pytest


class TestLMReasonability:
    """Verify LM reasonability extraction and safe fallback."""

    def test_extracts_float_from_verbose_response(self):
        """Extract float when LLM wraps output with extra text."""
        with patch("httpx.post") as mock_post:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {
                "choices": [{"message": {"content": "我认为这个文本的分数是0.65"}}]
            }
            mock_post.return_value = mock_resp

            from voice_core.src.scoring.lm_reasonability import compute_lm_reasonability
            result = compute_lm_reasonability("测试文本")
            assert result == pytest.approx(0.65, abs=0.01), f"Expected 0.65, got {result}"

    def test_extracts_float_from_bare_number(self):
        """Extract plain float from LLM response."""
        with patch("httpx.post") as mock_post:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {
                "choices": [{"message": {"content": "0.42"}}]
            }
            mock_post.return_value = mock_resp

            from voice_core.src.scoring.lm_reasonability import compute_lm_reasonability
            result = compute_lm_reasonability("测试")
            assert result == pytest.approx(0.42, abs=0.01)

    def test_non_numeric_response_falls_back(self):
        """When LLM returns non-numeric text, fall back to 0.5."""
        with patch("httpx.post") as mock_post:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {
                "choices": [{"message": {"content": "无法评估"}}]
            }
            mock_post.return_value = mock_resp

            from voice_core.src.scoring.lm_reasonability import compute_lm_reasonability
            result = compute_lm_reasonability("测试")
            assert result == pytest.approx(0.5, abs=0.01), (
                f"Expected fallback 0.5 for non-numeric response, got {result}"
            )

    def test_http_error_falls_back(self):
        """When httpx raises, fall back to 0.5."""
        with patch("httpx.post", side_effect=Exception("Connection refused")):
            from voice_core.src.scoring.lm_reasonability import compute_lm_reasonability
            result = compute_lm_reasonability("测试文本")
            assert result == pytest.approx(0.5, abs=0.01), (
                f"Expected fallback 0.5 on HTTP error, got {result}"
            )

    def test_empty_text_returns_zero(self):
        """Empty text should return 0.0 without making HTTP call."""
        from voice_core.src.scoring.lm_reasonability import compute_lm_reasonability
        assert compute_lm_reasonability("") == 0.0
        assert compute_lm_reasonability("   ") == 0.0
