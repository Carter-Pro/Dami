from __future__ import annotations
"""Streaming TTS wrapper using sherpa-onnx Matcha-TTS model."""
import logging
from pathlib import Path
from typing import Any

import numpy as np

from voice_core.src.config.loader import get_config
from voice_core.src.system.health import set_model_status

logger = logging.getLogger(__name__)

MODEL_BASE = Path.home() / ".voice_assistant" / "models" / "sherpa-onnx"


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

            base = MODEL_BASE / "tts"
            tts_config = sherpa_onnx.OfflineTtsConfig()
            tts_config.model.matcha.acoustic_model = str(base / "model.onnx")
            tts_config.model.matcha.vocoder = str(base / "vocoder.onnx")
            tts_config.model.matcha.tokens = str(base / "tokens.txt")
            tts_config.model.matcha.lexicon = str(base / "lexicon.txt")
            tts_config.model.num_threads = 2
            self._tts = sherpa_onnx.OfflineTts(tts_config)
            self._loaded = True
            logger.info("tts_loaded", extra={"voice": self.voice_style})
            set_model_status("tts", "loaded")
        except Exception as e:
            logger.error("tts_load_failed", extra={"error": str(e)})
            set_model_status("tts", "error")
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
            samples = audio.samples
            sample_count = len(samples)
            chunk_size = 2048
            chunks = []
            for i in range(0, sample_count, chunk_size):
                end = min(i + chunk_size, sample_count)
                chunk = samples[i:end]
                chunks.append(np.array(chunk, dtype=np.float32).tobytes())
            return chunks
        except Exception as e:
            logger.warning("tts_generate_failed", extra={"error": str(e)})
            return []
