"""Shared fixtures: an offline fake provider; no test ever touches the network."""
from __future__ import annotations

import os

os.environ["AI_DOTENV"] = "0"  # never read the developer's .env during tests

import hashlib
import json
import math
import re
from collections.abc import Callable
from pathlib import Path

import pytest

from app.providers.base import LLMProvider, Message
from app.schemas import Offer

DATA = Path(__file__).resolve().parent.parent / "data"


class FakeProvider(LLMProvider):
    """Scripted chat answers + deterministic bag-of-words embeddings."""

    chat_model = "fake-chat"
    embed_model = "fake-embed"

    def __init__(self, responses: list[str] | Callable[[list[Message]], str] | None = None) -> None:
        self.responses = responses if responses is not None else []
        self.chat_calls: list[list[Message]] = []
        self.embed_calls: list[list[str]] = []

    def chat_json(self, messages: list[Message]) -> str:
        self.chat_calls.append(messages)
        if callable(self.responses):
            return self.responses(messages)
        if not self.responses:
            raise AssertionError("FakeProvider: no scripted response left")
        return self.responses.pop(0)

    def embed(self, texts: list[str]) -> list[list[float]]:
        self.embed_calls.append(list(texts))
        return [_bow(t) for t in texts]


def _bow(text: str, dim: int = 256) -> list[float]:
    vec = [0.0] * dim
    for word in re.findall(r"\w+", text.lower()):
        vec[int(hashlib.md5(word.encode()).hexdigest(), 16) % dim] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


@pytest.fixture(autouse=True)
def offline_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """No API key and a throw-away cache: a stray real call fails instead of hitting the network."""
    monkeypatch.setenv("MISTRAL_API_KEY", "")
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("AI_CHAT_PROVIDER", "mistral")
    monkeypatch.setenv("AI_MODE", "live")
    monkeypatch.setenv("AI_CACHE_DIR", str(tmp_path / "cache"))


@pytest.fixture
def fake() -> FakeProvider:
    return FakeProvider()


@pytest.fixture
def offers() -> list[Offer]:
    return [Offer(**o) for o in json.loads((DATA / "offers.json").read_text(encoding="utf-8"))]


@pytest.fixture
def sami_pdf() -> bytes:
    return (DATA / "cvs" / "sami_ben_salah.pdf").read_bytes()
