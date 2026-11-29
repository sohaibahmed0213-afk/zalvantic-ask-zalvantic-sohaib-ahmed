import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src" / "askz"))
from hybrid import hybrid_search, rrf  # noqa: E402


def make(chunk_ids):
    """A fake ranked result list: best first."""
    return [(1.0 - i * 0.1, {"id": cid}) for i, cid in enumerate(chunk_ids)]


def test_chunk_ranked_well_in_both_lists_wins():
    bm25 = make(["A", "B", "C"])
    embed = make(["B", "D", "A"])
    top = rrf([bm25, embed], k=3)
    assert top[0][1]["id"] == "B"  # 1/62 + 1/61 beats A: 1/61 + 1/63


def test_scores_follow_the_formula():
    top = rrf([make(["A"]), make(["A"])], k=1, c=60)
    assert abs(top[0][0] - 2 / 61) < 1e-9


def test_chunk_in_only_one_list_still_appears():
    top = rrf([make(["A", "B"]), make(["C"])], k=5)
    assert {chunk["id"] for _s, chunk in top} == {"A", "B", "C"}


def test_returns_at_most_k():
    top = rrf([make(["A", "B", "C", "D"]), make(["E", "F"])], k=2)
    assert len(top) == 2


def test_hybrid_search_calls_every_searcher():
    seen = []

    def s1(text):
        seen.append(("s1", text))
        return make(["A", "B"])

    def s2(text):
        seen.append(("s2", text))
        return make(["B", "A"])

    top = hybrid_search("hello", [s1, s2], k=1)
    assert seen == [("s1", "hello"), ("s2", "hello")]
    assert len(top) == 1