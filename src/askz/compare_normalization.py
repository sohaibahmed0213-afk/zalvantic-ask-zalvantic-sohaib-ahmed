"""Does Roman Urdu normalisation help search? Compare recall@5 with and without it.

    python src/askz/compare_normalization.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from benchmark import first_hit_rank  # noqa: E402
from evaluate import QUESTIONS_FILE  # noqa: E402
from normalize import normalize_query  # noqa: E402
from pipeline import build_retriever  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    roman = [q for q in questions if q["lang"] == "ur-roman"]
    retrieve = build_retriever()

    hits_raw = hits_norm = changed = 0
    for q in roman:
        normalized = normalize_query(q["question"])
        raw_hit = first_hit_rank(retrieve(q["question"]), q) is not None
        norm_hit = first_hit_rank(retrieve(normalized), q) is not None
        hits_raw += raw_hit
        hits_norm += norm_hit
        if normalized != " ".join(q["question"].lower().split()):
            changed += 1
        if raw_hit != norm_hit:
            print(f"{'gained' if norm_hit else 'lost'}: {q['question']}  ->  {normalized}")
    total = len(roman)
    print(f"Roman Urdu questions: {total}, changed by normalisation: {changed}")
    print(f"recall@5 raw: {hits_raw}/{total} = {hits_raw / total:.2f}")
    print(f"recall@5 normalised: {hits_norm}/{total} = {hits_norm / total:.2f}")


if __name__ == "__main__":
    main()