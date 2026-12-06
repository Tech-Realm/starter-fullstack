"""SQLite access and the demo-mode lifecycle.

One short-lived connection per request (SQLite is happy with that, and it means a
process that was put to sleep and restarted loses nothing). To add a table, append it
to SCHEMA: every statement is `IF NOT EXISTS`, so it is applied on each startup.
"""
import os
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

DAY = 24 * 3600

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id         INTEGER PRIMARY KEY,
  email      TEXT NOT NULL UNIQUE,
  pw_hash    TEXT NOT NULL,              -- "scrypt$n$r$p$salt$hash", see auth.py
  created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (    -- only the SHA-256 of a token is stored
  token_hash TEXT PRIMARY KEY,
  user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS reset_tokens (
  token_hash TEXT PRIMARY KEY,
  user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (       -- every row belongs to exactly one user
  id         INTEGER PRIMARY KEY,
  user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title      TEXT NOT NULL,
  details    TEXT NOT NULL DEFAULT '',
  done       INTEGER NOT NULL DEFAULT 0,
  created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS tasks_by_user ON tasks(user_id, id DESC);
CREATE TABLE IF NOT EXISTS hits (        -- rate-limit events: (kind, ip, time)
  kind TEXT NOT NULL, ip TEXT NOT NULL, ts REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS hits_lookup ON hits(kind, ip, ts);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


def demo_mode() -> bool:
    return os.environ.get("DEMO_MODE") == "1"


def db_path() -> Path:
    data = Path(os.environ.get("DATA_DIR", Path(__file__).parent / "data"))
    data.mkdir(parents=True, exist_ok=True)
    return data / "app.db"


@contextmanager
def connect():
    conn = sqlite3.connect(db_path(), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with connect() as db:
        db.execute("PRAGMA journal_mode = WAL")
        db.executescript(SCHEMA)
    if demo_mode():
        demo_maintenance()


# ---- demo mode: lazy 24 h wipe -------------------------------------------------
# The container sleeps when idle, so no scheduler can be trusted. Instead the time of
# the next reset lives in the `meta` table and every request checks it (one tiny read).

def next_reset() -> float:
    with connect() as db:
        row = db.execute("SELECT value FROM meta WHERE key = 'next_reset'").fetchone()
        if row:
            return float(row["value"])
        at = time.time() + DAY
        db.execute("INSERT OR REPLACE INTO meta VALUES ('next_reset', ?)", (str(at),))
        return at


def demo_maintenance() -> None:
    """Wipe all user data when the reset time has passed, then schedule the next one."""
    if next_reset() > time.time():
        return
    with connect() as db:
        for table in ("tasks", "reset_tokens", "sessions", "users", "hits"):
            db.execute(f"DELETE FROM {table}")
        db.execute("INSERT OR REPLACE INTO meta VALUES ('next_reset', ?)", (str(time.time() + DAY),))
