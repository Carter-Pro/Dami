from __future__ import annotations
"""Conversation orchestrator: wire KWS→VAD→ASR→state machine→TTS pipeline."""
import logging
import time
from datetime import datetime, timezone

from voice_core.src.audio.pipeline import AudioPipeline
from voice_core.src.asr.language_detect import is_mixed
from voice_core.src.asr.recognizer import StreamingASR
from voice_core.src.conversation.guards import SpeechGuard
from voice_core.src.conversation.state_machine import ConversationStateMachine, State
from voice_core.src.kws.feedback import play_wake_feedback
from voice_core.src.kws.spotter import KeywordSpotter
from voice_core.src.tts.synthesizer import StreamingTTS
from voice_core.src.vad.detector import VADDetector, VADState

logger = logging.getLogger(__name__)


class ConversationOrchestrator:
    def __init__(
        self,
        kws: KeywordSpotter,
        vad: VADDetector,
        asr: StreamingASR,
        tts: StreamingTTS,
        pipeline: AudioPipeline,
    ) -> None:
        self.kws = kws
        self.vad = vad
        self.asr = asr
        self.tts = tts
        self.pipeline = pipeline
        self.state_machine = ConversationStateMachine()
        self.guard = SpeechGuard()
        self._correction_hook: callable | None = None
        self._intent_hook: callable | None = None

    def set_correction_hook(self, hook: callable) -> None:
        self._correction_hook = hook

    def set_intent_hook(self, hook: callable) -> None:
        self._intent_hook = hook

    def run_loop(self) -> None:
        while True:
            samples = self.pipeline.read_chunk()

            if self.state_machine.current == State.IDLE:
                detected, conf = self.kws.detect(samples)
                if detected:
                    self.state_machine.transition(State.LISTENING)
                    play_wake_feedback(self.tts, self.pipeline.audio_out)
                    self.guard.mark_speech_start()
                    logger.info("wake_detected", extra={"confidence": conf})

            elif self.state_machine.current == State.LISTENING:
                if self.guard.is_max_duration_exceeded():
                    self._finalize_asr()
                    continue

                intermediate = self.asr.accept_waveform(samples)
                vad_state = self.vad.process(samples)

                if intermediate:
                    self.guard.mark_activity()

                if vad_state == VADState.SILENCE and self.vad.is_speech_timeout():
                    self._finalize_asr()
                elif self.guard.is_idle_timeout() and self.guard._speech_start == 0:
                    self.state_machine.transition(State.IDLE)

            elif self.state_machine.current == State.REPLYING:
                # Monitor for barge-in wake word
                detected, _ = self.kws.detect(samples)
                if detected:
                    self.pipeline.stop_tts()
                    self.state_machine.transition(State.LISTENING)
                    self.guard.mark_speech_start()
                    continue

            time.sleep(0.01)

    def _finalize_asr(self) -> None:
        text, confidence = self.asr.get_final_result()
        if not text.strip():
            self.state_machine.transition(State.IDLE)
            return

        self.state_machine.transition(State.PROCESSING)
        mixed = is_mixed(text)
        logger.info("asr_final", extra={"text": text, "confidence": confidence, "mixed": mixed})

        # Correction hook (US2)
        corrected_text = text
        if self._correction_hook:
            corrected_text = self._correction_hook(text, confidence)

        # Intent hook (US4)
        reply = "好的"
        if self._intent_hook:
            reply = self._intent_hook(corrected_text)

        # Play TTS
        self.state_machine.transition(State.REPLYING)
        chunks = self.tts.synthesize(reply)
        for chunk in chunks:
            self.pipeline.play_tts_chunk(chunk)
        self.pipeline.play_tts_done()
        self.guard.reset()
        self.state_machine.transition(State.IDLE)

    def stop(self) -> None:
        self.asr.reset()
        self.vad.reset()
        self.guard.reset()
        self.state_machine.transition(State.IDLE)
