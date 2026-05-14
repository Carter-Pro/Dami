from __future__ import annotations
"""Wake feedback player: TTS custom text or system chime per FR-026."""
import logging
from typing import TYPE_CHECKING, Any

from voice_core.src.config.system_config import get as config_get

if TYPE_CHECKING:
    from voice_core.src.tts.synthesizer import StreamingTTS

logger = logging.getLogger(__name__)


def play_wake_feedback(tts: "StreamingTTS | None" = None, audio_output: Any = None) -> None:
    feedback_type = config_get("wake_feedback_type") or "tts"

    if feedback_type == "tts" and tts and tts.is_loaded:
        text = config_get("wake_feedback_text") or "请说"
        chunks = tts.synthesize(text)
        if audio_output and chunks:
            for chunk in chunks:
                audio_output.write(chunk)
            logger.info("wake_feedback_tts", extra={"text": text})
            return

    # Fallback to system chime
    if audio_output:
        try:
            import numpy as np
            import math

            sr = 22050
            duration = 0.15
            freq = 880.0
            t = np.linspace(0, duration, int(sr * duration), endpoint=False)
            chime = (0.5 * np.sin(2 * math.pi * freq * t)).astype(np.float32)
            audio_output.write(chime.tobytes())
            logger.info("wake_feedback_chime")
        except Exception as e:
            logger.warning("wake_feedback_failed", extra={"error": str(e)})
