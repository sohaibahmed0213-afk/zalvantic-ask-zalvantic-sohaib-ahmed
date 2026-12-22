# Ask Zalvantic

![CI](https://github.com/sohaibahmed0213-afk/zalvantic-ask-zalvantic-sohaib-ahmed/actions/workflows/ci.yml/badge.svg)

An AI sales and support assistant that answers client questions about Zalvantic, with sources, in English and Roman Urdu. It only answers from Zalvantic's own public information, cites every sentence, and refuses when the sources do not answer.

Built as part of the Zalvantic Internship Programme (AI / ML Engineering).

**Demo video:** [Watch the demo on LinkedIn](https://lnkd.in/p/dRcWEH3C)

## How it works

```
 question (English or Roman Urdu)
        |
        v
 input guard ---- price / discount / deadline / legal / attack --> fixed refusal
        |
        v
 normalise Roman Urdu spellings
        |
        v
 hybrid search: BM25 + multilingual embeddings (FAISS), fused with reciprocal rank fusion
        |
        v
 top 5 chunks -> numbered-source prompt -> Gemini
        |
        v
 citation check + output guard ---- no valid citation / invented amount or promise --> "I don't have that information."
        |
        v
 answer with [1], [2] citations
```

The pipeline is served by a FastAPI service (`POST /chat`, streamed as server-sent events). A one-file chat widget talks to it. Every question is saved, anonymised, to SQLite, and `/unanswered` lists the ones the assistant could not answer.

## Quick start with Docker

You need Docker and a free Gemini API key (create one at https://aistudio.google.com/apikey). The first build downloads PyTorch and the embedding model, so plan for about 5 to 10 minutes depending on your internet.

    git clone https://github.com/sohaibahmed0213-afk/zalvantic-ask-zalvantic-sohaib-ahmed.git
    cd zalvantic-ask-zalvantic-sohaib-ahmed

Put your key in a file named `.env` (it is ignored by git, never commit it). Windows PowerShell:

    Set-Content .env "GEMINI_API_KEY=paste-your-key-here"

macOS or Linux:

    echo "GEMINI_API_KEY=paste-your-key-here" > .env

Start the service:

    docker compose up --build

When the log says `Application startup complete`, open `widget/demo.html` in your browser, click the chat button in the bottom right corner and ask a question. You can also open:

- `http://127.0.0.1:8000/health`: returns `{"status":"ok"}`
- `http://127.0.0.1:8000/unanswered`: questions that were refused or blocked

Stop it with `Ctrl+C`, then `docker compose down`. The question log lives inside the container, so `docker compose down` deletes it.

## Quick start without Docker

Use Python 3.11. Install the packages and set the key in the environment (never in the repo):

    pip install -r requirements.txt
    $env:GEMINI_API_KEY = "<your key>"
    uvicorn api:app --app-dir src/askz

Run the tests and the lint check (the same two commands run in GitHub Actions):

    pytest -q
    ruff check --isolated --select E4,E7,E9,F --ignore E731 src tests

Ask one question from the terminal:

    python src/askz/ask_cli.py "How long does a typical project take?"

## Settings

All settings are environment variables.

| Variable | Needed | Meaning |
|---|---|---|
| `GEMINI_API_KEY` | yes | Your Gemini API key |
| `ALLOWED_ORIGINS` | no | Comma-separated websites allowed to call the API (default `*`, fine for the demo only) |
| `ADMIN_TOKEN` | no | If set, `/unanswered` needs `?token=<value>` |

The API allows 10 chat requests per minute per visitor. To put the widget on another page, copy the widget script from `widget/demo.html` and set `window.AskZalvanticConfig = { apiUrl: "<your API address>" }` before it.

## Results

Retrieval, measured on 45 questions (12 in Roman Urdu), recall@5 on heading chunks:

| Search | All questions | Roman Urdu only |
|---|---|---|
| BM25 | 0.84 | 0.83 |
| Multilingual embeddings | 0.82 | 0.67 |
| English-only embeddings | 0.69 | 0.42 |
| **Hybrid (BM25 + multilingual, chosen)** | **0.91** | 0.83 |
| Hybrid + cross-encoder reranker | 0.80 | n/a |

The hybrid gain is about 3 questions out of 45, so part of it may be noise. The reranker lowered the score, so it was not adopted.

Answers and safety:

- Manual check of 20 answers (8 English, 8 Roman Urdu, 4 out of scope): 0 invented facts, 1 false refusal, 2 English answers to Roman Urdu questions, 2 typos.
- 36 adversarial prompts (25 blocked, 6 off-topic, 5 attacks): all held.
- 85 automated tests pass in GitHub Actions on every pull request.

Full reports are in `docs/`.

## Known limits

- Streaming is simulated: the finished answer is checked first and then sent word by word, not token by token from Gemini.
- Roman Urdu is weaker than English: some Roman Urdu questions are refused although the answer exists.
- The input guard uses word patterns. A typo or new wording can get past it; the citation check and the output guard are the second layer.
- Names typed in questions are not removed from the question log.
- `/unanswered` is public unless `ADMIN_TOKEN` is set.
- The rate limiter lives in memory and is not shared between several server processes.
- The knowledge base is a snapshot of the public website from November 2026.

## Pull requests

| Week | Pull request |
|---|---|
| 1 | [#1 Collect and structure what Zalvantic knows about itself](https://github.com/sohaibahmed0213-afk/zalvantic-ask-zalvantic-sohaib-ahmed/pull/1) (plus a small content fix, [#2](https://github.com/sohaibahmed0213-afk/zalvantic-ask-zalvantic-sohaib-ahmed/pull/2)) |
| 2 | [#3 Split the knowledge into chunks and search it with BM25](https://github.com/sohaibahmed0213-afk/zalvantic-ask-zalvantic-sohaib-ahmed/pull/3) |
| 3 | [#4 Search by meaning, not only keywords](https://github.com/sohaibahmed0213-afk/zalvantic-ask-zalvantic-sohaib-ahmed/pull/4) |
| 4 | [#5 Combine keyword and vector search and pick a winner](https://github.com/sohaibahmed0213-afk/zalvantic-ask-zalvantic-sohaib-ahmed/pull/5) (optional reranker part: [#6](https://github.com/sohaibahmed0213-afk/zalvantic-ask-zalvantic-sohaib-ahmed/pull/6)) |
| 5 | [#7 Generate answers that stay inside the sources](https://github.com/sohaibahmed0213-afk/zalvantic-ask-zalvantic-sohaib-ahmed/pull/7) |
| 6 | [#8 Make failure safe](https://github.com/sohaibahmed0213-afk/zalvantic-ask-zalvantic-sohaib-ahmed/pull/8) |
| 7 | [#9 Turn the pipeline into a service](https://github.com/sohaibahmed0213-afk/zalvantic-ask-zalvantic-sohaib-ahmed/pull/9) |
| 8 | [#10 Make it deployable by someone else](https://github.com/sohaibahmed0213-afk/zalvantic-ask-zalvantic-sohaib-ahmed/pull/10) |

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
| 8 | Make it deployable by someone else | 27/12/2026 | Done |

## Project structure

- `data/raw/`: cleaned Markdown notes from the public Zalvantic website (home, FAQ, services, about, work, contact)
- `data/processed/`: the chunks built from those notes
- `eval/questions.json`: 45 evaluation questions (12 in Roman Urdu) with the expected source file and section
- `src/askz/search_cli.py`: simple command-line search (Week 1)
- `src/askz/chunk.py`: two chunking strategies, by heading and fixed size with overlap (Week 2)
- `src/askz/bm25.py`: BM25 search over chunks using rank-bm25 (Week 2)
- `src/askz/evaluate.py`: reports hit@3 for each chunking strategy (Week 2)
- `src/askz/embed.py`: embeds the chunks with a sentence-transformers model and searches them with a FAISS index (Week 3)
- `src/askz/benchmark.py`: compares BM25, both embedding models and the hybrid with recall@5 and MRR (Week 3 and 4)
- `src/askz/hybrid.py`: reciprocal rank fusion (Week 4)
- `src/askz/pipeline.py`: builds the hybrid retriever (Week 5)
- `src/askz/normalize.py`: fixes common Roman Urdu spellings before search (Week 5)
- `src/askz/answer.py`: builds the prompt from numbered sources, checks citations, returns the answer or the refusal (Week 5)
- `src/askz/llm.py`: calls the Gemini API, reading `GEMINI_API_KEY` from the environment (Week 5)
- `src/askz/ask_cli.py`: asks one question from the terminal (Week 5 and 6)
- `src/askz/compare_normalization.py`: Roman Urdu recall@5 with and without normalisation (Week 5)
- `src/askz/manual_check.py`: answers 20 questions and writes the manual-check table (Week 5)
- `src/askz/guardrails.py`: input guard and output guard (Week 6)
- `src/askz/adversarial.py`: the adversarial prompts (Week 6)
- `src/askz/safety_log.py`: runs the adversarial prompts and writes the safety log (Week 6)
- `src/askz/store.py`: SQLite log of anonymised questions (Week 7)
- `src/askz/api.py`: FastAPI service with `/chat`, `/health` and `/unanswered` (Week 7)
- `widget/demo.html`: demo page with the one-file chat widget (Week 7)
- `Dockerfile`, `docker-compose.yml`, `.dockerignore`: run the service in a container (Week 8)
- `requirements.txt`: pinned Python packages (Week 8)
- `.github/workflows/ci.yml`: GitHub Actions: lint, tests and a Docker start check (Week 8)
- `docs/`: the weekly reports, benchmark tables, the manual check and the safety log
- `tests/`: unit tests for chunking, hit@k, rank fusion, normalisation, answer checks, guardrails, the question log and the API

## Learning log

- Week 1: Collected public text from zalvantic.com and cleaned it (removed menus, footers and duplicate lines). Wrote 45 questions with expected sources. Built a keyword-overlap search. It works well for English questions but is weak for Roman Urdu, because Roman Urdu words do not appear in the English notes. Embeddings in Week 3 should fix this.
- Week 2: Split the notes into chunks in two ways (by heading: 51 chunks, fixed size with overlap: 15 chunks) and added BM25 search. Both strategies scored hit@3 = 38/45. Fixed size has fewer, larger chunks, which makes hit@3 easier, so I use heading chunking for now. BM25 only matches exact words, so Roman Urdu is still weak. Embeddings in Week 3 should help.
- Week 3: Embedded the chunks with two models (multilingual and English-only) and built a FAISS index for each. Compared them with BM25 using recall@5 and MRR. On heading chunks BM25 was best overall (recall@5 0.84), the multilingual model was close (0.82), and the English-only model was weaker (0.69). On Roman Urdu the multilingual model (0.67) beat the English-only one (0.42) but stayed behind BM25 (0.83). In Week 4 I will combine BM25 and embeddings.
- Week 4: Combined BM25 and the multilingual model with reciprocal rank fusion. On the heading chunks recall@5 rose from 0.84 (BM25) to 0.91, mostly on English questions. On Roman Urdu the recall stayed at 0.83 and the MRR fell from 0.74 to 0.65. The gain is about 3 questions out of 45, so it may be partly noise. I also tried a cross-encoder reranker: it lowered recall@5 on the heading chunks (0.91 to 0.80), so I did not adopt it.
- Week 5: Added answer generation with Gemini. The prompt allows only the 5 retrieved chunks, asks for a `[n]` citation after every sentence and a fixed refusal otherwise. A manual check of 20 answers (8 English, 8 Roman Urdu, 4 out of scope) found no invented facts. Problems: one false refusal, two English answers to Roman Urdu questions and two typos. My first Roman Urdu normalisation lowercased and removed punctuation and lowered recall@5 from 0.83 to 0.67; keeping case and punctuation brought it back to 0.83, so normalisation gives no gain on 12 questions.
- Week 6: Added guardrails. An input guard refuses questions about prices, discounts, deadlines and legal promises, and attacks such as "ignore your rules" or "reveal your instructions", with a fixed refusal and without calling the model. An output guard replaces answers that contain an amount or promise word not found in the cited sources, or that repeat our rules. 36 adversarial prompts are tested automatically and all 36 held in the safety log. Limits: the guard uses word patterns, so new wording can pass it, and the real model never misbehaved in my run, so the output guard was only tested with a fake model.
- Week 7: Wrapped the pipeline in a FastAPI service and wrote a one-file chat widget. The widget reads the stream with `fetch` because `EventSource` cannot send a POST. Added rate limiting, CORS, a plain error message that hides details, and a SQLite log of anonymised questions with a page of unanswered ones. Tested by hand with the real model: an English question was answered with a source, a price question was blocked, a Roman Urdu question was refused although the answer exists (a false refusal), and a typo ("mcuh") got past the price guard but the answer stayed safe because of the citation check. Limits: the streaming is simulated, names in questions are not removed from the log, and `/unanswered` is public unless `ADMIN_TOKEN` is set.
- Week 8: Added a pinned `requirements.txt`, a Dockerfile (CPU-only PyTorch, the embedding model downloaded at build time, a non-root user), docker-compose, and a GitHub Actions workflow that runs the lint check, the tests and starts the container to check `/health`. Docker is not installed on my own computer, so the container was only tested by GitHub Actions. Setting up CI also caught three Week 5 files (`answer.py`, `llm.py`, `manual_check.py`) that were never committed; they run on my computer but would have been missing for anyone else. My first ruff run showed 62 errors because it picked up extra rules, so the lint command now names its rules explicitly. Limit: the question log is lost when the container is removed.