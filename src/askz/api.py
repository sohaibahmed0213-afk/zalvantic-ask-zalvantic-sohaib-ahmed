"""Web service for the assistant.

    uvicorn api:app --app-dir src/askz

POST /chat       answers a question; the answer is streamed as server-sent events
GET  /health     says that the service is running
GET  /unanswered a page with the questions the assistant could not answer
"""

import html
import json
import os
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

sys.path.insert(0, str(Path(__file__).resolve().parent))
from guardrails import guarded_answer  # noqa: E402
from store import DB_FILE, counts, log_question, unanswered  # noqa: E402


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


def sse(event, data):
    """One server-sent event. The data is JSON, so line breaks in the text cannot break the format."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def pieces(text):
    """The answer in small pieces (a word and its space), so that it can be streamed."""
    words = text.split(" ")
    return [word + " " for word in words[:-1]] + [words[-1]]


def create_app(retrieve=None, llm=None, db_file=DB_FILE, rate="10/minute", stream_delay=0.02, origins=None):
    """Build the app. Tests pass a fake retrieve and llm; the real server builds the real ones."""
    state = {"retrieve": retrieve, "llm": llm}

    @asynccontextmanager
    async def lifespan(_app):
        if state["retrieve"] is None:  # the real server: load the search indexes once
            from llm import generate
            from pipeline import build_retriever
            state["retrieve"], state["llm"] = build_retriever(), generate
        yield

    app = FastAPI(title="Ask Zalvantic", lifespan=lifespan)
    limiter = Limiter(key_func=get_remote_address)  # the IP is used for counting only, it is never saved
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    allowed = origins or [o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "*").split(",") if o.strip()]
    app.add_middleware(CORSMiddleware, allow_origins=allowed, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/chat")
    @limiter.limit(rate)
    def chat(request: Request, body: ChatRequest):
        try:
            result = guarded_answer(body.question, state["retrieve"], state["llm"])
        except Exception:  # the model is busy or the key is wrong: say so, never show the details
            return JSONResponse({"error": "The assistant is busy. Please try again in a minute."}, status_code=503)
        log_question(body.question, result["reason"], db_file)

        def stream():
            for piece in pieces(result["answer"]):
                yield sse("token", {"text": piece})
                time.sleep(stream_delay)
            yield sse("sources", [{"number": s["number"], "source": s["source"], "id": s["id"]} for s in result["sources"]])
            yield sse("done", {"reason": result["reason"]})

        return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})

    @app.get("/unanswered", response_class=HTMLResponse)
    def unanswered_page(token: str = ""):
        needed = os.environ.get("ADMIN_TOKEN", "")
        if needed and token != needed:
            return HTMLResponse("<h1>Not allowed</h1>", status_code=403)
        total, answered = counts(db_file)
        rows = "".join(
            f"<tr><td>{html.escape(question)}</td><td>{html.escape(reason)}</td><td>{times}</td><td>{html.escape(last)}</td></tr>"
            for question, reason, times, last in unanswered(db_file)
        ) or "<tr><td colspan='4'>No unanswered questions yet.</td></tr>"
        return (
            "<!doctype html><meta charset='utf-8'><title>Unanswered questions</title>"
            "<style>body{font-family:sans-serif;margin:2rem}table{border-collapse:collapse}"
            "td,th{border:1px solid #ccc;padding:6px 10px;text-align:left}</style>"
            f"<h1>Unanswered questions</h1><p>{total} questions asked, {answered} answered.</p>"
            f"<table><tr><th>Question</th><th>What happened</th><th>Times</th><th>Last asked (UTC)</th></tr>{rows}</table>"
        )

    return app


app = create_app()