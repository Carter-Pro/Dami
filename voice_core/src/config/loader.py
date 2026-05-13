"""YAML configuration loader with file watching for hot-reload."""
import logging
from pathlib import Path
from typing import Any

import yaml

CONFIG_DIR = Path.home() / ".voice_assistant" / "config"

DEFAULTS: dict[str, dict[str, Any]] = {
    "audio": {
        "input_device_index": 0,
        "output_device_index": 0,
        "input_sample_rate": 16000,
        "output_sample_rate": 22050,
        "chunk_size": 512,
    },
    "kws": {
        "wake_word": "大米大米",
        "confidence_threshold": 0.5,
        "model_path": "",
    },
    "vad": {
        "threshold": 0.5,
        "silence_timeout": 2.0,
        "min_speech_duration_ms": 500,
        "max_speech_duration_sec": 30.0,
    },
    "asr": {"sample_rate": 16000, "method": "streaming", "include_confidence": True},
    "tts": {
        "voice_style": "female_soft",
        "sample_rate": 22050,
        "streaming_enabled": True,
    },
    "scoring": {
        "weight_asr": 0.30,
        "weight_hotword": 0.30,
        "weight_lm": 0.20,
        "weight_audio": 0.20,
        "threshold_direct": 0.82,
        "threshold_local": 0.75,
        "threshold_confirm": 0.65,
    },
    "conversation": {
        "max_history": 50,
        "confirmation_timeout_sec": 5.0,
        "idle_timeout_sec": 5.0,
    },
    "rss": {
        "enabled": True,
        "interval_minutes": 60,
        "sources": [
            "https://rsshub.app/weibo/search/hot",
            "https://rsshub.app/zhihu/hot",
        ],
    },
    "hotword": {"max_entries": 1000, "weight_decay_per_day": 0.01},
}

logger = logging.getLogger(__name__)
_config_cache: dict[str, Any] = {}


def _load_file(name: str) -> dict[str, Any]:
    path = CONFIG_DIR / f"{name}.yaml"
    if not path.exists():
        return {}
    with open(path) as f:
        return yaml.safe_load(f) or {}


def load_config() -> dict[str, Any]:
    global _config_cache
    _config_cache = {}
    for section, defaults in DEFAULTS.items():
        file_values = _load_file(section)
        merged = {**defaults, **file_values}
        _config_cache[section] = merged
    return _config_cache


def get_config(section: str = "") -> dict[str, Any]:
    if not _config_cache:
        load_config()
    if section:
        return _config_cache.get(section, {})
    return _config_cache


def save_config(section: str, values: dict[str, Any]) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    path = CONFIG_DIR / f"{section}.yaml"
    existing = _load_file(section)
    existing.update(values)
    with open(path, "w") as f:
        yaml.dump(existing, f, allow_unicode=True)
    if section in _config_cache:
        _config_cache[section].update(values)
    logger.info("config_saved", extra={"section": section, "keys": list(values)})
