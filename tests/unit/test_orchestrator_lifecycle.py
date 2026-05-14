"""TDD tests for orchestrator stop mechanism (Phase 0.1)."""
import time
from unittest.mock import MagicMock

from voice_core.src.asr.language_detect import is_mixed
from voice_core.src.conversation.state_machine import ConversationStateMachine
from voice_core.src.vad.detector import VADState


def _make_orch():
    """Build a minimal orchestrator with mocked dependencies."""
    from voice_core.src.conversation.orchestrator import ConversationOrchestrator, AudioPipeline

    kws = MagicMock()
    kws.detect.return_value = (False, 0.0)

    vad = MagicMock()
    vad.process.return_value = VADState.SILENCE
    vad.is_speech_timeout.return_value = False

    asr = MagicMock()
    asr.accept_waveform.return_value = ""

    tts = MagicMock()
    tts.synthesize.return_value = []

    pipeline = MagicMock(spec=AudioPipeline)
    # Return 512 silent float samples per chunk
    pipeline.read_chunk.return_value = [0.0] * 512
    pipeline.audio_out = MagicMock()

    return ConversationOrchestrator(kws, vad, asr, tts, pipeline)


class TestOrchestratorStopMechanism:
    """Verify that run_loop() can be stopped via _running flag."""

    def test_stop_flag_stops_loop_quickly(self):
        """run_loop() must return within 0.5s when _running is False."""
        orch = _make_orch()
        orch._running = False  # Pre-set to false — should exit immediately
        start = time.monotonic()
        orch.run_loop()
        elapsed = time.monotonic() - start
        # Should exit near-instantly (allow 0.5s margin for test runner jitter)
        assert elapsed < 0.5, f"run_loop() took {elapsed:.3f}s to exit with _running=False"

    def test_stop_method_sets_running_false(self):
        """stop() should set _running to False and reset components."""
        orch = _make_orch()
        orch._running = True
        orch.stop()
        assert orch._running is False

    def test_loop_count_increments(self):
        """_loop_count should increment during run_loop()."""
        orch = _make_orch()
        orch._running = True
        initial_count = orch._loop_count

        import threading
        def _run_one_iteration():
            # Let the loop run for a brief moment
            time.sleep(0.05)
            orch._running = False

        t = threading.Thread(target=_run_one_iteration, daemon=True)
        t.start()
        orch.run_loop()
        t.join(timeout=1)

        assert orch._loop_count > initial_count, f"loop_count did not increment: {orch._loop_count}"
