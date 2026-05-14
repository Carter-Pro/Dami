"""Shared fixtures for voice assistant tests."""
import logging
import struct
import threading
import time
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

logger = logging.getLogger(__name__)

FIXTURES_DIR = Path(__file__).parent / "fixtures"


class MockAudioStream:
    """Replaces AudioInputStream: reads WAV files chunked as int16 PCM bytes.

    Supports concatenating multiple WAV files with configurable gap (silence)
    between them to simulate wake word pause command sequences.
    """

    def __init__(self, wav_paths: list[str], gap_sec: float = 1.0,
                 target_sr: int = 16000, chunk_size: int = 512):
        self.chunk_size = chunk_size
        self.target_sr = target_sr
        self._data: bytes = b""
        self._pos: int = 0

        # Load and concatenate all WAVs with silence gaps
        gap_samples = int(target_sr * gap_sec)
        gap_bytes = b"\x00" * (gap_samples * 2)  # int16 silence

        for i, wav_path in enumerate(wav_paths):
            if i > 0:
                self._data += gap_bytes
            self._data += self._load_wav(FIXTURES_DIR / wav_path)

    def _load_wav(self, path: Path) -> bytes:
        audio, sr = sf.read(str(path), dtype='float32')
        # Convert stereo to mono
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        # Resample to target SR
        if sr != self.target_sr:
            ratio = self.target_sr / sr
            new_len = int(len(audio) * ratio)
            indices = np.linspace(0, len(audio) - 1, new_len)
            audio = np.interp(indices, np.arange(len(audio)), audio).astype(np.float32)
        # Convert float32 [-1,1] to int16 bytes
        audio = np.clip(audio, -1.0, 1.0)
        int16 = (audio * 32767).astype(np.int16)
        return int16.tobytes()

    def read(self) -> bytes:
        chunk = self._data[self._pos:self._pos + self.chunk_size * 2]
        self._pos += self.chunk_size * 2
        if len(chunk) < self.chunk_size * 2:
            # Return silence for remaining bytes (EOF behavior)
            return chunk + b"\x00" * (self.chunk_size * 2 - len(chunk))
        return chunk

    def open(self) -> None:
        pass

    def close(self) -> None:
        pass

    @property
    def exhausted(self) -> bool:
        return self._pos >= len(self._data)


class MockAudioOutput:
    """Replaces AudioOutputStream: captures TTS output bytes."""

    def __init__(self):
        self.buffer: list[bytes] = []

    def write(self, data: bytes) -> None:
        self.buffer.append(data)

    def open(self) -> None:
        pass

    def close(self) -> None:
        pass

    @property
    def total_bytes(self) -> int:
        return sum(len(b) for b in self.buffer)

    @property
    def has_output(self) -> bool:
        return self.total_bytes > 0


@pytest.fixture
def mock_output():
    return MockAudioOutput()


@pytest.fixture
def loaded_models():
    """Load all four sherpa-onnx models. Slow fixture — use sparingly."""
    from voice_core.src.kws.spotter import KeywordSpotter
    from voice_core.src.vad.detector import VADDetector
    from voice_core.src.asr.recognizer import StreamingASR
    from voice_core.src.tts.synthesizer import StreamingTTS

    kws = KeywordSpotter()
    kws.load()
    vad = VADDetector()
    vad.load()
    asr = StreamingASR()
    asr.load()
    tts = StreamingTTS()
    tts.load()
    return {"kws": kws, "vad": vad, "asr": asr, "tts": tts}


def run_orchestrator_for(orch, seconds: float) -> None:
    """Run orchestrator loop in a daemon thread for N seconds, then stop."""
    stop_event = threading.Event()

    def _run():
        # We can't easily interrupt run_loop, so run a timed wrapper
        start = time.time()
        while not stop_event.is_set() and (time.time() - start) < seconds:
            try:
                samples = orch.pipeline.read_chunk()
                if orch.state_machine.current.value == 1:  # IDLE
                    detected, _ = orch.kws.detect(samples)
                    if detected:
                        orch.pipeline.stop_tts()
                time.sleep(0.01)
            except Exception as e:
                logger.warning("orchestrator_error", extra={"error": str(e)})
                break

    t = threading.Thread(target=_run, daemon=True)
    t.start()
    time.sleep(seconds)
    stop_event.set()
    t.join(timeout=2)
