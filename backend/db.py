import sqlite3
import json
from datetime import datetime
from pathlib import Path

DB_PATH = Path("data/app.db")


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init():
    with _conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS documents(
            filename TEXT PRIMARY KEY, status TEXT, chunks INTEGER DEFAULT 0,
            error TEXT, created_at TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS messages(
            id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT,
            role TEXT, content TEXT, sources TEXT, created_at TEXT)""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_session ON messages(session_id)")


def upsert_document(filename, status):
    with _conn() as c:
        c.execute(
            """INSERT INTO documents(filename, status, created_at) VALUES(?,?,?)
               ON CONFLICT(filename) DO UPDATE SET status=excluded.status, error=NULL""",
            (filename, status, datetime.now().isoformat()),
        )


def set_document_status(filename, status, chunks=0, error=None):
    with _conn() as c:
        c.execute(
            "UPDATE documents SET status=?, chunks=?, error=? WHERE filename=?",
            (status, chunks, error, filename),
        )


def list_documents():
    with _conn() as c:
        rows = c.execute("SELECT * FROM documents ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]


def delete_document(filename):
    with _conn() as c:
        c.execute("DELETE FROM documents WHERE filename=?", (filename,))


def add_message(session_id, role, content, sources=None):
    with _conn() as c:
        c.execute(
            "INSERT INTO messages(session_id, role, content, sources, created_at) VALUES(?,?,?,?,?)",
            (session_id, role, content, json.dumps(sources, ensure_ascii=False) if sources else None,
             datetime.now().isoformat()),
        )


def get_history(session_id, limit=6):
    with _conn() as c:
        rows = c.execute(
            "SELECT role, content FROM messages WHERE session_id=? ORDER BY id DESC LIMIT ?",
            (session_id, limit),
        ).fetchall()
    return [dict(r) for r in reversed(rows)]


def get_messages(session_id):
    with _conn() as c:
        rows = c.execute(
            "SELECT role, content, sources, created_at FROM messages WHERE session_id=? ORDER BY id",
            (session_id,),
        ).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        d["sources"] = json.loads(d["sources"]) if d["sources"] else None
        result.append(d)
    return result