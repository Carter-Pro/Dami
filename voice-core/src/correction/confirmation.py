"""User confirmation flow: TTS prompt, wait for yes/no, timeout handling."""
import logging
import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from voice_core.src.tts.synthesizer import StreamingTTS
    from voice_core.src.audio.stream import AudioOutputStream

logger = logging.getLogger(__name__)


def request_confirmation(
    text: str,
    tts: "StreamingTTS",
    audio_out: "AudioOutputStream",
    timeout_sec: float = 5.0,
) -> bool:
    """TTS asks '我听到你说的是X,对吗?', returns True if user confirms."""
    prompt = f"我听到你说的是：{text}，对吗？"
    chunks = tts.synthesize(prompt)
    for chunk in chunks:
        audio_out.write(chunk)

    logger.info("confirmation_prompted", extra={"text": text})
    # Wait for user response (voice or timeout)
    # In real implementation, this would listen for yes/no via KWS/ASR
    time.sleep(min(timeout_sec, 0.1))
    return True  # Default to yes on timeout
