from __future__ import annotations
"""Keyword spotting wrapper using sherpa-onnx KWS model.

Uses the Chinese-only WenetSpeech Zipformer model with ppinyin tokens.
Streaming detection: accept_waveform per chunk → decode_stream → get_result.
No input_finished() needed — the model continuously processes the audio stream.
"""
import logging
from pathlib import Path
from typing import Any

import numpy as np

from voice_core.src.config.loader import get_config
from voice_core.src.system.health import set_model_status

logger = logging.getLogger(__name__)

MODEL_BASE = Path.home() / ".voice_assistant" / "models" / "sherpa-onnx"


class KeywordSpotter:
    def __init__(self) -> None:
        cfg = get_config("kws")
        self.wake_word: str = cfg.get("wake_word", "大米大米")
        self.confidence_threshold: float = cfg.get("confidence_threshold", 0.5)
        self._spotter: Any = None
        self._stream: Any = None
        self._loaded = False
        self._consecutive_detections: int = 0

    def load(self) -> None:
        try:
            import sherpa_onnx

            cfg = get_config("kws")
            base = Path(cfg.get("model_dir", str(MODEL_BASE / "kws_zh")))
            self._spotter = sherpa_onnx.KeywordSpotter(
                tokens=str(base / "tokens.txt"),
                encoder=str(base / "encoder.onnx"),
                decoder=str(base / "decoder.onnx"),
                joiner=str(base / "joiner.onnx"),
                keywords_file=str(base / "keywords.txt"),
                num_threads=2,
            )
            self._stream = self._spotter.create_stream()
            self._loaded = True
            set_model_status("kws", "loaded")
            logger.info("kws_loaded", extra={"wake_word": self.wake_word})
        except Exception as e:
            set_model_status("kws", "error")
            logger.error("kws_load_failed", extra={"error": str(e)})
            self._loaded = False

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    _detect_count = 0

    def detect(self, samples: list[float], sample_rate: int = 16000) -> tuple[bool, float]:
        """Feed audio chunk to streaming KWS. Returns (detected, confidence).

        Call this per microphone chunk. The model continuously processes the
        audio stream; get_result returns non-empty when a keyword is spotted.
        """
        if not self._loaded or not self._stream:
            if KeywordSpotter._detect_count == 0:
                logger.debug("kws_not_loaded", extra={"_loaded": self._loaded, "_stream": self._stream is not None})
            return False, 0.0
        KeywordSpotter._detect_count += 1

        if KeywordSpotter._detect_count % 100 == 0:
            peak = max(abs(s) for s in samples) if samples else 0
            logger.debug("kws_detect_heartbeat", extra={"count": KeywordSpotter._detect_count, "peak": round(peak, 4)})

        try:
            arr = np.array(samples, dtype=np.float32)
            self._stream.accept_waveform(sample_rate, arr)
            while self._spotter.is_ready(self._stream):
                self._spotter.decode_stream(self._stream)
            result = self._spotter.get_result(self._stream)
            if result and str(result).strip():
                self._spotter.reset_stream(self._stream)
                self._consecutive_detections += 1
                confidence = min(self._consecutive_detections * 0.25 + 0.25, 1.0)
                logger.info("kws_detected", extra={"keyword": str(result), "confidence": round(confidence, 3)})
                return True, confidence
            else:
                self._consecutive_detections = max(self._consecutive_detections - 1, 0)
        except Exception as e:
            logger.warning("kws_detect_error", extra={"error": str(e)})
        self._consecutive_detections = max(self._consecutive_detections - 1, 0)
        return False, 0.0

    def reset(self) -> None:
        self._consecutive_detections = 0
        if self._spotter:
            self._stream = self._spotter.create_stream()
