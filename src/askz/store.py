"""Question log in SQLite. Questions are anonymised before they are saved.

We save the text of the question (with emails, phone numbers and links removed), the time, and
what the assistant did. We never save the visitor's IP address or any other identity.
"""

import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

DB_FILE = Path("data/questions.db")
MAX_LENGTH = 300

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
LINK = re.compile(r"(?:https?://|www\.)\S+", re.I)
PHONE = re.compile(r"(?<!\w)\+?\d[\d\s().-]{6,}\d")
LONG_NUMBER = re.compile(r"\d{5,}")


def anonymise(text):
    """Remove emails, links, phone numbers and long numbers. Names cannot be removed reliably."""
    text = EMAIL.sub("[email]", text)
    text = LINK.sub("[link]", text)
    text = PHONE.sub("[phone]", text)
    text = LONG_NUMBER.sub("[number]", text)
    return " ".join(text.split())[:MAX_LENGTH]


def connect(db_file):
    db_file = Path(db_file)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_file)
    connection.execute(
        "CREATE TABLE IF NOT EXISTS questions ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, asked_at TEXT NOT NULL, "
        "question TEXT NOT NULL, reason TEXT NOT NULL, answered INTEGER NOT NULL)"
    )
    return connection


def log_question(question, reason, db_file=DB_FILE):
    """Save one question. `reason` is the result of guarded_answer: answered, refused, blocked: ..."""
    asked_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with closing(connect(db_file)) as connection, connection:
        connection.execute(
            "INSERT INTO questions (asked_at, question, reason, answered) VALUES (?, ?, ?, ?)",
            (asked_at, anonymise(question), reason, 1 if reason == "answered" else 0),
        )


def unanswered(db_file=DB_FILE, limit=100):
    """Questions that were not answered, the most often asked first: (question, reason, times, last_asked)."""
    with closing(connect(db_file)) as connection:
        return connection.execute(
            "SELECT question, reason, COUNT(*) AS times, MAX(asked_at) FROM questions "
            "WHERE answered = 0 GROUP BY question, reason ORDER BY times DESC, MAX(asked_at) DESC LIMIT ?",
            (limit,),
        ).fetchall()


def counts(db_file=DB_FILE):
    """(total questions, answered questions)."""
    with closing(connect(db_file)) as connection:
        total, answered = connection.execute("SELECT COUNT(*), COALESCE(SUM(answered), 0) FROM questions").fetchone()
    return total, answered