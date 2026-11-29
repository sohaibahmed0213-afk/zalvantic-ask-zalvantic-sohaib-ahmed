# Benchmark

Questions: 45 (33 English, 12 Roman Urdu). Each system returns its top 5 chunks.

- recall@5: share of questions where a correct chunk is in the top 5.
- MRR: average of 1/rank of the first correct chunk (0 if it is not in the top 5).

| System | Chunking | recall@5 All | MRR All | recall@5 English | MRR English | recall@5 Roman Urdu | MRR Roman Urdu |
|---|---|---|---|---|---|---|---|
| BM25 | heading (51 chunks) | 0.84 | 0.72 | 0.85 | 0.72 | 0.83 | 0.74 |
| Embeddings: multilingual | heading (51 chunks) | 0.82 | 0.63 | 0.88 | 0.70 | 0.67 | 0.44 |
| Embeddings: english | heading (51 chunks) | 0.69 | 0.56 | 0.79 | 0.64 | 0.42 | 0.33 |
| Hybrid: BM25 + multilingual (RRF) | heading (51 chunks) | 0.91 | 0.72 | 0.94 | 0.74 | 0.83 | 0.65 |
| Hybrid + reranker | heading (51 chunks) | 0.80 | 0.70 | 0.79 | 0.73 | 0.83 | 0.64 |
| BM25 | fixed (15 chunks) | 0.89 | 0.74 | 0.88 | 0.73 | 0.92 | 0.78 |
| Embeddings: multilingual | fixed (15 chunks) | 0.60 | 0.47 | 0.64 | 0.52 | 0.50 | 0.32 |
| Embeddings: english | fixed (15 chunks) | 0.69 | 0.55 | 0.82 | 0.68 | 0.33 | 0.22 |
| Hybrid: BM25 + multilingual (RRF) | fixed (15 chunks) | 0.80 | 0.55 | 0.82 | 0.60 | 0.75 | 0.43 |
| Hybrid + reranker | fixed (15 chunks) | 0.87 | 0.77 | 0.91 | 0.81 | 0.75 | 0.67 |
