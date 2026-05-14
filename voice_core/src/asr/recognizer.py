from __future__ import annotations
"""Streaming ASR wrapper using sherpa-onnx Zipformer bilingual model."""
import logging
from pathlib import Path
from typing import Any

from voice_core.src.config.loader import get_config
from voice_core.src.system.health import set_model_status

logger = logging.getLogger(__name__)

MODEL_BASE = Path.home() / ".voice_assistant" / "models" / "sherpa-onnx"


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

            base = MODEL_BASE / "asr"
            self._recognizer = sherpa_onnx.OnlineRecognizer.from_transducer(
                tokens=str(base / "tokens.txt"),
                encoder=str(base / "encoder.onnx"),
                decoder=str(base / "decoder.onnx"),
                joiner=str(base / "joiner.onnx"),
                num_threads=2,
                sample_rate=self.sample_rate,
                decoding_method="modified_beam_search",
                enable_endpoint_detection=True,
                rule1_min_trailing_silence=1.5,
                rule2_min_trailing_silence=2.5,
                rule3_min_utterance_length=300.0,
            )
            self._stream = self._recognizer.create_stream()
            self._loaded = True
            logger.info("asr_loaded")
            set_model_status("asr", "loaded")
        except Exception as e:
            logger.error("asr_load_failed", extra={"error": str(e)})
            set_model_status("asr", "error")
            self._loaded = False

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    def accept_waveform(self, samples: list[float]) -> str:
        """Feed audio chunk, return latest intermediate text."""
        if not self._loaded or not self._stream:
            return ""
        try:
            self._stream.accept_waveform(sample_rate=self.sample_rate, waveform=samples)
            while self._recognizer.is_ready(self._stream):
                self._recognizer.decode_stream(self._stream)
            result = self._recognizer.get_result(self._stream)
            self._intermediate_text = result if isinstance(result, str) else getattr(result, "text", "")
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
            result = self._recognizer.get_result(self._stream)
            text = result if isinstance(result, str) else (result.text if hasattr(result, "text") else "")
            confidence = self._extract_confidence(result) if text else 0.0
            return (text, confidence)
        except Exception:
            return ("", 0.0)

    def reset(self) -> None:
        if self._recognizer:
            self._stream = self._recognizer.create_stream()
        self._intermediate_text = ""

    def _extract_confidence(self, result: Any) -> float:
        """Extract confidence from ASR result tokens, fall back to 0.85."""
        try:
            tokens = getattr(result, "tokens", None)
            if tokens:
                scores = [t.score for t in tokens if hasattr(t, "score")]
                if scores:
                    avg = sum(scores) / len(scores)
                    return max(0.0, min(avg, 1.0))
        except Exception as e:
            logger.warning("asr_confidence_extraction_failed", extra={"error": str(e)})
        return 0.85
