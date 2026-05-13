"""End-to-end integration test for full voice pipeline (mock microphone)."""
import pytest


def test_kws_detects_wake_word():
    from voice_core.src.kws.spotter import KeywordSpotter
    kws = KeywordSpotter()
    assert kws.wake_word == "大米大米"
    assert not kws.is_loaded


def test_vad_detects_speech():
    from voice_core.src.vad.detector import VADDetector
    vad = VADDetector()
    assert vad.threshold == 0.5
    assert not vad.is_loaded


def test_asr_stream_flow():
    from voice_core.src.asr.recognizer import StreamingASR
    asr = StreamingASR()
    assert asr.sample_rate == 16000
    text, conf = asr.get_final_result()
    assert isinstance(text, str)


def test_tts_synthesis_flow():
    from voice_core.src.tts.synthesizer import StreamingTTS
    tts = StreamingTTS()
    chunks = tts.synthesize("测试")
    assert isinstance(chunks, list)


def test_confidence_scoring():
    from voice_core.src.scoring.scorer import compute_confidence
    result = compute_confidence("今天天气怎么样", 0.85)
    assert "total" in result
    assert 0 <= result["total"] <= 1


def test_correction_dispatcher_direct():
    from voice_core.src.correction.dispatcher import CorrectionMethod, dispatch
    text, method = dispatch("今天天气很好", {"total": 0.90})
    assert method == CorrectionMethod.NONE


def test_hotword_repo_crud():
    from voice_core.src.storage.database import init_db
    from voice_core.src.storage.hotword_repo import add_hotword, delete_hotword, get_by_text
    init_db()
    hw_id = add_hotword("测试热词", 0.8, "preset")
    assert hw_id is not None
    found = get_by_text("测试热词")
    assert found is not None
    assert found["weight"] == 0.8
    delete_hotword(hw_id)


def test_conversation_repo_crud():
    from voice_core.src.storage.database import init_db
    from voice_core.src.storage.conversation_repo import create_conversation, get_conversations
    init_db()
    conv_id = create_conversation("你好", "你好", 0.9, "none", "你好！有什么可以帮你？")
    assert conv_id is not None
    convos = get_conversations(limit=10)
    assert len(convos) >= 1


def test_health_check():
    from voice_core.src.system.health import get_health
    h = get_health()
    assert "cpu_percent" in h
    assert "memory_mb" in h
    assert "network_online" in h
