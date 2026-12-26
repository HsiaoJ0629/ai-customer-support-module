import sqlite3
from datetime import datetime, timedelta, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY,
    company TEXT NOT NULL,
    source TEXT NOT NULL,
    title TEXT NOT NULL,
    text TEXT NOT NULL,
    embed_model TEXT NOT NULL,
    embedding BLOB NOT NULL
);
CREATE INDEX IF NOT EXISTS chunks_company ON chunks(company);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(title, text, tokenize='porter');

CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    company TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    content TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS messages_conversation ON messages(conversation_id);

-- A failed answer waiting for a person. Once approved, it is a learned Q&A.
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL,
    message_id INTEGER UNIQUE REFERENCES messages(id) ON DELETE SET NULL,
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    draft_question TEXT,
    draft_answer TEXT,
    question TEXT,
    answer TEXT
);

CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    company TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    action TEXT NOT NULL,
    review_id INTEGER NOT NULL,
    before TEXT,
    after TEXT
);
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit
BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit
BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END;
"""


def connect(path) -> sqlite3.Connection:
    # FastAPI may open and use a request's connection on different threads, never at once.
    con = sqlite3.connect(path, timeout=30, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA secure_delete = ON")  # overwrite deleted chats on disk
    return con


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def purge(con: sqlite3.Connection, days: int) -> int:
    """Delete old chats and any undecided or rejected reviews that came from them."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")
    with con:
        deleted = con.execute("DELETE FROM conversations WHERE updated_at < ?", (cutoff,)).rowcount
        con.execute("DELETE FROM reviews WHERE message_id IS NULL AND status != 'approved'")
    return deleted
