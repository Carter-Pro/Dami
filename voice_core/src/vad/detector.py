from __future__ import annotations
"""Voice activity detection wrapper using sherpa-onnx Silero VAD."""
import logging
import time
from enum import Enum
from pathlib import Path
from typing import Any

from voice_core.src.config.loader import get_config
from voice_core.src.system.health import set_model_status

logger = logging.getLogger(__name__)

MODEL_BASE = Path.home() / ".voice_assistant" / "models" / "sherpa-onnx"


class VADState(Enum):
    SILENCE = "silence"
    SPEECH = "speech"


class VADDetector:
    def __init__(self) -> None:
        cfg = get_config("vad")
        self.threshold: float = cfg.get("threshold", 0.5)
        self.silence_timeout: float = cfg.get("silence_timeout", 2.0)
        self.min_speech_duration_ms: int = cfg.get("min_speech_duration_ms", 500)
        self.max_speech_duration_sec: float = cfg.get("max_speech_duration_sec", 30.0)
        self._detector: Any = None
        self._loaded = False
        self._silence_start: float = 0.0
        self._speech_start: float = 0.0

    def load(self) -> None:
        try:
            import sherpa_onnx

            config = sherpa_onnx.VadModelConfig()
            config.silero_vad.model = str(MODEL_BASE / "vad" / "silero_vad.onnx")
            config.silero_vad.threshold = self.threshold
            config.silero_vad.min_speech_duration = self.min_speech_duration_ms / 1000.0
            config.silero_vad.min_silence_duration = self.silence_timeout
            config.sample_rate = 16000
            self._detector = sherpa_onnx.VoiceActivityDetector(config, buffer_size_in_seconds=30)
            self._loaded = True
            logger.info("vad_loaded")
            set_model_status("vad", "loaded")
        except Exception as e:
            logger.error("vad_load_failed", extra={"error": str(e)})
            set_model_status("vad", "error")
            self._loaded = False

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    _vad_count = 0
    _last_logged_state = None

    def process(self, samples: list[float]) -> VADState:
        if not self._loaded:
            if VADDetector._vad_count == 0:
                logger.debug("vad_process_not_loaded")
            return VADState.SILENCE
        VADDetector._vad_count += 1
        now = time.monotonic()
        try:
            self._detector.accept_waveform(samples)
            if self._detector.is_speech_detected():
                if self._speech_start == 0.0:
                    self._speech_start = now
                self._silence_start = 0.0
                return VADState.SPEECH
            else:
                if self._silence_start == 0.0:
                    self._silence_start = now
                return VADState.SILENCE
        except Exception as e:
            logger.warning("vad_process_error", extra={"error": str(e)})
            return VADState.SILENCE

    def is_speech_timeout(self) -> bool:
        if self._silence_start == 0.0:
            return False
        return (time.monotonic() - self._silence_start) >= self.silence_timeout

    def is_max_duration(self) -> bool:
        if self._speech_start == 0.0:
            return False
        return (time.monotonic() - self._speech_start) >= self.max_speech_duration_sec

    def reset(self) -> None:
        self._silence_start = 0.0
        self._speech_start = 0.0
