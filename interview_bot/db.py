"""SQLite persistence layer for the Interview Prep Bot."""
import sqlite3
import json
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "interview_prep.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,
            level TEXT NOT NULL,
            mode TEXT NOT NULL,
            resume_text TEXT,
            status TEXT NOT NULL DEFAULT 'active',
            created_at TEXT NOT NULL,
            finished_at TEXT,
            overall_score REAL,
            verdict TEXT,
            summary TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS exchanges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            seq INTEGER NOT NULL,
            question TEXT NOT NULL,
            answer TEXT,
            score REAL,
            feedback TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions (id)
        )
    """)
    conn.commit()
    conn.close()


def create_session(role, level, mode, resume_text=None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO sessions (role, level, mode, resume_text, status, created_at) VALUES (?, ?, ?, ?, 'active', ?)",
        (role, level, mode, resume_text, datetime.utcnow().isoformat()),
    )
    conn.commit()
    session_id = cur.lastrowid
    conn.close()
    return session_id


def get_session(session_id):
    conn = get_conn()
    row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def list_sessions():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM sessions ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_exchange(session_id, seq, question):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO exchanges (session_id, seq, question, created_at) VALUES (?, ?, ?, ?)",
        (session_id, seq, question, datetime.utcnow().isoformat()),
    )
    conn.commit()
    exchange_id = cur.lastrowid
    conn.close()
    return exchange_id


def submit_answer(exchange_id, answer, score, feedback):
    conn = get_conn()
    conn.execute(
        "UPDATE exchanges SET answer = ?, score = ?, feedback = ? WHERE id = ?",
        (answer, score, json.dumps(feedback), exchange_id),
    )
    conn.commit()
    conn.close()


def get_exchanges(session_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM exchanges WHERE session_id = ? ORDER BY seq ASC", (session_id,)
    ).fetchall()
    conn.close()
    out = []
    for r in rows:
        d = dict(r)
        if d.get("feedback"):
            try:
                d["feedback"] = json.loads(d["feedback"])
            except (TypeError, json.JSONDecodeError):
                pass
        out.append(d)
    return out


def finish_session(session_id, overall_score, verdict, summary):
    conn = get_conn()
    conn.execute(
        "UPDATE sessions SET status = 'complete', finished_at = ?, overall_score = ?, verdict = ?, summary = ? WHERE id = ?",
        (datetime.utcnow().isoformat(), overall_score, verdict, summary, session_id),
    )
    conn.commit()
    conn.close()
