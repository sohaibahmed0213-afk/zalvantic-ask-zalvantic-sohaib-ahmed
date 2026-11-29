# Week 4 report: combine keyword and vector search

## What I built
- `src/askz/hybrid.py`: reciprocal rank fusion (RRF). A chunk at position `rank` in a result list adds `1 / (60 + rank)` to its score, and the chunks with the highest total score are returned.
- `src/askz/benchmark.py`: a new system, "Hybrid: BM25 + multilingual (RRF)". BM25 and the multilingual model each return 20 chunks, RRF fuses them, and the top 5 are scored. A new `--out` option writes the table to another file, so the Week 3 notes stay safe.
- `tests/test_hybrid.py`: unit tests for the fusion.

## Results (top 5, 45 questions: 33 English, 12 Roman Urdu)

| System | Chunking | recall@5 All | MRR All | recall@5 English | MRR English | recall@5 Roman Urdu | MRR Roman Urdu |
|---|---|---|---|---|---|---|---|
| BM25 | heading (51 chunks) | 0.84 | 0.72 | 0.85 | 0.72 | 0.83 | 0.74 |
| Embeddings: multilingual | heading (51 chunks) | 0.82 | 0.63 | 0.88 | 0.70 | 0.67 | 0.44 |
| Embeddings: english | heading (51 chunks) | 0.69 | 0.56 | 0.79 | 0.64 | 0.42 | 0.33 |
| Hybrid: BM25 + multilingual (RRF) | heading (51 chunks) | 0.91 | 0.72 | 0.94 | 0.74 | 0.83 | 0.65 |
| BM25 | fixed (15 chunks) | 0.89 | 0.74 | 0.88 | 0.73 | 0.92 | 0.78 |
| Embeddings: multilingual | fixed (15 chunks) | 0.60 | 0.47 | 0.64 | 0.52 | 0.50 | 0.32 |
| Embeddings: english | fixed (15 chunks) | 0.69 | 0.55 | 0.82 | 0.68 | 0.33 | 0.22 |
| Hybrid: BM25 + multilingual (RRF) | fixed (15 chunks) | 0.80 | 0.55 | 0.82 | 0.60 | 0.75 | 0.43 |

## Chosen setup
Hybrid search (BM25 + multilingual embeddings, RRF with c = 60, 20 chunks from each system) on the heading chunks (51), returning the top 5. recall@5 is 0.91, which meets the goal of at least 0.80.

## Why this setup
- It has the highest recall@5 on the heading chunks: 0.91 against 0.84 for BM25 alone. That is about 41 questions out of 45 against 38. The gain is on English questions (0.94 against 0.85). On Roman Urdu the recall is the same (0.83).
- Week 5 will pass the top 5 chunks to the answer step, so what matters most is whether the right chunk is among them (recall), more than its exact position.
- The overall MRR is the same as BM25 (0.72), so the right chunk is not ranked worse overall.

## Trade-offs and what is still unclear
- Roman Urdu MRR is lower than BM25 alone (0.65 against 0.74). The right chunk is found as often but sits lower. A guess I have not tested: the multilingual model is weak on Roman Urdu (MRR 0.44 on its own), and its ordering pulls good BM25 results down in the fusion.
- BM25 on the fixed chunks has recall@5 of 0.89, but there are only 15 large chunks, which makes a hit easier (see Week 2). The hybrid on fixed chunks is lower (0.80), so I kept the heading chunks.
- Speed was not measured. The hybrid has to load the embedding model and encode every question, so it is heavier than BM25 alone.
- With 45 questions, a difference of about 3 questions is small. I cannot say the hybrid is better than BM25 on questions outside this set.
- The RRF constant (60) and the pool size (20) are common defaults, not tuned.
## Reranker (optional experiment)
I added a cross-encoder reranker (`cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`). It re-scores the top 10 chunks from the hybrid search and keeps the best 5. The full table is in `docs/week4_reranker_benchmark.md`.

| Chunking | System | recall@5 All | MRR All | recall@5 English | recall@5 Roman Urdu | MRR Roman Urdu |
|---|---|---|---|---|---|---|
| heading (51 chunks) | Hybrid (RRF) | 0.91 | 0.72 | 0.94 | 0.83 | 0.65 |
| heading (51 chunks) | Hybrid + reranker | 0.80 | 0.70 | 0.79 | 0.83 | 0.64 |
| fixed (15 chunks) | Hybrid (RRF) | 0.80 | 0.55 | 0.82 | 0.75 | 0.43 |
| fixed (15 chunks) | Hybrid + reranker | 0.87 | 0.77 | 0.91 | 0.75 | 0.67 |

- On the heading chunks the reranker lowered recall@5 from 0.91 to 0.80, about 5 questions fewer, all of them English. Roman Urdu stayed the same. I did not adopt it.
- On the fixed chunks it helped (recall@5 0.80 to 0.87, MRR 0.55 to 0.77), but BM25 alone already gets 0.89 there, and the fixed setup has only 15 large chunks, which makes a hit easier (see Week 2).
- A guess I have not tested: the reranker was trained on longer web passages, so it may judge the short FAQ-style heading chunks badly.
- Speed was not measured. The reranker adds one extra model pass over 10 chunks for every question.
- The chosen setup does not change: hybrid search on the heading chunks.

## Next
Week 5: pass the top 5 chunks to a prompt that answers only from the sources.