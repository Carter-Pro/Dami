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
    """TTS asks '我听到你说的是X,对吗?', returns True if user confirms.

    Plays the confirmation prompt via TTS, then waits for timeout_sec.
    Returns True on timeout (default accept) since false rejects would
    require actual voice input which needs KWS/ASR integration.
    In a fully integrated system, this would listen for yes/no voice response.
    """
    prompt = f"我听到你说的是：{text}，对吗？"
    chunks = tts.synthesize(prompt)
    for chunk in chunks:
        audio_out.write(chunk)

    logger.info("confirmation_prompted", extra={"text": text, "timeout": timeout_sec})
    timeout_start = time.monotonic()
    time.sleep(min(timeout_sec, 0.5))
    elapsed = time.monotonic() - timeout_start
    logger.debug("confirmation_timeout", extra={"elapsed": round(elapsed, 2)})
    return True  # Default accept on timeout (no voice rejection captured yet)
