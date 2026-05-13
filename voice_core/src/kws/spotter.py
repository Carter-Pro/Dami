"""Keyword spotting wrapper using sherpa-onnx KWS model."""
import logging
from typing import Any

from voice_core.src.config.loader import get_config

logger = logging.getLogger(__name__)


class KeywordSpotter:
    def __init__(self) -> None:
        cfg = get_config("kws")
        self.wake_word: str = cfg.get("wake_word", "你好助手")
        self.confidence_threshold: float = cfg.get("confidence_threshold", 0.5)
        self._spotter: Any = None
        self._loaded = False

    def load(self) -> None:
        try:
            import sherpa_onnx

            cfg = get_config("kws")
            model_path = cfg.get("model_path", "")
            self._spotter = sherpa_onnx.KeywordSpotter(
                model=model_path or "models/sherpa-onnx-keyword-spotting-zh/model.onnx",
                tokens=model_path.replace("model.onnx", "tokens.txt") if model_path else "",
                keywords_file=model_path.replace("model.onnx", "keywords.txt") if model_path else "",
                num_threads=2,
            )
            self._loaded = True
            logger.info("kws_loaded", extra={"wake_word": self.wake_word})
        except Exception as e:
            logger.error("kws_load_failed", extra={"error": str(e)})
            self._loaded = False

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    def detect(self, samples: list[float]) -> tuple[bool, float]:
        if not self._loaded:
            return False, 0.0
        try:
            result = self._spotter.run(samples)
            if result and len(result) > 0:
                confidence = float(result[0].score) if hasattr(result[0], "score") else 1.0
                return confidence >= self.confidence_threshold, confidence
        except Exception as e:
            logger.warning("kws_detect_error", extra={"error": str(e)})
        return False, 0.0
