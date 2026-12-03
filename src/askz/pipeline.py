"""The retrieval pipeline chosen in Week 4: hybrid search (BM25 + multilingual embeddings, RRF)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bm25 as bm25_mod  # noqa: E402
import embed as embed_mod  # noqa: E402
import hybrid as hybrid_mod  # noqa: E402
from chunk import load_chunks  # noqa: E402


def build_retriever(strategy="heading", k=5, pool=20):
    """Load the chunks, build both indexes and return a function: question -> [(score, chunk), ...]."""
    chunks = load_chunks(strategy)
    bm25_index = bm25_mod.build_index(chunks)
    model, index = embed_mod.build_index(chunks, embed_mod.MODELS["multilingual"])
    pool = min(pool, len(chunks))  # FAISS returns -1 ids if k is larger than the index
    bm25_pool = lambda text: bm25_mod.search(text, chunks, bm25_index, k=pool)
    embed_pool = lambda text: embed_mod.search(text, model, index, chunks, k=pool)
    return lambda text: hybrid_mod.hybrid_search(text, [bm25_pool, embed_pool], k=k)