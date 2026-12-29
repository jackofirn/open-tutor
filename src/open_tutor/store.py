"""The student's record: one SQLite file. Attempts are only ever added, and levels are worked out from them."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS attempts (
  id INTEGER PRIMARY KEY, course TEXT NOT NULL, question TEXT NOT NULL, answer TEXT NOT NULL,
  correct INTEGER NOT NULL, help INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS help (
  id INTEGER PRIMARY KEY, course TEXT NOT NULL, question TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('hint', 'tutor', 'solution')), at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY, course TEXT NOT NULL, page TEXT NOT NULL, role TEXT NOT NULL,
  text TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notes (
  id INTEGER PRIMARY KEY, course TEXT NOT NULL, topic TEXT NOT NULL, text TEXT NOT NULL, at TEXT NOT NULL);
"""


def now() -> datetime:
    return datetime.now().replace(microsecond=0)


@contextmanager
def db():
    """Open the record, commit if the block succeeds, and always close it."""
    path = config.data_dir() / "progress.db"
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=15)
    con.row_factory = sqlite3.Row
    try:
        con.executescript(SCHEMA)
        with con:
            yield con
    finally:
        con.close()


def rows(sql: str, *args) -> list[dict]:
    with db() as con:
        return [dict(r) for r in con.execute(sql, args)]


def attempts(course: str) -> list[dict]:
    return rows("SELECT * FROM attempts WHERE course=? ORDER BY id", course)


def help_since_attempt(course: str, question: str) -> list[dict]:
    """Hints, tutor chats and opened solutions since the last answer, today only."""
    return rows(
        "SELECT * FROM help WHERE course=? AND question=? AND substr(at,1,10)=? AND at >= "
        "COALESCE((SELECT MAX(at) FROM attempts WHERE course=? AND question=?), '') ORDER BY id",
        course, question, now().date().isoformat(), course, question)


def help_today(course: str, question: str, kind: str) -> int:
    return len(rows("SELECT id FROM help WHERE course=? AND question=? AND kind=? AND substr(at,1,10)=?",
                    course, question, kind, now().date().isoformat()))


def add_help(course: str, question: str, kind: str) -> None:
    with db() as con:
        con.execute("INSERT INTO help (course, question, kind, at) VALUES (?,?,?,?)",
                    (course, question, kind, now().isoformat()))


def add_attempt(course: str, question: str, answer: str, correct: bool) -> None:
    helped = len(help_since_attempt(course, question))
    with db() as con:
        con.execute("INSERT INTO attempts (course, question, answer, correct, help, at) VALUES (?,?,?,?,?,?)",
                    (course, question, answer[:400], int(correct), helped, now().isoformat()))


def messages(course: str, page: str) -> list[dict]:
    return rows("SELECT role, text FROM messages WHERE course=? AND page=? ORDER BY id", course, page)


def add_message(course: str, page: str, role: str, text: str) -> None:
    with db() as con:
        con.execute("INSERT INTO messages (course, page, role, text, at) VALUES (?,?,?,?,?)",
                    (course, page, role, text, now().isoformat()))


def notes(course: str, topic: str = "") -> list[dict]:
    return [n for n in rows("SELECT * FROM notes WHERE course=? ORDER BY id", course) if topic in ("", n["topic"])]


def add_note(course: str, topic: str, text: str) -> None:
    with db() as con:
        con.execute("INSERT INTO notes (course, topic, text, at) VALUES (?,?,?,?)",
                    (course, topic, text[:4000], now().isoformat()))


def delete_note(course: str, note_id: int) -> None:
    with db() as con:
        con.execute("DELETE FROM notes WHERE course=? AND id=?", (course, note_id))
