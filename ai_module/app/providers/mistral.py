"""Mistral implementation of :class:`LLMProvider` (plain REST calls with httpx)."""
from __future__ import annotations

from app.providers.base import LLMProvider, Message
from app.providers.http import message_text, post_json


class MistralProvider(LLMProvider):
    """Chat (JSON mode) and embeddings through the Mistral La Plateforme API."""

    def __init__(
        self,
        api_key: str,
        chat_model: str,
        embed_model: str,
        base_url: str = "https://api.mistral.ai/v1",
        temperature: float = 0.0,
        random_seed: int | None = 42,
        timeout: float = 60.0,
        max_attempts: int = 4,
    ) -> None:
        self.api_key = api_key
        self.chat_model = chat_model
        self.embed_model = embed_model
        self.base_url = base_url.rstrip("/")
        self.temperature = temperature
        self.random_seed = random_seed
        self.timeout = timeout
        self.max_attempts = max_attempts

    def _post(self, path: str, body: dict) -> dict:
        return post_json(f"{self.base_url}{path}", self.api_key, body, timeout=self.timeout,
                         max_attempts=self.max_attempts, name="Mistral", key_var="MISTRAL_API_KEY")

    def chat_json(self, messages: list[Message]) -> str:
        body: dict = {
            "model": self.chat_model,
            "messages": messages,
            "temperature": self.temperature,
            "response_format": {"type": "json_object"},
        }
        if self.random_seed is not None:
            body["random_seed"] = self.random_seed
        return message_text(self._post("/chat/completions", body), "Mistral")

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), 16):
            batch = texts[start : start + 16]
            data = self._post("/embeddings", {"model": self.embed_model, "input": batch})
            items = sorted(data["data"], key=lambda d: d["index"])
            vectors.extend(item["embedding"] for item in items)
        return vectors
