import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src" / "askz"))
from store import anonymise, counts, log_question, unanswered  # noqa: E402


def test_email_link_and_phone_are_removed():
    text = "Mail me at ali.khan@gmail.com or call +92 336 5856052, see https://example.com/me"
    cleaned = anonymise(text)
    assert "ali.khan" not in cleaned and "5856052" not in cleaned and "example.com" not in cleaned
    assert "[email]" in cleaned and "[phone]" in cleaned and "[link]" in cleaned


def test_normal_question_is_unchanged_and_long_text_is_cut():
    assert anonymise("How long does a project take?") == "How long does a project take?"
    assert len(anonymise("a " * 500)) <= 300


def test_question_with_a_small_number_keeps_it():
    assert anonymise("Can you build it in 3 weeks?") == "Can you build it in 3 weeks?"


def test_only_unanswered_questions_are_listed_most_asked_first(tmp_path):
    db = tmp_path / "q.db"
    log_question("How long does a project take?", "answered", db)
    log_question("Who won the match?", "refused", db)
    log_question("Who won the match?", "refused", db)
    log_question("How much does it cost?", "blocked: price", db)
    rows = unanswered(db)
    assert [row[0] for row in rows] == ["Who won the match?", "How much does it cost?"]
    assert rows[0][2] == 2
    assert counts(db) == (4, 1)


def test_database_has_no_ip_or_identity_column(tmp_path):
    import sqlite3
    db = tmp_path / "q.db"
    log_question("Hello", "answered", db)
    columns = [row[1] for row in sqlite3.connect(db).execute("PRAGMA table_info(questions)")]
    assert columns == ["id", "asked_at", "question", "reason", "answered"]