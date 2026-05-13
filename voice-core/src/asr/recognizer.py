"""Streaming ASR wrapper using sherpa-onnx Zipformer bilingual model."""
import logging
from typing import Any

from voice_core.src.config.loader import get_config

logger = logging.getLogger(__name__)


class StreamingASR:
    def __init__(self) -> None:
        cfg = get_config("asr")
        self.sample_rate: int = cfg.get("sample_rate", 16000)
        self._recognizer: Any = None
        self._stream: Any = None
        self._loaded = False
        self._intermediate_text: str = ""

    def load(self) -> None:
        try:
            import sherpa_onnx

            self._recognizer = sherpa_onnx.OnlineRecognizer(
                model="./models/sherpa-onnx-zipformer-bilingual-zh-en",
                sample_rate=self.sample_rate,
                decoding_method="greedy_search",
                enable_endpoint=1,
                rule1_min_trailing_silence=1.5,
                rule2_min_trailing_silence=2.5,
                rule3_min_utterance_length=300.0,
            )
            self._stream = self._recognizer.create_stream()
            self._loaded = True
            logger.info("asr_loaded")
        except Exception as e:
            logger.error("asr_load_failed", extra={"error": str(e)})
            self._loaded = False

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    def accept_waveform(self, samples: list[float]) -> str:
        """Feed audio chunk, return latest intermediate text."""
        if not self._loaded or not self._stream:
            return ""
        try:
            self._stream.accept_waveform(sample_rate=self.sample_rate, samples=samples)
            while self._recognizer.is_ready(self._stream):
                self._recognizer.decode_stream(self._stream)
            self._intermediate_text = self._stream.result.text if hasattr(self._stream, "result") else ""
            return self._intermediate_text
        except Exception as e:
            logger.warning("asr_error", extra={"error": str(e)})
            return self._intermediate_text

    def get_final_result(self) -> tuple[str, float]:
        """Get final recognition text and confidence score."""
        if not self._loaded or not self._stream:
            return ("", 0.0)
        try:
            self._stream.input_finished()
            while self._recognizer.is_ready(self._stream):
                self._recognizer.decode_stream(self._stream)
            result = self._stream.result
            text = result.text if hasattr(result, "text") else ""
            confidence = float(getattr(result, "confidence", 0.5)) if text else 0.0
            return (text, min(confidence, 1.0))
        except Exception:
            return ("", 0.0)

    def reset(self) -> None:
        if self._recognizer:
            self._stream = self._recognizer.create_stream()
        self._intermediate_text = ""
