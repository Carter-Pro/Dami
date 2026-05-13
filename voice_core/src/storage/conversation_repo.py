from __future__ import annotations
"""Conversation storage repository with auto-cleanup."""
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from voice_core.src.storage.database import get_db


def create_conversation(
    user_raw_text: str,
    final_text: str,
    confidence_score: float,
    correction_method: str,
    reply_text: str,
    audio_quality_score: float = 1.0,
    corrected_text: str | None = None,
    plugin_called: str | None = None,
) -> str:
    conv_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=30)
    db = get_db()
    db.execute(
        """INSERT INTO conversations
           (id, user_raw_text, corrected_text, final_text, confidence_score,
            correction_method, plugin_called, reply_text, audio_quality_score, expires_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            conv_id,
            user_raw_text,
            corrected_text,
            final_text,
            confidence_score,
            correction_method,
            plugin_called,
            reply_text,
            audio_quality_score,
            expires.isoformat(),
        ),
    )
    db.commit()
    return conv_id


def get_conversations(limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
    db = get_db()
    rows = db.execute(
        "SELECT * FROM conversations ORDER BY created_at DESC LIMIT ? OFFSET ?",
        (limit, offset),
    ).fetchall()
    return [dict(r) for r in rows]


def get_total_count() -> int:
    db = get_db()
    return db.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]


def delete_conversation(conv_id: str) -> bool:
    db = get_db()
    db.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
    db.commit()
    return db.total_changes > 0


def cleanup_expired(retention_days: int = 30) -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days + 1)
    db = get_db()
    db.execute("DELETE FROM conversations WHERE expires_at < ?", (cutoff.isoformat(),))
    db.commit()
    return db.total_changes
