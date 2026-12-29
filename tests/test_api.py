"""Run with:  pytest   (Ollama is not needed; the model call is faked.)"""
import os
import tempfile

# Use a throwaway database so tests never touch your real app.db.
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"

import pytest
import requests
from fastapi.testclient import TestClient

from app import ai
from app.main import app

client = TestClient(app)


def test_health_and_home_page():
    assert client.get("/health").json() == {"status": "ok"}
    page = client.get("/")
    assert page.status_code == 200 and "Local AI Notes" in page.text


def test_full_crud():
    created = client.post("/notes", json={"title": "First", "content": "Hello"})
    assert created.status_code == 201
    note_id = created.json()["id"]

    assert client.get(f"/notes/{note_id}").json()["title"] == "First"
    assert any(n["id"] == note_id for n in client.get("/notes").json())

    updated = client.put(f"/notes/{note_id}", json={"title": "New", "content": "Changed"})
    assert updated.json() == {"id": note_id, "title": "New", "content": "Changed"}

    assert client.delete(f"/notes/{note_id}").status_code == 200
    assert client.get(f"/notes/{note_id}").status_code == 404


@pytest.mark.parametrize("note_id", [999999, -1, 10**30])
def test_missing_note_is_404(note_id):
    body = {"title": "a", "content": "b"}
    assert client.get(f"/notes/{note_id}").status_code == 404
    assert client.put(f"/notes/{note_id}", json=body).status_code == 404
    assert client.delete(f"/notes/{note_id}").status_code == 404


@pytest.mark.parametrize("body", [
    {}, {"title": "", "content": "x"}, {"title": "   ", "content": "x"},
    {"title": "x" * 201, "content": "x"}, {"title": "x"},
])
def test_bad_note_is_rejected(body):
    assert client.post("/notes", json=body).status_code == 422


def test_ask_saves_history(monkeypatch):
    monkeypatch.setattr(ai, "ask_model", lambda question: "An answer.")
    reply = client.post("/ai/ask", json={"question": "What is an API?"})
    assert reply.status_code == 200 and reply.json()["answer"] == "An answer."
    assert client.get("/ai/history").json()[-1]["question"] == "What is an API?"


def test_empty_question_is_rejected():
    assert client.post("/ai/ask", json={"question": "  "}).status_code == 422


class FakeReply:
    def __init__(self, status, body):
        self.status_code, self.body = status, body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError()

    def json(self):
        return self.body


@pytest.mark.parametrize("fake, message", [
    (requests.ConnectionError(), "not running"),
    (requests.Timeout(), "too long"),
    (FakeReply(404, {}), "not found"),
    (FakeReply(500, {}), "error 500"),
    (FakeReply(200, {}), "could not read"),
])
def test_ollama_problems_give_503(monkeypatch, fake, message):
    def post(*args, **kwargs):
        if isinstance(fake, Exception):
            raise fake
        return fake

    monkeypatch.setattr(requests, "post", post)
    before = len(client.get("/ai/history").json())
    reply = client.post("/ai/ask", json={"question": "hi"})
    assert reply.status_code == 503 and message in reply.json()["detail"]
    assert len(client.get("/ai/history").json()) == before
