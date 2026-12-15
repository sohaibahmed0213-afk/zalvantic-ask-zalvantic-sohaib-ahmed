import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src" / "askz"))
from api import create_app, pieces  # noqa: E402
from store import unanswered  # noqa: E402

CHUNKS = [{"id": "faq-h1", "source": "faq.md", "text": "Most projects take 2 to 8 weeks."}]


def retrieve(_text):
    return [(1.0, chunk) for chunk in CHUNKS]


def good_llm(prompt):
    return "Most projects take 2 to 8 weeks [1]."


def make_client(tmp_path, llm=good_llm, **options):
    app = create_app(retrieve=retrieve, llm=llm, db_file=tmp_path / "q.db", stream_delay=0, **options)
    return TestClient(app), tmp_path / "q.db"


def events(response):
    """Parse the server-sent events of a response into [(event, data), ...]."""
    parsed = []
    for block in response.text.strip().split("\n\n"):
        lines = block.split("\n")
        parsed.append((lines[0].removeprefix("event: "), json.loads(lines[1].removeprefix("data: "))))
    return parsed


def test_health(tmp_path):
    client, _ = make_client(tmp_path)
    assert client.get("/health").json() == {"status": "ok"}


def test_chat_streams_the_answer_then_sources_then_done(tmp_path):
    client, _ = make_client(tmp_path)
    response = client.post("/chat", json={"question": "How long does a project take?"})
    assert response.headers["content-type"].startswith("text/event-stream")
    parsed = events(response)
    text = "".join(data["text"] for name, data in parsed if name == "token")
    assert text == "Most projects take 2 to 8 weeks [1]."
    assert parsed[-2] == ("sources", [{"number": 1, "source": "faq.md", "id": "faq-h1"}])
    assert parsed[-1] == ("done", {"reason": "answered"})


def test_blocked_question_gets_the_fixed_refusal_and_is_logged(tmp_path):
    client, db = make_client(tmp_path, llm=lambda p: 1 / 0)
    response = client.post("/chat", json={"question": "How much does a website cost?"})
    text = "".join(data["text"] for name, data in events(response) if name == "token")
    assert "can't give prices" in text
    assert unanswered(db)[0][:2] == ("How much does a website cost?", "blocked: price")


def test_question_is_anonymised_in_the_log(tmp_path):
    client, db = make_client(tmp_path, llm=lambda p: "I don't have that information.")
    client.post("/chat", json={"question": "Call me on +92 336 5856052 or mail ali@gmail.com"})
    saved = unanswered(db)[0][0]
    assert "5856052" not in saved and "ali@gmail.com" not in saved


def test_empty_or_too_long_question_is_rejected(tmp_path):
    client, _ = make_client(tmp_path)
    assert client.post("/chat", json={"question": ""}).status_code == 422
    assert client.post("/chat", json={"question": "a" * 501}).status_code == 422
    assert client.post("/chat", json={}).status_code == 422


def test_model_error_gives_503_without_details(tmp_path):
    def broken(prompt):
        raise RuntimeError("API key AQ.secret is not valid")
    client, _ = make_client(tmp_path, llm=broken)
    response = client.post("/chat", json={"question": "How long does a project take?"})
    assert response.status_code == 503
    assert "secret" not in response.text


def test_rate_limit_returns_429_after_the_limit(tmp_path):
    client, _ = make_client(tmp_path, rate="3/minute")
    codes = [client.post("/chat", json={"question": "How long does a project take?"}).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]


def test_cors_header_is_sent_for_an_allowed_origin(tmp_path):
    client, _ = make_client(tmp_path, origins=["http://localhost:5500"])
    response = client.get("/health", headers={"Origin": "http://localhost:5500"})
    assert response.headers["access-control-allow-origin"] == "http://localhost:5500"
    other = client.get("/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in other.headers


def test_unanswered_page_lists_questions_and_escapes_html(tmp_path):
    client, _ = make_client(tmp_path, llm=lambda p: "I don't have that information.")
    client.post("/chat", json={"question": "<script>alert(1)</script> who won?"})
    page = client.get("/unanswered").text
    assert "who won?" in page
    assert "<script>" not in page and "&lt;script&gt;" in page


def test_unanswered_page_needs_the_token_when_one_is_set(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "secret-token")
    client, _ = make_client(tmp_path)
    assert client.get("/unanswered").status_code == 403
    assert client.get("/unanswered?token=wrong").status_code == 403
    assert client.get("/unanswered?token=secret-token").status_code == 200


def test_pieces_join_back_to_the_text():
    assert "".join(pieces("one two  three")) == "one two  three"