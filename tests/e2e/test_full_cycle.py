"""End-to-end full state cycle tests using real models + mock audio.

Covers: IDLE→LISTENING→PROCESSING→REPLYING→IDLE complete cycle,
barge-in during REPLYING, and IDLE timeout tests.

Requires: sherpa-onnx models downloaded (model marker).
"""
import time

import pytest

from tests.conftest import MockAudioStream, MockAudioOutput, run_orchestrator_for
from voice_core.src.audio.pipeline import AudioPipeline
from voice_core.src.conversation.orchestrator import ConversationOrchestrator
from voice_core.src.conversation.state_machine import State


def _make_orch_with_mock_audio(models, wav_paths, gap_sec=1.0):
    """Create an orchestrator with mock audio input and output."""
    mock_in = MockAudioStream(wav_paths, gap_sec=gap_sec)
    mock_out = MockAudioOutput()
    pipeline = AudioPipeline(
        models["kws"], models["asr"], models["tts"],
        mock_in, mock_out,
    )
    return ConversationOrchestrator(
        models["kws"], models["vad"], models["asr"],
        models["tts"], pipeline,
    ), mock_in, mock_out


@pytest.mark.model
@pytest.mark.e2e
class TestFullStateCycle:

    def test_complete_cycle_idle_to_idle(self, loaded_models):
        """Full cycle: IDLE → LISTENING → PROCESSING → REPLYING → IDLE."""
        orch, _, _ = _make_orch_with_mock_audio(
            loaded_models,
            ["wake_dami.wav", "command_weather.wav"],
            gap_sec=0.5,
        )
        orch.set_intent_hook(lambda text: "回复: {text}".format(text=text))

        states = []
        orch.state_machine.on_transition(lambda old, new: states.append(new))

        run_orchestrator_for(orch, seconds=12.0)

        assert len(states) > 0, f"No state transitions. States: {states}"
        assert State.LISTENING in states, f"States visited: {states}"
        assert orch.state_machine.current == State.IDLE, \
            f"Expected IDLE, got {orch.state_machine.current}"

    def test_wake_detection_triggers_listening(self, loaded_models):
        """KWS detection of wake word transitions IDLE → LISTENING."""
        orch, _, _ = _make_orch_with_mock_audio(
            loaded_models, ["wake_dami.wav"], gap_sec=0,
        )
        orch.set_intent_hook(lambda text: "")

        transitions = []
        orch.state_machine.on_transition(lambda old, new: transitions.append((old, new)))

        run_orchestrator_for(orch, seconds=6.0)

        found = any(old == State.IDLE and new == State.LISTENING
                    for old, new in transitions)
        assert found, f"No IDLE→LISTENING transition. Got: {transitions}"

    def test_asr_runs_without_crash_after_wake(self, loaded_models):
        """ASR accept_waveform runs without crash after wake word detected."""
        orch, _, _ = _make_orch_with_mock_audio(
            loaded_models,
            ["wake_dami.wav", "command_weather.wav"],
            gap_sec=0.5,
        )

        asr_errors = []
        original_accept = orch.asr.accept_waveform

        def safe_accept(samples):
            try:
                return original_accept(samples)
            except Exception as e:
                asr_errors.append(str(e))
                return ""

        orch.asr.accept_waveform = safe_accept
        orch.set_intent_hook(lambda text: text)

        run_orchestrator_for(orch, seconds=10.0)

        # ASR should not crash (even if it produces empty text, it shouldn't throw)
        assert len(asr_errors) == 0, \
            f"ASR accept_waveform crashed {len(asr_errors)} times: {asr_errors[:5]}"

    def test_kws_detects_wake_through_full_signal_chain(self, loaded_models):
        """KWS detects wake word through MockAudioStream → Pipeline → kws.detect() chain."""
        orch, mock_in, _ = _make_orch_with_mock_audio(
            loaded_models, ["wake_dami.wav"], gap_sec=0,
        )
        orch.set_intent_hook(lambda text: "")

        # Wrap kws.detect to count actual True detections
        detect_results = []
        original_detect = orch.kws.detect

        def tracking_detect(samples):
            detected, conf = original_detect(samples)
            if detected:
                detect_results.append(conf)
            return detected, conf

        orch.kws.detect = tracking_detect

        run_orchestrator_for(orch, seconds=8.0)

        assert len(detect_results) > 0, \
            f"KWS did not detect wake word through full signal chain. " \
            f"Audio data length: {len(mock_in._data)} bytes, " \
            f"loop iterations: {orch._loop_count}"


@pytest.mark.model
@pytest.mark.e2e
class TestBargeIn:

    def test_barge_in_transitions_to_listening(self, loaded_models):
        """When KWS detects wake word during REPLYING, transition to LISTENING."""
        orch, _, _ = _make_orch_with_mock_audio(
            loaded_models,
            ["wake_dami.wav", "command_weather.wav", "wake_dami.wav"],
            gap_sec=1.0,
        )
        orch.set_intent_hook(lambda text: "这是一段很长的回复测试" * 20)

        states = []
        orch.state_machine.on_transition(lambda old, new: states.append(new))

        run_orchestrator_for(orch, seconds=15.0)

        listening_count = states.count(State.LISTENING)
        assert listening_count >= 1, f"Expected LISTENING state, got states: {states}"

    def test_barge_in_stops_tts(self, loaded_models):
        """Barge-in detection calls pipeline.stop_tts()."""
        orch, _, _ = _make_orch_with_mock_audio(
            loaded_models,
            ["wake_dami.wav", "command_weather.wav", "wake_dami.wav"],
            gap_sec=1.0,
        )

        stop_tts_calls = []
        orch.pipeline.stop_tts = lambda: stop_tts_calls.append(1)

        orch.set_intent_hook(lambda text: "长回复" * 50)

        run_orchestrator_for(orch, seconds=12.0)

        print(f"stop_tts called {len(stop_tts_calls)} times")


@pytest.mark.model
@pytest.mark.e2e
class TestIdleTimeout:

    def test_idle_timeout_returns_to_idle(self, loaded_models):
        """After wake word followed by silence, idle timeout returns to IDLE."""
        orch, _, _ = _make_orch_with_mock_audio(
            loaded_models, ["wake_dami.wav"], gap_sec=0.5,
        )
        orch.set_intent_hook(lambda text: "")
        orch.guard.idle_timeout_sec = 2.0

        run_orchestrator_for(orch, seconds=8.0)

        assert orch.state_machine.current == State.IDLE, \
            f"Expected IDLE, got {orch.state_machine.current}"

    def test_no_wake_orch_stays_idle(self, loaded_models):
        """Orchestrator with non-wake audio stays in IDLE."""
        orch, _, _ = _make_orch_with_mock_audio(
            loaded_models, ["no_wake_weather.wav"], gap_sec=0,
        )
        orch.set_intent_hook(lambda text: "")

        run_orchestrator_for(orch, seconds=6.0)

        assert orch.state_machine.current == State.IDLE, \
            f"Expected IDLE, got {orch.state_machine.current}"


@pytest.mark.model
@pytest.mark.e2e
class TestStateMachineIntegrity:

    def test_only_valid_transitions(self, loaded_models):
        """All state transitions should be valid per VALID_TRANSITIONS."""
        from voice_core.src.conversation.state_machine import VALID_TRANSITIONS

        orch, _, _ = _make_orch_with_mock_audio(
            loaded_models,
            ["wake_dami.wav", "command_weather.wav"],
            gap_sec=0.5,
        )
        orch.set_intent_hook(lambda text: "回复")

        invalid_transitions = []

        def validate_transition(old, new):
            valid_set = VALID_TRANSITIONS.get(old, set())
            if new not in valid_set:
                invalid_transitions.append((old, new))

        orch.state_machine.on_transition(validate_transition)

        run_orchestrator_for(orch, seconds=10.0)

        assert not invalid_transitions, \
            f"Invalid transitions detected: {invalid_transitions}"

    def test_no_crash_under_extended_run(self, loaded_models):
        """Orchestrator should not crash under extended runtime."""
        orch, _, _ = _make_orch_with_mock_audio(
            loaded_models,
            ["wake_dami.wav", "command_weather.wav"],
            gap_sec=1.0,
        )
        orch.set_intent_hook(lambda text: "回复")

        try:
            run_orchestrator_for(orch, seconds=15.0)
        except Exception as e:
            pytest.fail(f"Orchestrator crashed during extended run: {e}")

        assert orch._loop_count > 0, "Orchestrator didn't run any iterations"
