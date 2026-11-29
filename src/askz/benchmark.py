"""Week 3 benchmark: compare BM25 with two embedding models using recall@k and MRR.

Week 4 adds a hybrid system: BM25 + the multilingual model, fused with reciprocal rank fusion.
It also adds an optional cross-encoder reranker on top of the hybrid.

Run from the repository root:
    python src/askz/benchmark.py              # k = 5, writes docs/benchmark.md
    python src/askz/benchmark.py --k 3
    python src/askz/benchmark.py --verbose    # also print the missed question ids
    python src/askz/benchmark.py --out docs/week4_benchmark.md
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bm25 as bm25_mod  # noqa: E402
import embed as embed_mod  # noqa: E402
import hybrid as hybrid_mod  # noqa: E402
from chunk import load_chunks  # noqa: E402
from evaluate import QUESTIONS_FILE, is_hit  # noqa: E402

OUT_FILE = Path("docs/benchmark.md")
POOL = 20  # each system returns this many chunks to the hybrid fusion
RERANKER_MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
RERANK_POOL = 10  # the reranker re-scores this many fused chunks
LANGUAGES = (("all", "All"), ("en", "English"), ("ur-roman", "Roman Urdu"))


def first_hit_rank(top, question):
    """Position (1 = best) of the first correct chunk in top, or None if it is missing."""
    for rank, (_score, chunk) in enumerate(top, start=1):
        if is_hit(chunk, question):
            return rank
    return None


def metrics(ranks):
    """recall@k = share of questions with a correct chunk in the top k.
    MRR = average of 1/rank of the first correct chunk (0 when it is missing)."""
    n = len(ranks)
    recall = sum(1 for r in ranks if r is not None) / n
    mrr = sum(1 / r for r in ranks if r is not None) / n
    return recall, mrr


def rank_all(search_fn, questions):
    """Return a list of (question, rank) for one retrieval system."""
    return [(q, first_hit_rank(search_fn(q["question"]), q)) for q in questions]


def systems(chunks, k):
    """Yield (name, search function) for BM25, each embedding model, the hybrid and the reranker."""
    bm25_index = bm25_mod.build_index(chunks)
    yield "BM25", lambda text: bm25_mod.search(text, chunks, bm25_index, k=k)
    built = {}
    for key, model_name in embed_mod.MODELS.items():
        model, index = embed_mod.build_index(chunks, model_name)
        built[key] = (model, index)
        yield (
            f"Embeddings: {key}",
            lambda text, model=model, index=index: embed_mod.search(
                text, model, index, chunks, k=k
            ),
        )

    # Week 4: BM25 + multilingual embeddings, fused with reciprocal rank fusion.
    model, index = built["multilingual"]
    pool = min(POOL, len(chunks))  # FAISS returns -1 ids if k is larger than the index
    bm25_pool = lambda text: bm25_mod.search(text, chunks, bm25_index, k=pool)
    embed_pool = lambda text: embed_mod.search(text, model, index, chunks, k=pool)
    yield (
        "Hybrid: BM25 + multilingual (RRF)",
        lambda text: hybrid_mod.hybrid_search(text, [bm25_pool, embed_pool], k=k),
    )

    # Week 4 (optional): re-score the fused top chunks with a cross-encoder.
    from sentence_transformers import CrossEncoder

    reranker = CrossEncoder(RERANKER_MODEL)
    fused = lambda text: hybrid_mod.hybrid_search(
        text, [bm25_pool, embed_pool], k=min(RERANK_POOL, len(chunks))
    )
    yield (
        "Hybrid + reranker",
        lambda text: hybrid_mod.rerank(text, fused(text), reranker, k=k),
    )


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    verbose = "--verbose" in sys.argv
    k = 5
    if "--k" in sys.argv:
        k = int(sys.argv[sys.argv.index("--k") + 1])

    out_file = OUT_FILE
    if "--out" in sys.argv:
        out_file = Path(sys.argv[sys.argv.index("--out") + 1])

    questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    counts = {lang: sum(1 for q in questions if lang == "all" or q["lang"] == lang)
              for lang, _label in LANGUAGES}

    header = ["System", "Chunking"]
    for _lang, label in LANGUAGES:
        header += [f"recall@{k} {label}", f"MRR {label}"]
    rows = []

    for strategy in ("heading", "fixed"):
        chunks = load_chunks(strategy)
        for name, search_fn in systems(chunks, k):
            results = rank_all(search_fn, questions)
            row = [name, f"{strategy} ({len(chunks)} chunks)"]
            for lang, _label in LANGUAGES:
                ranks = [r for q, r in results if lang == "all" or q["lang"] == lang]
                recall, mrr = metrics(ranks)
                row += [f"{recall:.2f}", f"{mrr:.2f}"]
            rows.append(row)
            if verbose:
                missed = [q["id"] for q, r in results if r is None]
                print(f"{name} / {strategy}: missed {missed}")

    lines = [
        "# Benchmark",
        "",
        f"Questions: {counts['all']} ({counts['en']} English, {counts['ur-roman']} Roman Urdu). "
        f"Each system returns its top {k} chunks.",
        "",
        f"- recall@{k}: share of questions where a correct chunk is in the top {k}.",
        f"- MRR: average of 1/rank of the first correct chunk (0 if it is not in the top {k}).",
        "",
        "| " + " | ".join(header) + " |",
        "|" + "---|" * len(header),
    ]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    text = "\n".join(lines) + "\n"

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(text, encoding="utf-8")
    print(text)
    print(f"Saved to {out_file}")


if __name__ == "__main__":
    main()