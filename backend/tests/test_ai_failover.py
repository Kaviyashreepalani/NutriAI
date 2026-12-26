"""The AI service being busy, slow, broken or retired must cost little time and never raise."""
import asyncio

import httpx
import pytest

from app.core.config import settings
from app.services.llm import client


@pytest.fixture(autouse=True)
def gemini(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(settings, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(settings, "GEMINI_MODELS", "one,two")
    monkeypatch.setattr(client, "_working_gemini_model", None)
    client._resting_until.clear()
    yield
    client._resting_until.clear()


def _serve(monkeypatch, answers):
    asked = []

    async def post(self, url, **kw):
        model = url.split("/models/")[1].split(":")[0]
        asked.append(model)
        a = answers[model]
        if isinstance(a, Exception):
            raise a
        return a
    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    return asked


GOOD = httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "hello"}]}}]})


@pytest.mark.parametrize("bad", [httpx.Response(503, text="overloaded"), httpx.Response(429), httpx.ReadTimeout("slow"), httpx.ConnectError("down"),
                                 httpx.Response(404, text="This model is no longer available"), httpx.Response(200, json={}), httpx.Response(200, text="<html>"),
                                 httpx.Response(200, json={"candidates": [{"content": {"parts": None}}]})])
def test_backup_model_answers(monkeypatch, bad):
    asked = _serve(monkeypatch, {"one": bad, "two": GOOD})
    assert asyncio.run(client.generate_text("s", "p")) == "hello" and asked == ["one", "two"]


def test_outage_is_remembered_so_the_next_answer_is_instant(monkeypatch):
    asked = _serve(monkeypatch, {"one": httpx.ReadTimeout("slow"), "two": httpx.Response(503)})
    assert asyncio.run(client.generate_text("s", "p")) is None
    assert asyncio.run(client.generate_text("s", "p")) is None
    assert asked == ["one", "two"]
