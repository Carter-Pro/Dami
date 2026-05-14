"""TDD tests for confirmation timeout fix (Phase 3.3)."""
import time
from unittest.mock import MagicMock, patch

import pytest


class TestConfirmation:
    """Verify confirmation respects timeout_sec and plays TTS prompt."""

    @pytest.fixture
    def mocks(self):
        tts = MagicMock()
        tts.synthesize.return_value = [b"audio_chunk"]
        audio_out = MagicMock()
        return tts, audio_out

    def test_timeout_respects_parameter(self, mocks):
        """timeout_sec should control how long confirmation waits, not capped at 0.5s."""
        tts, audio_out = mocks

        from voice_core.src.correction.confirmation import request_confirmation

        with patch.object(time, "sleep") as mock_sleep:
            request_confirmation("测试文本", tts, audio_out, timeout_sec=3.0)
            # After fix: sleep should be called with 3.0, not min(3.0, 0.5)=0.5
            call_arg = mock_sleep.call_args[0][0] if mock_sleep.called else None
            assert call_arg is not None, "sleep should be called"
            assert call_arg == pytest.approx(3.0, abs=0.1), (
                f"sleep should be called with timeout_sec=3.0, got {call_arg}"
            )

    def test_tts_prompt_is_played(self, mocks):
        """TTS prompt should be synthesized and written to audio output."""
        tts, audio_out = mocks

        from voice_core.src.correction.confirmation import request_confirmation

        with patch.object(time, "sleep"):
            result = request_confirmation("测试文本", tts, audio_out, timeout_sec=1.0)

        tts.synthesize.assert_called_once()
        audio_out.write.assert_called()
        assert result is True, "Default should return True on timeout"
