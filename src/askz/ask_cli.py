"""Ask a question from the command line.

    python src/askz/ask_cli.py "How long does a typical project take?"
    python src/askz/ask_cli.py              # asks questions in a loop, empty line to stop

Needs the GEMINI_API_KEY environment variable.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from answer import format_answer  # noqa: E402
from guardrails import guarded_answer  # noqa: E402
from llm import generate  # noqa: E402
from pipeline import build_retriever  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print("Loading the search indexes (the first run downloads a model)...")
    retrieve = build_retriever()
    questions = sys.argv[1:]
    if questions:
        for question in questions:
            print("\nQ:", question)
            print(format_answer(guarded_answer(question, retrieve, generate)))
        return
    while True:
        question = input("\nQuestion (empty line to stop): ").strip()
        if not question:
            break
        print(format_answer(guarded_answer(question, retrieve, generate)))


if __name__ == "__main__":
    main()