from __future__ import annotations
"""Plugin storage repository for CRUD and toggle operations."""
import json
import logging
from typing import Any

from voice_core.src.storage.database import get_db

logger = logging.getLogger(__name__)


def register_plugin(name: str, version: str, description: str, permissions: list[str]) -> bool:
    db = get_db()
    try:
        db.execute(
            "INSERT INTO plugins (name, version, description, permissions) VALUES (?, ?, ?, ?)",
            (name, version, description, json.dumps(permissions)),
        )
        db.commit()
        return True
    except Exception as e:
        logger.warning("plugin_registration_failed", extra={"error": str(e)})
        return False


def get_all() -> list[dict[str, Any]]:
    db = get_db()
    rows = db.execute("SELECT * FROM plugins ORDER BY name").fetchall()
    result = []
    for r in rows:
        d = dict(r)
        d["permissions"] = json.loads(d.get("permissions", "[]"))
        d["enabled"] = bool(d.get("enabled", 1))
        result.append(d)
    return result


def get_by_name(name: str) -> dict[str, Any] | None:
    db = get_db()
    row = db.execute("SELECT * FROM plugins WHERE name = ?", (name,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["permissions"] = json.loads(d.get("permissions", "[]"))
    d["enabled"] = bool(d.get("enabled", 1))
    return d


def toggle_plugin(name: str, enabled: bool) -> bool:
    db = get_db()
    db.execute("UPDATE plugins SET enabled = ? WHERE name = ?", (int(enabled), name))
    db.commit()
    return db.total_changes > 0


def uninstall_plugin(name: str) -> bool:
    db = get_db()
    db.execute("DELETE FROM plugins WHERE name = ?", (name,))
    db.commit()
    return db.total_changes > 0
