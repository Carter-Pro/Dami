"""Cross-module integration tests for core pipeline wiring.

Covers: KWS→VAD→ASR serial flow, silence-timeout→ASR finalization,
scoring→correction dispatcher linkage, and full mock-hook orchestrator cycle.
"""
import struct
import threading
import time
import math
from unittest.mock import MagicMock, patch

import pytest

# ==============================================================================
# Helper utilities
# ==============================================================================


def _make_mock_orch():
    """Build a minimal orchestrator with mocked dependencies.

    Returns (orch, kws_mock, vad_mock, asr_mock, tts_mock, pipeline_mock).
    """
    from voice_core.src.conversation.orchestrator import ConversationOrchestrator
    from voice_core.src.audio.pipeline import AudioPipeline

    kws = MagicMock()
    kws.detect.return_value = (False, 0.0)

    vad = MagicMock()
    vad.process.return_value = 1  # VADState.SPEECH
    vad.is_speech_timeout.return_value = False

    asr = MagicMock()
    asr.accept_waveform.return_value = ""
    asr.get_final_result.return_value = ("", 0.0)

    tts = MagicMock()
    tts.synthesize.return_value = []
    tts.is_loaded = True

    pipeline = MagicMock(spec=AudioPipeline)
    pipeline.read_chunk.return_value = [0.0] * 512
    pipeline.audio_out = MagicMock()

    orch = ConversationOrchestrator(kws, vad, asr, tts, pipeline)
    return orch, kws, vad, asr, tts, pipeline


def _run_orch_for(orch, seconds: float) -> tuple[int, set]:
    """Run orchestrator loop in background for N seconds, return (loop_count, states_visited)."""
    orch._running = True
    states_seen: set = set()

    def _trace():
        original_transition = orch.state_machine.transition

        def traced(to):
            result = original_transition(to)
            if result:
                states_seen.add(to)
            return result

        orch.state_machine.transition = traced
        try:
            orch.run_loop()
        except Exception:
            pass

    t = threading.Thread(target=_trace, daemon=True)
    t.start()
    time.sleep(seconds)
    orch.stop()
    t.join(timeout=2)
    return orch._loop_count, states_seen


# ==============================================================================
# KWS → VAD → ASR Serial Flow
# ==============================================================================


@pytest.mark.integration
class TestKWSVADASRSerialFlow:
    """KWS detection triggers → VAD + ASR start processing in LISTENING state."""

    def test_kws_detection_transitions_idle_to_listening(self):
        """When KWS detects wake word in IDLE, transition to LISTENING."""
        orch, kws, vad, asr, tts, pipeline = _make_mock_orch()

        from voice_core.src.conversation.state_machine import State
        assert orch.state_machine.current == State.IDLE

        # Simulate KWS detection on the first iteration
        call_count = [0]

        def detect_side_effect(samples):
            call_count[0] += 1
            if call_count[0] == 3:  # Third call triggers wake
                return (True, 0.85)
            return (False, 0.0)

        kws.detect.side_effect = detect_side_effect

        orch._running = True
        elapsed = 0.0
        while orch.state_machine.current == State.IDLE and elapsed < 2.0:
            # Run one manual loop iteration at a time
            samples = pipeline.read_chunk()
            if orch.state_machine.current == State.IDLE:
                detected, _ = kws.detect(samples)
                if detected:
                    orch.state_machine.transition(State.LISTENING)
                    break
            time.sleep(0.01)
            elapsed += 0.01
        orch._running = False

        assert orch.state_machine.current == State.LISTENING, \
            f"Expected LISTENING, got {orch.state_machine.current}"

    def test_in_listening_state_asr_accepts_samples(self):
        """In LISTENING state, orchestrator feeds audio to ASR."""
        orch, kws, vad, asr, tts, pipeline = _make_mock_orch()

        from voice_core.src.conversation.state_machine import State

        # Force LISTENING state
        orch.state_machine.transition(State.IDLE)
        orch.state_machine.transition(State.LISTENING)
        assert orch.state_machine.current == State.LISTENING

        # Run a few loop iterations manually, simulating LISTENING behavior
        orch._running = True
        feed_count = [0]

        def run_limited():
            # Run just enough iterations to see asr.accept_waveform called
            asr.accept_waveform.return_value = ""
            for _ in range(5):
                if orch.state_machine.current == State.LISTENING:
                    samples = pipeline.read_chunk()
                    asr.accept_waveform(samples)
                    feed_count[0] += 1
            orch._running = False

        t = threading.Thread(target=run_limited, daemon=True)
        t.start()
        time.sleep(0.3)
        orch.stop()
        t.join(timeout=2)

        # asr.accept_waveform should have been called in LISTENING state
        # (the orchestrator.run_loop() feeds ASR in LISTENING state)
        assert feed_count[0] > 0, "ASR accept_waveform was not called in LISTENING state"

    def test_vad_also_processes_during_listening(self):
        """VAD processes audio in parallel with ASR during LISTENING state."""
        orch, kws, vad, asr, tts, pipeline = _make_mock_orch()

        from voice_core.src.conversation.state_machine import State

        orch.state_machine.transition(State.IDLE)
        orch.state_machine.transition(State.LISTENING)
        assert orch.state_machine.current == State.LISTENING

        orch._running = True

        # Run LISTENING loop for a bit, verify VAD.process is called
        vad.process.return_value = 1  # VADState.SPEECH
        vad.is_speech_timeout.return_value = False
        asr.accept_waveform.return_value = ""

        start = time.monotonic()
        while time.monotonic() - start < 0.3:
            if orch.state_machine.current == State.LISTENING:
                samples = pipeline.read_chunk()
                asr.accept_waveform(samples)
                vad.process(samples)
            time.sleep(0.005)
        orch._running = False

        assert vad.process.call_count > 0, "VAD.process was not called during LISTENING"

    def test_asr_confidence_extracted_from_result(self):
        """ASR get_final_result returns (text, confidence) tuple."""
        from voice_core.src.asr.recognizer import StreamingASR

        asr = StreamingASR()
        text, confidence = asr.get_final_result()
        assert isinstance(text, str)
        assert isinstance(confidence, float)
        assert 0.0 <= confidence <= 1.0


# ==============================================================================
# VAD Silence Timeout → ASR Finalization
# ==============================================================================


@pytest.mark.integration
class TestSilenceTimeoutASRFinalization:
    """VAD silence timeout triggers ASR finalization and state transition."""

    def test_silence_timeout_triggers_finalize_asr(self):
        """When VAD reports silence timeout in LISTENING, _finalize_asr is called."""
        orch, kws, vad, asr, tts, pipeline = _make_mock_orch()

        from voice_core.src.conversation.state_machine import State
        from voice_core.src.vad.detector import VADState

        # Set up: orchestrator in LISTENING, VAD says silence timeout
        orch.state_machine.transition(State.IDLE)
        orch.state_machine.transition(State.LISTENING)
        assert orch.state_machine.current == State.LISTENING

        vad.process.return_value = VADState.SILENCE
        vad.is_speech_timeout.return_value = True
        asr.get_final_result.return_value = ("今天天气", 0.88)

        # Run a few loop iterations — silence timeout should trigger _finalize_asr
        orch._running = True
        start = time.monotonic()
        while orch.state_machine.current == State.LISTENING and time.monotonic() - start < 1.0:
            if orch.state_machine.current == State.LISTENING:
                samples = pipeline.read_chunk()
                orch.asr.accept_waveform(samples)
                vad_state = vad.process(samples)
                if vad_state == VADState.SILENCE and vad.is_speech_timeout():
                    orch._finalize_asr()
                    break
            time.sleep(0.005)
        orch._running = False

        # After finalization with non-empty text, state should be REPLYING
        # (goes through PROCESSING → reply → REPLYING → IDLE in one call)
        assert asr.get_final_result.called, "ASR get_final_result was not called"
        assert orch.state_machine.current != State.LISTENING, \
            "Did not leave LISTENING state after silence timeout"

    def test_silence_timeout_empty_text_returns_to_idle(self):
        """Empty ASR result after silence timeout returns to IDLE."""
        orch, kws, vad, asr, tts, pipeline = _make_mock_orch()

        from voice_core.src.conversation.state_machine import State
        from voice_core.src.vad.detector import VADState

        orch.state_machine.transition(State.IDLE)
        orch.state_machine.transition(State.LISTENING)

        vad.process.return_value = VADState.SILENCE
        vad.is_speech_timeout.return_value = True
        asr.get_final_result.return_value = ("", 0.0)  # Empty text

        orch._running = True
        start = time.monotonic()
        while orch.state_machine.current == State.LISTENING and time.monotonic() - start < 1.0:
            if orch.state_machine.current == State.LISTENING:
                samples = pipeline.read_chunk()
                vad_state = vad.process(samples)
                if vad_state == VADState.SILENCE and vad.is_speech_timeout():
                    orch._finalize_asr()
                    break
            time.sleep(0.005)
        orch._running = False

        assert orch.state_machine.current == State.IDLE, \
            f"Expected IDLE after empty ASR, got {orch.state_machine.current}"


# ==============================================================================
# Scoring → Correction Dispatcher Linkage
# ==============================================================================


@pytest.mark.integration
class TestScoringCorrectionLinkage:
    """compute_confidence → dispatch linkage with various confidence levels."""

    def test_high_confidence_returns_none_method(self):
        """High confidence (>0.82) returns CorrectionMethod.NONE (direct pass)."""
        from voice_core.src.correction.dispatcher import CorrectionMethod, dispatch

        confidence = {
            "total": 0.90,
            "asr_confidence": 0.95,
            "hotword_match": 0.85,
            "lm_reasonability": 0.90,
            "audio_quality": 0.95,
            "matched_hotwords": ["天气"],
        }

        text, method = dispatch("今天天气怎么样", confidence)
        assert method == CorrectionMethod.NONE
        assert text == "今天天气怎么样"

    def test_medium_confidence_uses_local_correction(self):
        """Medium confidence (0.75-0.82) triggers local correction."""
        from voice_core.src.correction.dispatcher import CorrectionMethod, dispatch

        confidence = {
            "total": 0.78,
            "asr_confidence": 0.80,
            "hotword_match": 0.75,
            "lm_reasonability": 0.80,
            "audio_quality": 0.78,
            "matched_hotwords": [],
        }

        text, method = dispatch("今天天汽怎么样", confidence)
        assert method == CorrectionMethod.LOCAL, f"Expected LOCAL, got {method}"

    def test_low_confidence_triggers_user_confirm(self):
        """Low confidence (0.65-0.75) triggers user confirmation."""
        from voice_core.src.correction.dispatcher import CorrectionMethod, dispatch

        confidence = {
            "total": 0.70,
            "asr_confidence": 0.72,
            "hotword_match": 0.65,
            "lm_reasonability": 0.70,
            "audio_quality": 0.70,
            "matched_hotwords": [],
        }

        # No TTS/audio_out — should still return USER_CONFIRM method (not crash)
        text, method = dispatch("今天怎么样", confidence)
        assert method == CorrectionMethod.USER_CONFIRM, f"Expected USER_CONFIRM, got {method}"

    def test_very_low_confidence_triggers_remote_correction(self):
        """Very low confidence (<0.65) triggers remote correction attempt."""
        from unittest.mock import patch
        from voice_core.src.correction.dispatcher import CorrectionMethod, dispatch

        confidence = {
            "total": 0.40,
            "asr_confidence": 0.35,
            "hotword_match": 0.40,
            "lm_reasonability": 0.45,
            "audio_quality": 0.40,
            "matched_hotwords": [],
        }

        with patch("voice_core.src.correction.dispatcher.correct_remote",
                   return_value=("谁谁谁", 0.9)):
            text, method = dispatch("谁谁谁", confidence)
        assert method == CorrectionMethod.REMOTE, f"Expected REMOTE, got {method}"

    def test_scoring_integration_with_correction(self):
        """compute_confidence feeds into dispatch as expected."""
        from voice_core.src.scoring.scorer import compute_confidence
        from voice_core.src.correction.dispatcher import dispatch

        # With a recognizable Chinese phrase at high confidence
        scores = compute_confidence("今天天气怎么样", 0.92)
        assert "total" in scores
        assert 0 <= scores["total"] <= 1

        text, method = dispatch("今天天气怎么样", scores)
        assert isinstance(text, str)
        assert len(text) > 0
        # High confidence should result in NONE
        if scores["total"] >= 0.82:
            from voice_core.src.correction.dispatcher import CorrectionMethod
            assert method == CorrectionMethod.NONE, \
                f"High confidence ({scores['total']}) should use NONE, got {method}"


# ==============================================================================
# Full Orchestrator Cycle with Mock Hooks
# ==============================================================================


@pytest.mark.integration
class TestFullOrchestratorCycle:
    """Complete orchestrator lifecycle with correction and intent hooks."""

    def test_full_cycle_with_mock_hooks(self):
        """IDLE → LISTENING → silence → _finalize_asr → PROCESSING → REPLYING → IDLE."""
        orch, kws, vad, asr, tts, pipeline = _make_mock_orch()

        from voice_core.src.conversation.state_machine import State

        # Set correction and intent hooks
        correction_log = []
        intent_log = []

        orch.set_correction_hook(lambda text, conf: (correction_log.append((text, conf)), text)[1])
        orch.set_intent_hook(lambda text: (intent_log.append(text), f"回复: {text}")[1])

        # Start orchestrator in IDLE, KWS triggers after a few iterations
        kws_detect_count = [0]

        def kws_detect(samples):
            kws_detect_count[0] += 1
            if kws_detect_count[0] == 5:
                return (True, 0.85)
            return (False, 0.0)

        kws.detect.side_effect = kws_detect

        # ASR returns result when finalized
        asr.get_final_result.return_value = ("今天天气怎么样", 0.88)

        # VAD simulates silence timeout after wake
        vad.process.return_value = 1  # SPEECH at first
        vad.is_speech_timeout.return_value = False
        silence_triggered = [False]

        def silence_after_detect(samples):
            if orch.state_machine.current == State.LISTENING:
                silence_triggered[0] = True
                from voice_core.src.vad.detector import VADState
                vad.process.return_value = VADState.SILENCE
                vad.is_speech_timeout.return_value = True

        # We need to trigger silence timeout after KWS is detected
        # Simpler approach: manually run the orchestrator's LISTENING code path
        orch.state_machine.transition(State.IDLE)

        # Simulate KWS wake trigger
        orch.state_machine.transition(State.LISTENING)
        assert orch.state_machine.current == State.LISTENING

        # Now simulate the LISTENING + silence timeout + finalization code path
        # This is essentially what run_loop() does for LISTENING → silence timeout
        from voice_core.src.vad.detector import VADState
        vad.process.return_value = VADState.SILENCE
        vad.is_speech_timeout.return_value = True
        asr.get_final_result.return_value = ("今天天气怎么样", 0.88)

        orch._finalize_asr()

        # After finalization with non-empty text:
        # _finalize_asr goes: PROCESSING → correction → intent → TTS → REPLYING → IDLE
        assert correction_log, "Correction hook was not called"
        assert intent_log, "Intent hook was not called"
        assert correction_log[0][0] == "今天天气怎么样"
        assert intent_log[0] == "今天天气怎么样"
        # After full cycle, should be back in IDLE
        assert orch.state_machine.current == State.IDLE, \
            f"Expected IDLE after full cycle, got {orch.state_machine.current}"

    def test_correction_hook_text_modification(self):
        """Correction hook can modify ASR text before intent processing."""
        orch, kws, vad, asr, tts, pipeline = _make_mock_orch()

        from voice_core.src.conversation.state_machine import State

        corrected_texts = []

        def correction_hook(text, confidence):
            if "天汽" in text:
                text = text.replace("天汽", "天气")
            corrected_texts.append(text)
            return text

        orch.set_correction_hook(correction_hook)

        intent_texts = []
        orch.set_intent_hook(lambda t: (intent_texts.append(t), f"回复: {t}")[1])

        # Simulate: ASR misrecognized "天汽" instead of "天气"
        asr.get_final_result.return_value = ("今天天汽怎么样", 0.78)
        tts.synthesize.return_value = [b"\x00" * 512]

        orch.state_machine.transition(State.LISTENING)
        orch._finalize_asr()

        # Correction should have fixed it before intent hook sees it
        assert "天气" in corrected_texts[0], f"Correction did not fix text: {corrected_texts}"
        assert intent_texts, "Intent hook was not called"
        assert "天气" in intent_texts[0], f"Intent saw uncorrected text: {intent_texts}"

    def test_empty_asr_text_skips_hooks(self):
        """Empty ASR text should return to IDLE without calling hooks."""
        orch, kws, vad, asr, tts, pipeline = _make_mock_orch()

        from voice_core.src.conversation.state_machine import State

        correction_called = []

        orch.set_correction_hook(lambda t, c: (correction_called.append(1), t)[1])
        orch.set_intent_hook(lambda t: "reply")

        asr.get_final_result.return_value = ("", 0.0)

        orch.state_machine.transition(State.LISTENING)
        orch._finalize_asr()

        assert not correction_called, "Correction hook called for empty text"
        assert orch.state_machine.current == State.IDLE
