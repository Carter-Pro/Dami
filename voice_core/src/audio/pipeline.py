from __future__ import annotations
"""Audio pipeline manager: coordinate mic→KWS→ASR→TTS with barge-in support."""
import logging
import struct
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from voice_core.src.kws.spotter import KeywordSpotter
    from voice_core.src.asr.recognizer import StreamingASR
    from voice_core.src.tts.synthesizer import StreamingTTS
    from voice_core.src.audio.stream import AudioInputStream, AudioOutputStream

logger = logging.getLogger(__name__)


class AudioPipeline:
    def __init__(
        self,
        kws: "KeywordSpotter",
        asr: "StreamingASR",
        tts: "StreamingTTS",
        audio_in: "AudioInputStream",
        audio_out: "AudioOutputStream",
    ) -> None:
        self.kws = kws
        self.asr = asr
        self.tts = tts
        self.audio_in = audio_in
        self.audio_out = audio_out
        self._tts_playing = False

    def read_chunk(self) -> list[float]:
        raw = self.audio_in.read()
        count = len(raw) // 2
        return [v / 32768.0 for v in struct.unpack(f"<{count}h", raw[: count * 2])]

    def play_tts_chunk(self, chunk: bytes) -> None:
        self._tts_playing = True
        self.audio_out.write(chunk)

    def play_tts_done(self) -> None:
        self._tts_playing = False

    def stop_tts(self) -> None:
        """Barge-in: stop TTS immediately, keep context (FR-024)."""
        self._tts_playing = False
        logger.info("tts_barge_in")

    @property
    def is_tts_playing(self) -> bool:
        return self._tts_playing
