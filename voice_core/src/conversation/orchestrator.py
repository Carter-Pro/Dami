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

_DEBUG_INTERVAL = 50  # Log heartbeat every N loop iterations
_INFO_HEARTBEAT_INTERVAL = 500  # INFO-level alive signal every ~16 sec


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
        self._loop_count = 0
        self._running = False

    def set_correction_hook(self, hook: callable) -> None:
        self._correction_hook = hook

    def set_intent_hook(self, hook: callable) -> None:
        self._intent_hook = hook

    def run_loop(self) -> None:
        logger.info("run_loop_started")
        while self._running:
            self._loop_count += 1
            samples = self.pipeline.read_chunk()

            # Heartbeat: every N iterations, print current state + audio level
            if self._loop_count % _DEBUG_INTERVAL == 0:
                peak = max(abs(s) for s in samples) if samples else 0
                rms = (sum(s * s for s in samples) / max(len(samples), 1)) ** 0.5
                logger.debug("loop_heartbeat",
                             extra={"count": self._loop_count, "state": self.state_machine.current.name,
                                    "peak": round(peak, 4), "rms": round(rms, 4)})

            # INFO-level alive signal at a coarser interval
            if self._loop_count % _INFO_HEARTBEAT_INTERVAL == 0:
                peak = max(abs(s) for s in samples) if samples else 0
                rms = (sum(s * s for s in samples) / max(len(samples), 1)) ** 0.5
                logger.info("loop_alive",
                            extra={"count": self._loop_count, "state": self.state_machine.current.name,
                                   "peak": round(peak, 4), "rms": round(rms, 4)})

            if self.state_machine.current == State.IDLE:
                detected, conf = self.kws.detect(samples)
                if detected:
                    logger.info("kws_wake_detected", extra={"confidence": conf})
                    self.state_machine.transition(State.LISTENING)
                    play_wake_feedback(self.tts, self.pipeline.audio_out)
                    self.guard.mark_speech_start()

            elif self.state_machine.current == State.LISTENING:
                if self.guard.is_max_duration_exceeded():
                    logger.debug("listening_max_duration_exceeded")
                    self._finalize_asr()
                    continue

                intermediate = self.asr.accept_waveform(samples)
                vad_state = self.vad.process(samples)

                if intermediate:
                    self.guard.mark_activity()
                    if self._loop_count % 10 == 0:
                        logger.debug("asr_partial_result", extra={"text": intermediate})

                if vad_state == VADState.SILENCE and self.vad.is_speech_timeout():
                    logger.info("listening_silence_timeout")
                    self._finalize_asr()
                elif self.guard.is_idle_timeout() and self.guard._speech_start == 0:
                    self.state_machine.transition(State.IDLE)

            elif self.state_machine.current == State.REPLYING:
                detected, _ = self.kws.detect(samples)
                if detected:
                    logger.debug("replying_barge_in_detected")
                    self.pipeline.stop_tts()
                    self.state_machine.transition(State.LISTENING)
                    self.guard.mark_speech_start()
                    continue

            time.sleep(0.01)

    def _finalize_asr(self) -> None:
        text, confidence = self.asr.get_final_result()
        logger.info("finalize_asr_result", extra={"text": text, "confidence": round(confidence, 3)})
        if not text.strip():
            logger.info("finalize_asr_empty_text")
            self.state_machine.transition(State.IDLE)
            return

        self.state_machine.transition(State.PROCESSING)
        mixed = is_mixed(text)
        logger.info("processing_text", extra={"text": text, "confidence": round(confidence, 3), "mixed": mixed})

        corrected_text = text
        if self._correction_hook:
            corrected_text = self._correction_hook(text, confidence)
            if corrected_text != text:
                logger.debug("correction_applied", extra={"original": text, "corrected": corrected_text})

        reply = "好的"
        if self._intent_hook:
            reply = self._intent_hook(corrected_text)
            logger.debug("intent_reply", extra={"reply": reply[:80]})

        self.state_machine.transition(State.REPLYING)
        logger.debug("synthesizing_tts", extra={"reply": reply[:60]})
        chunks = self.tts.synthesize(reply)
        logger.debug("tts_chunks_generated", extra={"count": len(chunks)})
        for chunk in chunks:
            self.pipeline.play_tts_chunk(chunk)
        self.pipeline.play_tts_done()
        self.guard.reset()
        logger.info("replying_done")
        self.state_machine.transition(State.IDLE)

    def stop(self) -> None:
        self._running = False
        self.asr.reset()
        self.vad.reset()
        self.guard.reset()
        self.state_machine.transition(State.IDLE)
