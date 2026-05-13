from __future__ import annotations
"""SystemConfig accessor for global parameter key-value store."""
from voice_core.src.storage.database import get_db


DEFAULTS: dict[str, str] = {
    "audio_input_device": "0",
    "audio_output_device": "0",
    "voice_style": "female_soft",
    "confidence_direct": "0.82",
    "confidence_local": "0.75",
    "confidence_confirm": "0.65",
    "silence_timeout": "2.5",
    "confirmation_timeout": "5.0",
    "max_speech_duration": "30.0",
    "history_retention_days": "30",
    "rss_collection_enabled": "true",
    "rss_collection_interval": "60",
    "wake_feedback_type": "tts",
    "wake_feedback_text": "请说",
    "wake_feedback_chime_id": "default",
}


def get(key: str) -> str | None:
    db = get_db()
    row = db.execute("SELECT value FROM system_config WHERE key = ?", (key,)).fetchone()
    if row:
        return row["value"]
    return DEFAULTS.get(key)


def set_(key: str, value: str) -> None:
    db = get_db()
    db.execute(
        "INSERT OR REPLACE INTO system_config (key, value) VALUES (?, ?)",
        (key, value),
    )
    db.commit()


def get_all() -> dict[str, str]:
    result = dict(DEFAULTS)
    db = get_db()
    rows = db.execute("SELECT key, value FROM system_config").fetchall()
    for row in rows:
        result[row["key"]] = row["value"]
    return result


def set_many(updates: dict[str, str]) -> list[str]:
    db = get_db()
    updated = []
    for key, value in updates.items():
        db.execute(
            "INSERT OR REPLACE INTO system_config (key, value) VALUES (?, ?)",
            (key, value),
        )
        updated.append(key)
    db.commit()
    return updated
