import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "solutions.db")


def _connect():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    return sqlite3.connect(DB_PATH)


def init_db():
    with _connect() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS solutions ("
            "  error_code TEXT PRIMARY KEY,"
            "  solution TEXT NOT NULL,"
            "  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
            ")"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS favorites ("
            "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "  error_code TEXT,"
            "  content TEXT NOT NULL,"
            "  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
            ")"
        )


def get_solution(error_code: str) -> str | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT solution FROM solutions WHERE error_code = ?", (error_code.upper(),)
        ).fetchone()
        return row[0] if row else None


def upsert_solution(error_code: str, solution: str):
    with _connect() as conn:
        conn.execute(
            "INSERT INTO solutions (error_code, solution, updated_at) VALUES (?, ?, ?)"
            " ON CONFLICT(error_code) DO UPDATE SET solution=excluded.solution, updated_at=excluded.updated_at",
            (error_code.upper(), solution, datetime.now().isoformat()),
        )


def get_all_solutions() -> list[dict]:
    with _connect() as conn:
        rows = conn.execute("SELECT error_code, solution, updated_at FROM solutions ORDER BY error_code").fetchall()
        return [{"error_code": r[0], "solution": r[1], "updated_at": r[2]} for r in rows]


def add_favorite(error_code: str, content: str):
    with _connect() as conn:
        conn.execute(
            "INSERT INTO favorites (error_code, content, created_at) VALUES (?, ?, ?)",
            (error_code.upper() if error_code else "", content, datetime.now().isoformat()),
        )


def get_all_favorites() -> list[dict]:
    with _connect() as conn:
        rows = conn.execute("SELECT id, error_code, content, created_at FROM favorites ORDER BY created_at DESC").fetchall()
        return [{"id": r[0], "error_code": r[1], "content": r[2], "created_at": r[3]} for r in rows]
