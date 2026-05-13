"""SQLite database initialization for hotwords, conversations, plugins, config."""
import sqlite3
from pathlib import Path

DB_DIR = Path.home() / ".voice_assistant" / "data"
DB_PATH = DB_DIR / "voice_assistant.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS hotwords (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL UNIQUE,
    pinyin TEXT,
    weight REAL NOT NULL DEFAULT 0.5,
    source TEXT NOT NULL DEFAULT 'preset',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    last_used_at TEXT NOT NULL DEFAULT (datetime('now')),
    usage_count INTEGER NOT NULL DEFAULT 0,
    ttl_days INTEGER NOT NULL DEFAULT 30,
    permanent INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    user_raw_text TEXT NOT NULL,
    corrected_text TEXT,
    final_text TEXT NOT NULL,
    confidence_score REAL NOT NULL,
    correction_method TEXT NOT NULL,
    plugin_called TEXT,
    reply_text TEXT NOT NULL,
    audio_quality_score REAL NOT NULL DEFAULT 1.0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    expires_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS plugins (
    name TEXT PRIMARY KEY,
    version TEXT NOT NULL,
    description TEXT NOT NULL,
    permissions TEXT NOT NULL DEFAULT '[]',
    enabled INTEGER NOT NULL DEFAULT 1,
    installed_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS system_config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_hotwords_weight ON hotwords(weight DESC);
CREATE INDEX IF NOT EXISTS idx_hotwords_source ON hotwords(source);
CREATE INDEX IF NOT EXISTS idx_conversations_created ON conversations(created_at DESC);
"""


def get_db() -> sqlite3.Connection:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db() -> None:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print(f"[db] Initialized at {DB_PATH}")
