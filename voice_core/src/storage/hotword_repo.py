from __future__ import annotations
"""Hotword storage repository with LRU eviction and preset import."""
import logging
from datetime import datetime, timezone
from typing import Any

from voice_core.src.storage.database import get_db

logger = logging.getLogger(__name__)

MAX_ENTRIES = 1000


def add_hotword(text: str, weight: float = 0.5, source: str = "preset", pinyin: str | None = None) -> int | None:
    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO hotwords (text, pinyin, weight, source) VALUES (?, ?, ?, ?)",
            (text, pinyin, weight, source),
        )
        db.commit()
        return cur.lastrowid
    except Exception as e:
        logger.warning("hotword_add_failed", extra={"error": str(e)})
        return None


def get_all(limit: int = 100, offset: int = 0, sort_by: str = "weight") -> list[dict[str, Any]]:
    db = get_db()
    valid_sorts = {"weight", "created_at", "usage_count", "last_used_at"}
    col = sort_by if sort_by in valid_sorts else "weight"
    rows = db.execute(
        f"SELECT * FROM hotwords ORDER BY {col} DESC LIMIT ? OFFSET ?",
        (limit, offset),
    ).fetchall()
    return [dict(r) for r in rows]


def get_total_count() -> int:
    db = get_db()
    return db.execute("SELECT COUNT(*) FROM hotwords").fetchone()[0]


def get_by_text(text: str) -> dict[str, Any] | None:
    db = get_db()
    row = db.execute("SELECT * FROM hotwords WHERE text = ?", (text,)).fetchone()
    return dict(row) if row else None


def update_weight(text: str, delta: float) -> None:
    db = get_db()
    db.execute(
        "UPDATE hotwords SET weight = MIN(1.0, weight + ?), last_used_at = ?, usage_count = usage_count + 1 WHERE text = ?",
        (delta, datetime.now(timezone.utc).isoformat(), text),
    )
    db.commit()


def mark_permanent(text: str, ttl_extension_days: int = 30) -> None:
    db = get_db()
    db.execute(
        "UPDATE hotwords SET permanent = 1, ttl_days = ttl_days + ? WHERE text = ?",
        (ttl_extension_days, text),
    )
    db.commit()


def delete_hotword(hotword_id: int) -> bool:
    db = get_db()
    db.execute("DELETE FROM hotwords WHERE id = ?", (hotword_id,))
    db.commit()
    return db.total_changes > 0


def evict_if_needed() -> int:
    db = get_db()
    count = db.execute("SELECT COUNT(*) FROM hotwords").fetchone()[0]
    if count <= MAX_ENTRIES:
        return 0
    excess = count - MAX_ENTRIES
    db.execute(
        """DELETE FROM hotwords WHERE id IN (
            SELECT id FROM hotwords WHERE permanent = 0
            ORDER BY weight ASC, last_used_at ASC LIMIT ?
        )""",
        (excess,),
    )
    db.commit()
    return db.total_changes


def search_matches(text_segments: list[str]) -> list[dict[str, Any]]:
    db = get_db()
    matched = []
    for seg in text_segments:
        rows = db.execute(
            "SELECT * FROM hotwords WHERE text LIKE ? ORDER BY weight DESC LIMIT 10",
            (f"%{seg}%",),
        ).fetchall()
        matched.extend([dict(r) for r in rows])
    return matched


def import_preset(preset_words: list[dict[str, Any]]) -> int:
    count = 0
    for item in preset_words:
        if add_hotword(
            text=item["text"],
            weight=item.get("weight", 0.5),
            source="preset",
            pinyin=item.get("pinyin"),
        ):
            count += 1
    return count
