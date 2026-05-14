"""Raw audio I/O stream: read PCM 16kHz mono int16, write PCM 22050Hz mono float32."""
import logging
import struct
from collections.abc import Generator
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)


class AudioInputStream:
    """Read PCM audio from microphone at 16kHz mono int16."""

    def __init__(self, device_index: int = 0, sample_rate: int = 16000, chunk_size: int = 512) -> None:
        self.device_index = device_index
        self.sample_rate = sample_rate
        self.chunk_size = chunk_size
        self._stream: Any = None

    def open(self) -> None:
        try:
            import sounddevice as sd

            self._stream = sd.InputStream(
                device=self.device_index,
                samplerate=self.sample_rate,
                channels=1,
                dtype="int16",
                blocksize=self.chunk_size,
            )
            self._stream.start()
            logger.info("audio_input_opened", extra={"device": self.device_index, "sr": self.sample_rate})
        except Exception as e:
            logger.warning("audio_input_open_failed", extra={"device": self.device_index, "error": str(e)})
            self._stream = None

    _read_count = 0
    _warn_threshold = 0  # Next read count at which to emit a warning

    def read(self) -> bytes:
        if self._stream is None:
            AudioInputStream._read_count += 1
            count = AudioInputStream._read_count
            # Emit warnings at logarithmically-spaced intervals
            if count > AudioInputStream._warn_threshold:
                if count == 1:
                    logger.warning("audio_input_stream_none_fallback")
                else:
                    logger.warning("audio_input_stream_none_persists", extra={"count": count})
                # Next threshold: double the current, minimum step of 1
                AudioInputStream._warn_threshold = max(count * 2, count + 1)
            return b"\x00" * (self.chunk_size * 2)
        AudioInputStream._read_count += 1
        data, _ = self._stream.read(self.chunk_size)
        raw = data.tobytes() if hasattr(data, "tobytes") else bytes(data)
        if AudioInputStream._read_count % 100 == 0:
            byte_count = len(raw)
            n_shorts = min(byte_count // 2, self.chunk_size)
            vals = struct.unpack(f"<{n_shorts}h", raw[:n_shorts * 2]) if n_shorts > 0 else []
            peak = max(abs(v) for v in vals) / 32768.0 if vals else 0
            logger.debug("audio_input_read", extra={"count": AudioInputStream._read_count, "peak": round(peak, 4)})
        return raw

    def close(self) -> None:
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None


class AudioOutputStream:
    """Write PCM audio to speaker at 22050Hz mono float32."""

    def __init__(self, device_index: int = 0, sample_rate: int = 22050) -> None:
        self.device_index = device_index
        self.sample_rate = sample_rate
        self._stream: Any = None

    def open(self) -> None:
        try:
            import sounddevice as sd

            self._stream = sd.OutputStream(
                device=self.device_index,
                samplerate=self.sample_rate,
                channels=1,
                dtype="float32",
            )
            self._stream.start()
            logger.debug("audio_output_opened", extra={"device": self.device_index, "sr": self.sample_rate})
        except Exception as e:
            logger.warning("audio_output_open_failed", extra={"device": self.device_index, "error": str(e)})
            self._stream = None

    _write_count = 0

    def write(self, data: bytes) -> None:
        if self._stream is None:
            AudioOutputStream._write_count += 1
            if AudioOutputStream._write_count == 1:
                logger.debug("audio_output_stream_none_skip")
            return
        AudioOutputStream._write_count += 1
        if AudioOutputStream._write_count % 10 == 0:
            logger.debug("audio_output_write", extra={"count": AudioOutputStream._write_count, "bytes": len(data)})
        arr = np.frombuffer(data, dtype=np.float32)
        self._stream.write(arr)

    def close(self) -> None:
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
