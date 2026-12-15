# Week 7: Turn the pipeline into a service

## What I built

- `src/askz/api.py`: a FastAPI service with `POST /chat` (answer streamed as server-sent events), `GET /health` and `GET /unanswered`.
- `src/askz/store.py`: a SQLite log of anonymised questions.
- `widget/demo.html`: one file with a demo page and the embeddable chat widget.
- `tests/test_store.py` and `tests/test_api.py`: 16 new tests. All 85 tests pass.

## How it works

1. The widget sends the question to `POST /chat`.
2. The API runs the same guarded pipeline as before (input guard, hybrid search, Gemini, citation check, output guard).
3. The answer is sent back as events: `token` (a piece of text), `sources` (the numbered sources) and `done` (the reason).
4. The question is saved to SQLite with the reason it ended: answered, refused or blocked.
5. `/unanswered` shows the questions that were not answered, grouped, with how often they were asked.

The widget reads the stream with `fetch` and not `EventSource`, because `EventSource` cannot send a POST request. It builds the page with `textContent` only, so an answer can never run as code.

## Safety and privacy choices

- Rate limit: 10 requests per minute per visitor (slowapi). The IP address is used in memory only and is never saved.
- CORS: allowed origins come from `ALLOWED_ORIGINS` (default `*` for the demo).
- Errors: if anything fails, the user gets a plain "The assistant is busy" message (503) and no details.
- Question log: emails, links, phone numbers and numbers of 5+ digits are replaced before saving. The log has no name, IP or user id columns.
- `/unanswered` can be protected with `ADMIN_TOKEN`.
- `data/questions.db` is in `.gitignore`, so the log is never committed.

## Done when

The widget on `widget/demo.html` chats with the running API. Checked by hand with the real server and the real Gemini key:

| Question | Result |
|---|---|
| How long does a project take? | Answered from faq.md with citation [1] |
| website banane mai kitna time lagta hai ? | Refused: "I don't have that information." |
| how mcuh a website cost? (typo) | Answered from faq.md [4], no amount given |
| how much a website cost? | Blocked by the price guard, fixed refusal |

`/unanswered` then showed "4 questions asked, 2 answered" with the refused and blocked questions listed.

## Honest limits

- **Streaming is simulated.** The full answer is made first (it must pass the citation and output checks) and then sent word by word. It is not token-by-token from Gemini. This is on purpose: checking an answer needs the whole answer.
- **Roman Urdu false refusal.** "website banane mai kitna time lagta hai ?" was refused although faq.md has the answer. Same kind of miss as #9 in the Week 5 manual check. The system refuses instead of guessing, which is the safer failure.
- **The input guard works on keywords.** A typo ("mcuh") skipped the price guard. The answer was still safe because of the citation check and the output guard, but the guard itself did not catch it.
- **Anonymisation cannot remove names.** If someone types their name in a question, it is saved.
- **`/unanswered` is public** unless `ADMIN_TOKEN` is set.
- **The rate limiter lives in memory.** It is not shared between several server processes.

## What I learned

- Why a browser needs a different way to read a POST stream than `EventSource`.
- How a rate limiter, CORS and an error handler each protect a different thing.
- That a second safety layer (citations and output guard) saved the answer when the first one (the keyword guard) missed.