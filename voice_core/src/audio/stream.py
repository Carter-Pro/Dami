"""Raw audio I/O stream: read PCM 16kHz mono int16, write PCM 22050Hz mono float32."""
import logging
from collections.abc import Generator
from typing import Any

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
        except Exception:
            logger.warning("sounddevice_unavailable", extra={"device": self.device_index})
            self._stream = None

    def read(self) -> bytes:
        if self._stream is None:
            return b"\x00" * (self.chunk_size * 2)
        data, _ = self._stream.read(self.chunk_size)
        return data.tobytes() if hasattr(data, "tobytes") else bytes(data)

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
            logger.info("audio_output_opened", extra={"device": self.device_index, "sr": self.sample_rate})
        except Exception:
            logger.warning("sounddevice_unavailable", extra={"device": self.device_index})
            self._stream = None

    def write(self, data: bytes) -> None:
        if self._stream is None:
            return
        import numpy as np

        arr = np.frombuffer(data, dtype=np.float32)
        self._stream.write(arr)

    def close(self) -> None:
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
