"""Request/response handling of the HTTP providers, with httpx mocked (no network)."""
import httpx
import pytest

import app.providers.http as http
from app.providers import get_provider
from app.providers.base import LLMError
from app.providers.groq import GroqProvider
from app.providers.mistral import MistralProvider
from tests.conftest import FakeProvider


class Recorder:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, url, json, headers, timeout):
        self.calls.append((url, json, headers))
        status, body = self.responses.pop(0)
        return httpx.Response(status, json=body, request=httpx.Request("POST", url))


def _chat(text):
    return {"choices": [{"message": {"role": "assistant", "content": text}}]}


def test_groq_chat_request_and_parsing(monkeypatch: pytest.MonkeyPatch) -> None:
    rec = Recorder([(200, _chat('{"ok": true}'))])
    monkeypatch.setattr(http.httpx, "post", rec)
    p = GroqProvider(api_key="k", chat_model="openai/gpt-oss-120b", embedder=FakeProvider())
    assert p.chat_json([{"role": "user", "content": "hi"}]) == '{"ok": true}'
    url, body, headers = rec.calls[0]
    assert url == "https://api.groq.com/openai/v1/chat/completions"
    assert body["response_format"] == {"type": "json_object"} and body["temperature"] == 0.0
    assert body["reasoning_effort"] == "low" and body["seed"] == 42
    assert headers["Authorization"] == "Bearer k"


def test_groq_delegates_embeddings() -> None:
    fake = FakeProvider()
    p = GroqProvider(api_key="k", chat_model="llama-3.3-70b-versatile", embedder=fake)
    assert len(p.embed(["a", "b"])) == 2 and fake.embed_calls == [["a", "b"]]
    assert p.embed_model == "fake-embed"


def test_retry_on_server_error_then_success(monkeypatch: pytest.MonkeyPatch) -> None:
    rec = Recorder([(503, {"error": "busy"}), (200, _chat("{}"))])
    monkeypatch.setattr(http.httpx, "post", rec)
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    p = MistralProvider(api_key="k", chat_model="m", embed_model="e")
    assert p.chat_json([{"role": "user", "content": "x"}]) == "{}"
    assert len(rec.calls) == 2


def test_client_error_raises_without_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    rec = Recorder([(401, {"message": "bad key"})])
    monkeypatch.setattr(http.httpx, "post", rec)
    p = MistralProvider(api_key="k", chat_model="m", embed_model="e")
    with pytest.raises(LLMError, match="HTTP 401"):
        p.chat_json([{"role": "user", "content": "x"}])
    assert len(rec.calls) == 1


def test_missing_key_is_a_clear_error() -> None:
    p = GroqProvider(api_key="", chat_model="m", embedder=FakeProvider())
    with pytest.raises(LLMError, match="GROQ_API_KEY"):
        p.chat_json([{"role": "user", "content": "x"}])


def test_get_provider_switches_on_env(monkeypatch: pytest.MonkeyPatch) -> None:
    assert isinstance(get_provider().inner, MistralProvider)
    monkeypatch.setenv("AI_CHAT_PROVIDER", "groq")
    p = get_provider()
    assert isinstance(p.inner, GroqProvider) and p.chat_model == "openai/gpt-oss-120b"
    assert p.embed_model == "mistral-embed-2312"


def test_reasoning_effort_is_part_of_the_cache_key() -> None:
    low = GroqProvider(api_key="k", chat_model="openai/gpt-oss-120b", embedder=FakeProvider())
    med = GroqProvider(api_key="k", chat_model="openai/gpt-oss-120b", embedder=FakeProvider(), reasoning_effort="medium")
    llama = GroqProvider(api_key="k", chat_model="llama-3.3-70b-versatile", embedder=FakeProvider())
    assert low.cache_tag != med.cache_tag
    assert llama.cache_tag == "llama-3.3-70b-versatile"


def test_groq_json_validate_failed_falls_back_to_plain_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    err = {"error": {"code": "json_validate_failed", "message": "Failed to validate JSON."}}
    rec = Recorder([(400, err), (200, _chat('{"ok": true}'))])
    monkeypatch.setattr(http.httpx, "post", rec)
    p = GroqProvider(api_key="k", chat_model="openai/gpt-oss-120b", embedder=FakeProvider())
    assert p.chat_json([{"role": "user", "content": "x"}]) == '{"ok": true}'
    assert "response_format" in rec.calls[0][1] and "response_format" not in rec.calls[1][1]
