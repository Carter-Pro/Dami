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

_DEBUG_INTERVAL = 50  # Print heartbeat every N loop iterations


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

    def set_correction_hook(self, hook: callable) -> None:
        self._correction_hook = hook

    def set_intent_hook(self, hook: callable) -> None:
        self._intent_hook = hook

    def run_loop(self) -> None:
        print("[DEBUG] === run_loop STARTED ===")
        while True:
            self._loop_count += 1
            samples = self.pipeline.read_chunk()

            # Heartbeat: every N iterations, print current state + audio level
            if self._loop_count % _DEBUG_INTERVAL == 0:
                peak = max(abs(s) for s in samples) if samples else 0
                rms = (sum(s * s for s in samples) / max(len(samples), 1)) ** 0.5
                print(f"[DEBUG] loop#{self._loop_count} state={self.state_machine.current.name:10s} "
                      f"|samples|={len(samples)} peak={peak:.4f} rms={rms:.4f}")

            if self.state_machine.current == State.IDLE:
                detected, conf = self.kws.detect(samples)
                if detected:
                    print(f"[DEBUG] >>> KWS WAKE WORD DETECTED (confidence={conf}) <<<")
                    self.state_machine.transition(State.LISTENING)
                    play_wake_feedback(self.tts, self.pipeline.audio_out)
                    self.guard.mark_speech_start()

            elif self.state_machine.current == State.LISTENING:
                if self.guard.is_max_duration_exceeded():
                    print("[DEBUG] LISTENING: max speech duration exceeded, finalizing")
                    self._finalize_asr()
                    continue

                intermediate = self.asr.accept_waveform(samples)
                vad_state = self.vad.process(samples)

                if intermediate:
                    self.guard.mark_activity()
                    if self._loop_count % 10 == 0:
                        print(f"[DEBUG] ASR partial: '{intermediate}'")

                if vad_state == VADState.SILENCE and self.vad.is_speech_timeout():
                    print(f"[DEBUG] LISTENING: silence timeout, finalizing ASR")
                    self._finalize_asr()
                elif self.guard.is_idle_timeout() and self.guard._speech_start == 0:
                    self.state_machine.transition(State.IDLE)

            elif self.state_machine.current == State.REPLYING:
                detected, _ = self.kws.detect(samples)
                if detected:
                    print("[DEBUG] REPLYING: barge-in detected, stopping TTS")
                    self.pipeline.stop_tts()
                    self.state_machine.transition(State.LISTENING)
                    self.guard.mark_speech_start()
                    continue

            time.sleep(0.01)

    def _finalize_asr(self) -> None:
        text, confidence = self.asr.get_final_result()
        print(f"[DEBUG] _finalize_asr: text='{text}' confidence={confidence:.3f}")
        if not text.strip():
            print("[DEBUG] _finalize_asr: empty text, returning to IDLE")
            self.state_machine.transition(State.IDLE)
            return

        self.state_machine.transition(State.PROCESSING)
        mixed = is_mixed(text)
        print(f"[DEBUG] PROCESSING: text='{text}' confidence={confidence:.3f} mixed={mixed}")

        corrected_text = text
        if self._correction_hook:
            corrected_text = self._correction_hook(text, confidence)
            if corrected_text != text:
                print(f"[DEBUG] CORRECTION: '{text}' → '{corrected_text}'")

        reply = "好的"
        if self._intent_hook:
            reply = self._intent_hook(corrected_text)
            print(f"[DEBUG] INTENT: reply='{reply[:80]}'")

        self.state_machine.transition(State.REPLYING)
        print(f"[DEBUG] REPLYING: synthesizing TTS for '{reply[:60]}'")
        chunks = self.tts.synthesize(reply)
        print(f"[DEBUG] TTS: generated {len(chunks)} chunks")
        for chunk in chunks:
            self.pipeline.play_tts_chunk(chunk)
        self.pipeline.play_tts_done()
        self.guard.reset()
        print("[DEBUG] REPLYING: done, returning to IDLE")
        self.state_machine.transition(State.IDLE)

    def stop(self) -> None:
        self.asr.reset()
        self.vad.reset()
        self.guard.reset()
        self.state_machine.transition(State.IDLE)
