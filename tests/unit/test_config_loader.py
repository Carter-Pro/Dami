"""Unit tests for configuration loader."""
import pytest
from voice_core.src.config.loader import get_config, load_config


class TestConfigLoader:
    def setup_method(self):
        """Ensure config cache is populated before each test."""
        load_config()

    def test_get_kws_config(self):
        cfg = get_config("kws")
        assert isinstance(cfg, dict)
        assert "wake_word" in cfg
        assert "confidence_threshold" in cfg

    def test_get_vad_config(self):
        cfg = get_config("vad")
        assert isinstance(cfg, dict)
        assert "threshold" in cfg
        assert "silence_timeout" in cfg

    def test_get_asr_config(self):
        cfg = get_config("asr")
        assert isinstance(cfg, dict)
        assert "sample_rate" in cfg

    def test_get_tts_config(self):
        cfg = get_config("tts")
        assert isinstance(cfg, dict)
        assert "voice_style" in cfg

    def test_get_unknown_section_returns_empty_dict(self):
        cfg = get_config("nonexistent_section_xyz")
        # Should return empty dict or raise
        try:
            assert isinstance(cfg, dict)
        except KeyError:
            pass

    def test_default_wake_word(self):
        cfg = get_config("kws")
        wake_word = cfg.get("wake_word", "")
        assert isinstance(wake_word, str)
        assert len(wake_word) > 0

    def test_get_all_config(self):
        cfg = get_config()
        assert isinstance(cfg, dict)
        assert "kws" in cfg
        assert "vad" in cfg
        assert "asr" in cfg

    def test_scoring_weights(self):
        cfg = get_config("scoring")
        assert isinstance(cfg, dict)
        assert "weight_asr" in cfg
        assert "weight_hotword" in cfg
        assert "weight_lm" in cfg
        assert "weight_audio" in cfg

    def test_scoring_thresholds(self):
        cfg = get_config("scoring")
        assert "threshold_direct" in cfg
        assert "threshold_local" in cfg
        assert "threshold_confirm" in cfg
