"""Hybrid retrieval: combine several ranked result lists with reciprocal rank fusion (RRF)."""


def rrf(result_lists, k=5, c=60):
    """Fuse ranked lists of (score, chunk) into one top-k list of (rrf_score, chunk).

    A chunk at position `rank` (1 = best) in a list adds 1 / (c + rank) to its score.
    Chunks are identified by chunk["id"]. A chunk missing from a list adds nothing for it.
    """
    scores = {}
    chunks_by_id = {}
    for results in result_lists:
        for rank, (_score, chunk) in enumerate(results, start=1):
            chunk_id = chunk["id"]
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (c + rank)
            chunks_by_id[chunk_id] = chunk
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    return [(score, chunks_by_id[chunk_id]) for chunk_id, score in ranked[:k]]


def hybrid_search(query, searchers, k=5, c=60):
    """Run every search function on the query, then fuse their results with RRF.

    searchers: functions that take the query text and return [(score, chunk), ...].
    Give each searcher a deeper list than k (for example 20) so the fusion has material to work with.
    """
    return rrf([search(query) for search in searchers], k=k, c=c)


def rerank(query, results, reranker, k=5):
    """Re-score candidate chunks with a cross-encoder and return the best k.

    results: [(score, chunk), ...] from an earlier search step.
    reranker: any object with predict([(query, text), ...]) that returns one score per pair.
    """
    if not results:
        return []
    chunks = [chunk for _score, chunk in results]
    new_scores = reranker.predict([(query, chunk["text"]) for chunk in chunks])
    ranked = sorted(zip(new_scores, chunks), key=lambda item: item[0], reverse=True)
    return [(float(score), chunk) for score, chunk in ranked[:k]]