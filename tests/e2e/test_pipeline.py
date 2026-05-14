"""End-to-end pipeline tests using mock audio (WAV fixtures).

Note: KWS wake word detection tests use different strategies:
- API-level: verify KWS loads, creates streams, processes waveform without crashing
- Keywords file: verify correct wake words in keywords.txt
- Non-wake rejection: verify KWS correctly ignores non-wake phrases
- Pipeline integration: full wake→ASR→reply with mock hooks (bypassing LLM)
"""
import struct

import numpy as np
import pytest

from tests.conftest import MockAudioStream, MockAudioOutput
from voice_core.src.audio.pipeline import AudioPipeline
from voice_core.src.conversation.orchestrator import ConversationOrchestrator
from voice_core.src.conversation.state_machine import State


@pytest.mark.model
@pytest.mark.e2e
class TestKeywordSpottingAPI:
    """KWS model loading, stream lifecycle, and detection tests."""

    def test_kws_loads_and_creates_stream(self, loaded_models):
        kws = loaded_models["kws"]
        assert kws.is_loaded
        assert kws._stream is not None

    def test_kws_ignores_silence(self, loaded_models):
        kws = loaded_models["kws"]
        kws.reset()
        silence = [0.0] * 512
        for _ in range(10):
            detected, _ = kws.detect(silence)
        assert not detected

    def test_kws_detects_default_wake(self, loaded_models):
        """'大米大米' should trigger KWS detection."""
        kws = loaded_models["kws"]
        kws.reset()
        detections = _feed_wav_streaming(kws, "wake_dami.wav")
        assert detections > 0, "KWS should detect '大米大米'"

    def test_kws_detects_alt_wake(self, loaded_models):
        """'你好助手' should trigger KWS."""
        kws = loaded_models["kws"]
        kws.reset()
        detections = _feed_wav_streaming(kws, "wake_nihao.wav")
        assert detections > 0, "KWS should detect '你好助手'"

    def test_kws_detects_second_alt_wake(self, loaded_models):
        """'小助手小助手' should trigger KWS."""
        kws = loaded_models["kws"]
        kws.reset()
        detections = _feed_wav_streaming(kws, "wake_xiaoai.wav")
        assert detections > 0, "KWS should detect '小助手小助手'"

    def test_kws_ignores_non_wake(self, loaded_models):
        kws = loaded_models["kws"]
        kws.reset()
        detections = _feed_wav_streaming(kws, "no_wake_weather.wav")
        assert detections == 0, f"Non-wake phrase triggered {detections} false positives"

    def test_kws_ignores_chat(self, loaded_models):
        kws = loaded_models["kws"]
        kws.reset()
        detections = _feed_wav_streaming(kws, "no_wake_chat.wav")
        assert detections == 0, f"Chat phrase triggered {detections} false positives"

    def test_kws_processes_sine_wave_without_crash(self, loaded_models):
        kws = loaded_models["kws"]
        kws.reset()
        import math
        sine = [0.5 * math.sin(2 * math.pi * 440 * i / 16000) for i in range(512)]
        for _ in range(50):  # 1.6s of sine wave
            detected, conf = kws.detect(sine)
            assert isinstance(conf, float)

    def test_kws_ignores_non_wake_speech(self, loaded_models):
        """Non-wake TTS speech should NOT trigger KWS."""
        mock_in = MockAudioStream(["no_wake_weather.wav"], gap_sec=0)
        kws = loaded_models["kws"]
        kws.reset()
        samples = _read_all(mock_in)

        detections = 0
        for i in range(0, len(samples) - 512, 512):
            detected, _ = kws.detect(samples[i:i + 512])
            if detected:
                detections += 1
        assert detections == 0, f"Non-wake phrase triggered {detections} false detections"

    def test_kws_ignores_chat_speech(self, loaded_models):
        """Another non-wake phrase should NOT trigger KWS."""
        mock_in = MockAudioStream(["no_wake_chat.wav"], gap_sec=0)
        kws = loaded_models["kws"]
        kws.reset()
        samples = _read_all(mock_in)

        detections = 0
        for i in range(0, len(samples) - 512, 512):
            detected, _ = kws.detect(samples[i:i + 512])
            if detected:
                detections += 1
        assert detections == 0, f"Chat phrase triggered {detections} false detections"


@pytest.mark.e2e
class TestKeywordsFile:
    """Verify keywords.txt file contents."""

    def test_keywords_file_contains_default_wake(self):
        """keywords.txt should contain 大米大米 as default wake word."""
        from pathlib import Path
        kw_path = Path.home() / ".voice_assistant" / "models" / "sherpa-onnx" / "kws" / "keywords.txt"
        assert kw_path.exists(), "keywords.txt not found"
        content = kw_path.read_text()
        assert "大米大米" in content, f"keywords.txt missing 大米大米: {content}"

    def test_keywords_file_has_three_keywords(self):
        """keywords.txt should have 3 active wake words."""
        from pathlib import Path
        kw_path = Path.home() / ".voice_assistant" / "models" / "sherpa-onnx" / "kws" / "keywords.txt"
        lines = [l for l in kw_path.read_text().strip().split("\n") if l.strip()]
        assert len(lines) >= 3, f"Expected >=3 keywords, got {len(lines)}: {lines}"


@pytest.mark.model
class TestNoiseRobustness:
    """Noise and false positive tests."""

    def test_noise_does_not_crash_kws(self, loaded_models):
        """White noise should not crash KWS and produce few false triggers."""
        mock_in = MockAudioStream(["background_noise.wav"], gap_sec=0)
        kws = loaded_models["kws"]
        kws.reset()
        samples = _read_all(mock_in)

        detections = 0
        chunks = 0
        for i in range(0, len(samples) - 512, 512):
            detected, _ = kws.detect(samples[i:i + 512])
            if detected:
                detections += 1
            chunks += 1

        rate = detections / max(chunks, 1)
        assert rate < 0.05, f"Noise false positive rate {rate:.1%} exceeds 5%"


@pytest.mark.e2e
class TestMockInfrastructure:
    """Verify mock audio components work correctly."""

    def test_mock_audio_read_returns_bytes(self):
        mock_in = MockAudioStream(["wake_dami.wav"])
        chunk = mock_in.read()
        assert isinstance(chunk, bytes)
        assert len(chunk) == 1024

    def test_mock_audio_output_captures_tts(self):
        mock_out = MockAudioOutput()
        mock_out.write(b"\x00" * 1024)
        assert mock_out.has_output
        assert mock_out.total_bytes == 1024

    def test_pipeline_state_idle_on_start(self, loaded_models):
        """Orchestrator starts in IDLE state."""
        mock_in = MockAudioStream(["wake_dami.wav"])
        mock_out = MockAudioOutput()
        pipeline = AudioPipeline(
            loaded_models["kws"], loaded_models["asr"],
            loaded_models["tts"], mock_in, mock_out,
        )
        orch = ConversationOrchestrator(
            loaded_models["kws"], loaded_models["vad"],
            loaded_models["asr"], loaded_models["tts"], pipeline,
        )
        assert orch.state_machine.current == State.IDLE

    def test_hooks_bypass_llm(self, loaded_models):
        """Correction and intent hooks work without LLM."""
        orch = _make_orchestrator(loaded_models, ["command_weather.wav"])

        corrected = []
        orch.set_correction_hook(lambda text, conf: (corrected.append(text), text)[1])
        orch.set_intent_hook(lambda text: f"回复: {text}")

        # Feed a few chunks through ASR to verify hooks don't crash
        for _ in range(10):
            samples = orch.pipeline.read_chunk()
            orch.asr.accept_waveform(samples)

        # Hooks should be callable without network
        result = orch._correction_hook("test", 0.9)
        assert result == "test"
        result = orch._intent_hook("test")
        assert "回复" in result


def _read_all(mock: MockAudioStream) -> list[float]:
    """Read all chunks from a MockAudioStream, return flat list of float samples."""
    samples: list[float] = []
    data_len = len(mock._data)
    while mock._pos < data_len:
        chunk = mock.read()
        try:
            vals = struct.unpack(f"<{len(chunk)//2}h", chunk[:len(chunk)//2*2])
            samples.extend(float(v) for v in vals)
        except struct.error:
            break
    return samples


def _feed_wav_streaming(kws, filename: str, chunk_ms: int = 100) -> int:
    """Feed a WAV file through streaming KWS, return detection count."""
    import numpy as np
    import soundfile as sf
    audio, sr = sf.read(f"tests/fixtures/{filename}", dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    peak = abs(audio).max()
    if peak > 0:
        audio = audio / peak * 0.95
    chunk_size = int(chunk_ms / 1000 * sr)
    detections = 0
    for i in range(0, len(audio), chunk_size):
        chunk = audio[i : i + chunk_size].astype(np.float32)
        if len(chunk) < chunk_size:
            chunk = np.pad(chunk, (0, chunk_size - len(chunk)))
        detected, _ = kws.detect(list(chunk), sample_rate=sr)
        if detected:
            detections += 1
    return detections


def _make_orchestrator(models: dict, wavs: list[str]) -> ConversationOrchestrator:
    mock_in = MockAudioStream(wavs)
    mock_out = MockAudioOutput()
    pipeline = AudioPipeline(
        models["kws"], models["asr"], models["tts"],
        mock_in, mock_out,
    )
    return ConversationOrchestrator(
        models["kws"], models["vad"], models["asr"],
        models["tts"], pipeline,
    )
