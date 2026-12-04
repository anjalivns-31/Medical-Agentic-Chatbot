import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

DB_PATH = "chat_history.db"


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _now():
    return datetime.now(timezone.utc).isoformat()


def init_db():
    with closing(_conn()) as conn, conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                sources TEXT,
                has_image INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_msg_conv ON messages(conversation_id, id)"
        )


def add_message(conversation_id, role, content, sources=None, has_image=False):
    now = _now()
    with closing(_conn()) as conn, conn:
        exists = conn.execute(
            "SELECT 1 FROM conversations WHERE id = ?", (conversation_id,)
        ).fetchone()
        if not exists:
            title = content.strip().replace("\n", " ")[:50] or "New chat"
            conn.execute(
                "INSERT INTO conversations (id, title, created_at, updated_at) "
                "VALUES (?, ?, ?, ?)",
                (conversation_id, title, now, now),
            )
        else:
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id),
            )
        conn.execute(
            "INSERT INTO messages "
            "(conversation_id, role, content, sources, has_image, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                conversation_id,
                role,
                content,
                json.dumps(sources or []),
                1 if has_image else 0,
                now,
            ),
        )


def get_messages(conversation_id, limit=None):
    with closing(_conn()) as conn:
        rows = conn.execute(
            "SELECT role, content, sources, has_image, created_at "
            "FROM messages WHERE conversation_id = ? ORDER BY id ASC",
            (conversation_id,),
        ).fetchall()

    messages = [
        {
            "role": r["role"],
            "content": r["content"],
            "sources": json.loads(r["sources"] or "[]"),
            "has_image": bool(r["has_image"]),
            "created_at": r["created_at"],
        }
        for r in rows
    ]
    if limit:
        messages = messages[-limit:]
    return messages


def list_conversations(limit=50):
    with closing(_conn()) as conn:
        rows = conn.execute(
            "SELECT id, title, updated_at FROM conversations "
            "ORDER BY updated_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def delete_conversation(conversation_id):
    with closing(_conn()) as conn, conn:
        conn.execute(
            "DELETE FROM messages WHERE conversation_id = ?", (conversation_id,)
        )
        conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))