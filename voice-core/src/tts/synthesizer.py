"""Streaming TTS wrapper using sherpa-onnx Matcha-TTS model."""
import logging
from collections.abc import Generator
from typing import Any

from voice_core.src.config.loader import get_config

logger = logging.getLogger(__name__)


class StreamingTTS:
    def __init__(self) -> None:
        cfg = get_config("tts")
        self.voice_style: str = cfg.get("voice_style", "female_soft")
        self.sample_rate: int = cfg.get("sample_rate", 22050)
        self._tts: Any = None
        self._loaded = False

    def load(self) -> None:
        try:
            import sherpa_onnx

            self._tts = sherpa_onnx.OfflineTts(
                model="./models/matcha-tts-zh/model.onnx",
                tokens="./models/matcha-tts-zh/tokens.txt",
                lexicon="./models/matcha-tts-zh/lexicon.txt",
                num_threads=2,
                sample_rate=self.sample_rate,
                speed=1.0,
            )
            self._loaded = True
            logger.info("tts_loaded", extra={"voice": self.voice_style})
        except Exception as e:
            logger.error("tts_load_failed", extra={"error": str(e)})
            self._loaded = False

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    def synthesize(self, text: str) -> list[bytes]:
        """Generate audio chunks. Returns list of PCM float32 byte arrays."""
        if not self._loaded or not text.strip():
            return []
        try:
            audio = self._tts.generate(text, sid=0, speed=1.0)
            sample_count = len(audio.samples)
            chunk_size = 2048
            chunks = []
            for i in range(0, sample_count, chunk_size):
                end = min(i + chunk_size, sample_count)
                chunk = audio.samples[i:end]
                import numpy as np
                chunks.append(np.array(chunk, dtype=np.float32).tobytes())
            return chunks
        except Exception as e:
            logger.warning("tts_generate_failed", extra={"error": str(e)})
            return []
