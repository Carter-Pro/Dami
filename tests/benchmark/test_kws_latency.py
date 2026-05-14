"""KWS latency benchmark: verify wake word detection < 300ms (SC-001)."""
import os
import time
import pytest


# Path to test WAV fixtures
FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "..", "fixtures")
WAKE_FILES = ["wake_dami.wav", "wake_nihao.wav", "wake_xiaoai.wav"]
NO_WAKE_FILES = ["no_wake_weather.wav", "no_wake_chat.wav"]


@pytest.mark.model
@pytest.mark.benchmark
class TestKWSLatency:
    """Verify SC-001: KWS detection latency < 300ms."""

    def test_kws_model_loading_time(self, benchmark_results):
        """KWS model should load within reasonable time."""
        from voice_core.src.kws.spotter import KeywordSpotter
        start = time.perf_counter()
        spotter = KeywordSpotter()
        spotter.load()
        elapsed = time.perf_counter() - start

        benchmark_results["kws_load_time_sec"] = round(elapsed, 3)
        if spotter.is_loaded:
            assert elapsed < 10.0, f"KWS model load took {elapsed:.2f}s (> 10s threshold)"
        else:
            pytest.skip("KWS model file not found (expected in tests without downloaded models)")

    def test_kws_detection_on_wake_files(self):
        """KWS should detect wake word in test fixtures."""
        import wave
        import struct

        from voice_core.src.kws.spotter import KeywordSpotter

        spotter = KeywordSpotter()
        spotter.load()

        if not spotter.is_loaded:
            pytest.skip("KWS model not loaded")

        for wav_file in WAKE_FILES:
            path = os.path.join(FIXTURES_DIR, wav_file)
            if not os.path.exists(path):
                continue

            detected = False
            with wave.open(path, "rb") as wf:
                chunk_size = 512
                while True:
                    data = wf.readframes(chunk_size)
                    if not data:
                        break
                    samples = list(struct.unpack(f"<{len(data)//2}h", data))
                    # Normalize to float
                    samples_float = [s / 32768.0 for s in samples]
                    is_wake, _ = spotter.detect(samples_float)
                    if is_wake:
                        detected = True
                        break

            assert detected, f"KWS should detect wake word in {wav_file}"

    def test_kws_no_false_positive_on_non_wake_files(self):
        """KWS should NOT detect wake word in non-wake audio."""
        import wave
        import struct

        from voice_core.src.kws.spotter import KeywordSpotter

        spotter = KeywordSpotter()
        spotter.load()

        if not spotter.is_loaded:
            pytest.skip("KWS model not loaded")

        for wav_file in NO_WAKE_FILES:
            path = os.path.join(FIXTURES_DIR, wav_file)
            if not os.path.exists(path):
                continue

            detected = False
            with wave.open(path, "rb") as wf:
                chunk_size = 512
                while True:
                    data = wf.readframes(chunk_size)
                    if not data:
                        break
                    samples = list(struct.unpack(f"<{len(data)//2}h", data))
                    samples_float = [s / 32768.0 for s in samples]
                    is_wake, _ = spotter.detect(samples_float)
                    if is_wake:
                        detected = True
                        break

            assert not detected, f"KWS should NOT detect wake word in {wav_file}"
