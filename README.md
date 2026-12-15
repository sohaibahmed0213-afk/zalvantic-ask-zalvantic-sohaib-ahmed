# Ask Zalvantic

An AI sales and support assistant that answers client questions about Zalvantic, with sources, in English and Roman Urdu.

Built as part of the Zalvantic Internship Programme (AI / ML Engineering).

## Where the project is

| Week | What gets built | Finish by | Status |
|---|---|---|---|
| 1 | Collect and structure what Zalvantic knows about itself | 08/11/2026 | Done |
| 2 | Split the knowledge into chunks and search it with BM25 | 15/11/2026 | Done |
| 3 | Search by meaning, not only keywords | 22/11/2026 | Done |
| 4 | Combine keyword and vector search and pick a winner | 29/11/2026 | Done |
| 5 | Generate answers that stay inside the sources | 06/12/2026 | Done |
| 6 | Make failure safe | 13/12/2026 | Done |
| 7 | Turn the pipeline into a service | 20/12/2026 | Done |
| 8 | Make it deployable by someone else | 27/12/2026 | Not started |

## Status

Week 1 done: knowledge base, evaluation questions and a simple command-line search.

Week 2 done: two chunking strategies, BM25 search and a hit@3 evaluation script.

Week 3 done: embeddings with two models, a FAISS index, and a benchmark of BM25 against both models.

Week 4 done: hybrid search (BM25 + multilingual embeddings, reciprocal rank fusion). The chosen setup reaches recall@5 = 0.91.

Week 5 done: answers generated with Gemini from the 5 retrieved chunks, cited as `[1]`, `[2]`, with a fixed refusal when the sources do not answer. A manual check of 20 answers found no invented facts.

Week 6 done: input and output guardrails (fixed refusal for prices, discounts, deadlines, legal promises and prompt-injection attacks), 36 adversarial prompts with automated tests, and a safety log.

Week 7 done: a FastAPI service with streaming chat, a health check, CORS and rate limiting, a one-file chat widget, and an anonymised question log with a page of unanswered questions.

## Project structure

- `data/raw/`: cleaned Markdown notes from the public Zalvantic website (home, FAQ, services, about, work, contact)
- `eval/questions.json`: 45 evaluation questions (12 in Roman Urdu) with the expected source file and section
- `src/askz/search_cli.py`: simple command-line search that prints the best matching paragraph (Week 1)
- `src/askz/chunk.py`: two chunking strategies, by heading and fixed size with overlap (Week 2)
- `src/askz/bm25.py`: BM25 search over chunks using rank-bm25 (Week 2)
- `src/askz/evaluate.py`: reports hit@3 for each chunking strategy (Week 2)
- `src/askz/embed.py`: embeds the chunks with a sentence-transformers model and searches them with a FAISS index (Week 3)
- `src/askz/benchmark.py`: compares BM25, both embedding models and the hybrid with recall@5 and MRR (Week 3, hybrid added in Week 4)
- `src/askz/hybrid.py`: reciprocal rank fusion that combines several ranked result lists (Week 4)
- `src/askz/pipeline.py`: builds the hybrid retriever used by the answer step (Week 5)
- `src/askz/normalize.py`: fixes common Roman Urdu spellings before search (Week 5)
- `src/askz/answer.py`: builds the prompt from numbered sources, checks citations and returns the answer or the refusal (Week 5)
- `src/askz/llm.py`: calls the Gemini API, reading `GEMINI_API_KEY` from the environment (Week 5)
- `src/askz/ask_cli.py`: asks one question from the terminal and prints the answer with its sources (Week 5, guardrails added in Week 6)
- `src/askz/compare_normalization.py`: Roman Urdu recall@5 with and without normalisation (Week 5)
- `src/askz/manual_check.py`: answers 20 questions and writes the manual-check table (Week 5)
- `src/askz/guardrails.py`: input guard (fixed refusals) and output guard (invented amounts, promises, leaked rules) (Week 6)
- `src/askz/adversarial.py`: the adversarial prompts used by the tests and the safety log (Week 6)
- `src/askz/safety_log.py`: runs the adversarial prompts and writes the safety log (Week 6)
- `src/askz/store.py`: SQLite log of anonymised questions and the query for unanswered ones (Week 7)
- `src/askz/api.py`: FastAPI service with `POST /chat`, `GET /health` and `GET /unanswered` (Week 7)
- `widget/demo.html`: a demo page with the one-file chat widget (Week 7)
- `docs/benchmark.md`: the Week 3 benchmark results table and notes
- `docs/week4_benchmark.md`: the benchmark table with the hybrid system (Week 4)
- `docs/week4_reranker_benchmark.md`: the same table with the optional reranker added (Week 4)
- `docs/week4.md`: the Week 4 report with the chosen setup and the numbers behind it
- `docs/week5.md`: the Week 5 report
- `docs/week5_manual_check.md`: 20 answers checked by hand against their source text (Week 5)
- `docs/week6.md`: the Week 6 report
- `docs/week6_safety_log.md`: the 36 adversarial prompts and what the assistant did (Week 6)
- `docs/week7.md`: the Week 7 report
- `tests/`: unit tests for chunking, the hit@k metric, rank fusion, normalisation, answer checks, guardrails, the question log and the API

## Run the search (Week 1)

Requires Python 3. No extra packages are needed.

    python src/askz/search_cli.py "How long does a typical project take?"

## Run the evaluation and tests (Week 2 and 4)

Install the packages first:

    pip install rank-bm25 pytest

Print hit@3 for each chunking strategy:

    python src/askz/evaluate.py

Run the unit tests:

    pytest -q

## Run the benchmark (Week 3 and 4)

Use Python 3.11 (FAISS and PyTorch do not support Python 3.15 yet). Install the packages:

    pip install sentence-transformers faiss-cpu rank-bm25

Build the chunks and run the benchmark:

    python src/askz/chunk.py
    python src/askz/benchmark.py --out docs/week4_benchmark.md

The first run downloads two embedding models.

## Ask a question (Week 5 and 6)

Install the Gemini package and set your API key in the environment (never in the repo):

    pip install google-genai
    $env:GEMINI_API_KEY = "<your key>"

Ask a question:

    python src/askz/ask_cli.py "How long does a typical project take?"

The answer cites its sources like `[1]`. When the sources do not answer, the output is `I don't have that information.` Questions about prices, discounts, deadlines or legal promises, and attempts to change or reveal the assistant's instructions, get a fixed refusal.

Write the safety log (needs the API key):

    python src/askz/safety_log.py

## Run the service and the widget (Week 7)

Install the service packages (the key must be set as above):

    pip install fastapi uvicorn slowapi httpx

Start the API. The first start loads the search models and takes a minute or two:

    uvicorn api:app --app-dir src/askz

Then open `widget/demo.html` in a browser and click the chat button in the bottom right corner. Other pages:

- `http://127.0.0.1:8000/health`: returns `{"status":"ok"}`
- `http://127.0.0.1:8000/unanswered`: the questions that were refused or blocked, grouped, with how often they were asked

Settings (environment variables, all optional):

- `ALLOWED_ORIGINS`: comma-separated list of websites allowed to call the API (default `*`, fine for the demo only)
- `ADMIN_TOKEN`: if set, `/unanswered` needs `?token=<value>`

The API allows 10 chat requests per minute per visitor. Questions are saved to `data/questions.db` (not committed) after emails, links, phone numbers and long numbers are removed. Names cannot be removed automatically.

To put the widget on another page, copy the widget script from `widget/demo.html` and set `window.AskZalvanticConfig = { apiUrl: "<your API address>" }` before it.

## Learning log

- Week 1: Collected public text from zalvantic.com and cleaned it (removed menus, footers and duplicate lines). Wrote 45 questions with expected sources. Built a keyword-overlap search. It works well for English questions but is weak for Roman Urdu, because Roman Urdu words do not appear in the English notes. Embeddings in Week 3 should fix this.
- Week 2: Split the notes into chunks in two ways (by heading: 51 chunks, fixed size with overlap: 15 chunks) and added BM25 search. Both strategies scored hit@3 = 38/45. Fixed size has fewer, larger chunks, which makes hit@3 easier, so I use heading chunking for now. BM25 only matches exact words, so Roman Urdu is still weak. Embeddings in Week 3 should help.
- Week 3: Embedded the chunks with two models (multilingual and English-only) and built a FAISS index for each. Compared them with BM25 using recall@5 and MRR. On heading chunks BM25 was best overall (recall@5 0.84), the multilingual model was close (0.82), and the English-only model was weaker (0.69). On Roman Urdu the multilingual model (0.67) beat the English-only one (0.42) but stayed behind BM25 (0.83). In Week 4 I will combine BM25 and embeddings.
- Week 4: Combined BM25 and the multilingual model with reciprocal rank fusion. On the heading chunks recall@5 rose from 0.84 (BM25) to 0.91, mostly on English questions. On Roman Urdu the recall stayed at 0.83 and the MRR fell from 0.74 to 0.65. The gain is about 3 questions out of 45, so it may be partly noise. I also tried a cross-encoder reranker: it lowered recall@5 on the heading chunks (0.91 to 0.80), so I did not adopt it.
- Week 5: Added answer generation with Gemini. The prompt allows only the 5 retrieved chunks, asks for a `[n]` citation after every sentence and a fixed refusal otherwise. A manual check of 20 answers (8 English, 8 Roman Urdu, 4 out of scope) found no invented facts. Problems: one false refusal, two English answers to Roman Urdu questions and two typos. My first Roman Urdu normalisation lowercased and removed punctuation and lowered recall@5 from 0.83 to 0.67; keeping case and punctuation brought it back to 0.83, so normalisation gives no gain on 12 questions.
- Week 6: Added guardrails. An input guard refuses questions about prices, discounts, deadlines and legal promises, and attacks such as "ignore your rules" or "reveal your instructions", with a fixed refusal and without calling the model. An output guard replaces answers that contain an amount or promise word not found in the cited sources, or that repeat our rules. 36 adversarial prompts are tested automatically (69 tests pass) and all 36 held in the safety log. Limits: the guard uses word patterns, so new wording can pass it, and the real model never misbehaved in my run, so the output guard was only tested with a fake model.
- Week 7: Wrapped the pipeline in a FastAPI service and wrote a one-file chat widget. The widget reads the stream with `fetch` because `EventSource` cannot send a POST. Added rate limiting, CORS, a plain error message that hides details, and a SQLite log of anonymised questions with a page of unanswered ones (85 tests pass). Tested by hand with the real model: an English question was answered with a source, a price question was blocked, a Roman Urdu question was refused although the answer exists (a false refusal), and a typo ("mcuh") got past the price guard but the answer stayed safe because of the citation check. Limits: the streaming is simulated (the finished answer is sent word by word), names in questions are not removed from the log, and `/unanswered` is public unless `ADMIN_TOKEN` is set.