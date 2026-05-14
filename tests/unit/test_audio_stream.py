"""Unit tests for AudioInputStream — silent failure warnings and behavior."""
import logging
from unittest.mock import MagicMock, patch

from voice_core.src.audio.stream import AudioInputStream


class TestAudioInputStreamRead:
    """Tests for read() when stream is None (silent failure mode)."""

    def test_read_returns_zeros_when_stream_is_none(self):
        stream = AudioInputStream(chunk_size=512)
        stream._stream = None
        AudioInputStream._read_count = 0
        AudioInputStream._warn_threshold = 0
        result = stream.read()
        assert isinstance(result, bytes)
        assert len(result) == 1024  # 512 int16 samples = 1024 bytes
        assert all(b == 0 for b in result)

    def test_read_logs_warning_when_stream_is_none(self, caplog):
        stream = AudioInputStream(chunk_size=512)
        stream._stream = None
        AudioInputStream._read_count = 0
        AudioInputStream._warn_threshold = 0
        with caplog.at_level(logging.WARNING):
            stream.read()
        assert "audio_input_stream_none_fallback" in caplog.text

    def test_read_warning_is_rate_limited(self, caplog):
        stream = AudioInputStream(chunk_size=512)
        stream._stream = None
        AudioInputStream._read_count = 0
        AudioInputStream._warn_threshold = 0
        with caplog.at_level(logging.WARNING):
            for _ in range(50):
                stream.read()
        # Warnings should be rate-limited (at 1, 2, 4, 8, 16, 32, 64...)
        warning_count = caplog.text.count("audio_input_stream_none")
        assert warning_count <= 8, \
            f"Expected <=8 warnings for 50 reads, got {warning_count}"

    def test_read_returns_data_when_stream_is_valid(self):
        stream = AudioInputStream(chunk_size=512)
        mock_sd_stream = MagicMock()
        import numpy as np
        mock_sd_stream.read.return_value = (np.ones(512, dtype=np.int16), None)
        stream._stream = mock_sd_stream
        AudioInputStream._read_count = 0
        result = stream.read()
        assert isinstance(result, bytes)
        assert len(result) == 1024

    @patch("sounddevice.InputStream")
    def test_open_failure_sets_stream_to_none(self, mock_input_stream):
        mock_input_stream.side_effect = RuntimeError("No microphone found")
        stream = AudioInputStream(device_index=3)
        stream.open()
        assert stream._stream is None

    @patch("sounddevice.InputStream")
    def test_open_success_sets_stream(self, mock_input_stream):
        mock_stream = MagicMock()
        mock_input_stream.return_value = mock_stream
        stream = AudioInputStream(device_index=0)
        stream.open()
        assert stream._stream is not None
        assert stream._stream is mock_stream
