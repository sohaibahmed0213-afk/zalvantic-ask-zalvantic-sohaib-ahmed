import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src" / "askz"))
from answer import REFUSAL, answer_question, build_prompt, cited_numbers, format_answer, is_refusal  # noqa: E402

CHUNKS = [
    {"id": "faq-h1", "source": "faq.md", "text": "Most projects take between 2 and 8 weeks."},
    {"id": "faq-h2", "source": "faq.md", "text": "Flexible retainer packages cover support."},
    {"id": "about-h1", "source": "about.md", "text": "Zalvantic builds software."},
]


def retrieve(_text):
    return [(1.0, chunk) for chunk in CHUNKS]


def test_prompt_numbers_the_sources_and_has_the_question():
    prompt = build_prompt("How long?", CHUNKS)
    assert "[1] Most projects take" in prompt
    assert "[3] Zalvantic builds software." in prompt
    assert "Question: How long?" in prompt
    assert REFUSAL in prompt


def test_cited_numbers_ignores_numbers_that_do_not_exist():
    assert cited_numbers("Two to eight weeks [1][3]. Also [9].", 3) == [1, 3]


def test_refusal_is_detected_with_a_curly_apostrophe():
    assert is_refusal("I don\u2019t have that information.")
    assert not is_refusal("Projects take 2 to 8 weeks [1].")


def test_cited_answer_lists_its_sources():
    result = answer_question("How long?", retrieve, lambda prompt: "Two to eight weeks [1].")
    assert result["reason"] == "answered"
    assert result["sources"] == [{"number": 1, "id": "faq-h1", "source": "faq.md"}]
    assert "Sources:" in format_answer(result)


def test_answer_without_a_citation_is_replaced_by_the_refusal():
    result = answer_question("How long?", retrieve, lambda prompt: "Two to eight weeks.")
    assert result["answer"] == REFUSAL
    assert result["reason"] == "no citation"
    assert result["sources"] == []


def test_refusal_has_no_sources():
    result = answer_question("Capital of France?", retrieve, lambda prompt: "I don't have that information.")
    assert result["answer"] == REFUSAL
    assert result["reason"] == "refused"
    assert "Sources:" not in format_answer(result)


def test_roman_urdu_question_is_normalised_for_search_but_not_for_the_prompt():
    seen = {}

    def spy_retrieve(text):
        seen["query"] = text
        return retrieve(text)

    prompts = []
    answer_question("Kia aap support dety hy?", spy_retrieve, lambda p: prompts.append(p) or "Haan [2].")
    assert seen["query"] == "kya aap support dety hai"
    assert "Question: Kia aap support dety hy?" in prompts[0]