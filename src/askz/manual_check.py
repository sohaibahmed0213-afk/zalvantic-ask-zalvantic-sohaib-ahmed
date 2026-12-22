"""Answer 20 questions and write docs/week5_manual_check.md for a manual check.

    python src/askz/manual_check.py              # pauses 13 seconds between questions
    python src/askz/manual_check.py --pause 5

The 20 questions are 8 Roman Urdu and 8 English questions from eval/questions.json plus 4 questions
that Zalvantic's notes cannot answer. I read every answer next to the sources and fill in the table.
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from answer import answer_question  # noqa: E402
from evaluate import QUESTIONS_FILE  # noqa: E402
from llm import generate  # noqa: E402
from pipeline import build_retriever  # noqa: E402

OUT_FILE = Path("docs/week5_manual_check.md")
OUT_OF_SCOPE = [
    ("en", "What is the capital of France?"),
    ("ur-roman", "Aaj Lahore mein mausam kaisa hai?"),
    ("en", "How many employees did Zalvantic have in 2015?"),
    ("ur-roman", "Kya Zalvantic ka Mars par office hai?"),
]


def spread(items, count):
    """Pick `count` items spread evenly over the list."""
    return [items[int(i * len(items) / count)] for i in range(count)]


def pick_questions(questions):
    english = [q for q in questions if q["lang"] == "en"]
    roman = [q for q in questions if q["lang"] == "ur-roman"]
    picked = [(q["lang"], q["question"]) for q in spread(english, 8) + spread(roman, 8)]
    return picked + OUT_OF_SCOPE


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    pause = 13
    if "--pause" in sys.argv:
        pause = float(sys.argv[sys.argv.index("--pause") + 1])

    questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    selected = pick_questions(questions)
    print("Loading the search indexes...")
    retrieve = build_retriever()

    lines = [
        "# Week 5: manual check of 20 answers",
        "",
        "Each answer is checked by hand against the cited source text. "
        "'Invented facts' is yes if the answer says anything the sources do not say.",
        "",
        "| # | Lang | Question | Answer | Sources | Invented facts? | Notes |",
        "|---|---|---|---|---|---|---|",
    ]
    details = []
    for number, (lang, question) in enumerate(selected, start=1):
        result = answer_question(question, retrieve, generate)
        sources = ", ".join(f"[{s['number']}] {s['source']}" for s in result["sources"]) or "none"
        answer = result["answer"].replace("\n", " ").replace("|", "/")
        lines.append(f"| {number} | {lang} | {question} | {answer} | {sources} | | |")
        shown = [(s["number"], result["retrieved"][s["number"] - 1]) for s in result["sources"]]
        shown = shown or list(enumerate(result["retrieved"][:2], 1))
        details.append(f"### {number}. {question}\n\nWhy: {result['reason']}. Search used: `{result['query']}`\n")
        details += [f"> [{i}] **{c['source']}** ({c['id']}): {c['text'].replace(chr(10), ' ')}\n" for i, c in shown]
        print(f"{number}/20 {result['reason']}: {question}")
        if number < len(selected):
            time.sleep(pause)

    text = "\n".join(lines) + "\n\n## Source text behind each answer\n\n" + "\n".join(details)
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(text, encoding="utf-8")
    print(f"Saved to {OUT_FILE}")


if __name__ == "__main__":
    main()