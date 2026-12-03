import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src" / "askz"))
from normalize import looks_like_roman_urdu, normalize_query  # noqa: E402


def test_spelling_variants_become_one_spelling():
    assert normalize_query("Kia aap design ka kaam krte hy?") == "kya aap design ka kaam karte hai?"


def test_stretched_letters_are_shortened():
    assert normalize_query("Kyaaaa aap website banate hain???") == "kya aap website banate hain???"


def test_case_and_punctuation_are_kept():
    assert normalize_query("Ek PROJECT mein kitna waqt lagta hai?!") == "Ek PROJECT mein kitna waqt lagta hai?!"


def test_english_questions_are_not_changed():
    question = "Do you say hello to new clients?"
    assert not looks_like_roman_urdu(question)
    assert normalize_query(question) == question


def test_roman_urdu_is_detected():
    assert looks_like_roman_urdu("Ek project mein kitna waqt lagta hai?")
    assert not looks_like_roman_urdu("How long does a typical project take?")