"""Groq implementation of :class:`LLMProvider` for chat.

Groq offers no embedding model, so ``embed()`` is delegated to another provider (Mistral by
default). Keeping the same embeddings also keeps the matching calibration unchanged.
"""
from __future__ import annotations

from app.providers.base import LLMError, LLMProvider, Message
from app.providers.http import message_text, post_json


class GroqProvider(LLMProvider):
    """Chat (JSON object mode) through Groq's OpenAI-compatible API; embeddings delegated."""

    def __init__(
        self,
        api_key: str,
        chat_model: str,
        embedder: LLMProvider,
        base_url: str = "https://api.groq.com/openai/v1",
        temperature: float = 0.0,
        seed: int | None = 42,
        reasoning_effort: str | None = "low",
        timeout: float = 60.0,
        max_attempts: int = 4,
    ) -> None:
        self.api_key = api_key
        self.chat_model = chat_model
        self.embedder = embedder
        self.embed_model = embedder.embed_model
        self.base_url = base_url.rstrip("/")
        self.temperature = temperature
        self.seed = seed
        self.reasoning_effort = reasoning_effort
        self.timeout = timeout
        self.max_attempts = max_attempts

    @property
    def _effort(self) -> str | None:
        return self.reasoning_effort if self.chat_model.startswith("openai/gpt-oss") else None

    @property
    def cache_tag(self) -> str:
        """Model id plus the reasoning effort, used in cache keys."""
        return f"{self.chat_model}|effort={self._effort}" if self._effort else self.chat_model

    def chat_json(self, messages: list[Message]) -> str:
        body: dict = {
            "model": self.chat_model,
            "messages": messages,
            "temperature": self.temperature,
            "response_format": {"type": "json_object"},
        }
        if self.seed is not None:
            body["seed"] = self.seed
        # gpt-oss models reason before answering; "low" keeps latency and token use small.
        if self._effort:
            body["reasoning_effort"] = self._effort
        try:
            data = self._post(body)
        except LLMError as exc:
            # Groq's JSON mode sometimes rejects a generation server-side (HTTP 400
            # "json_validate_failed"). Ask again without JSON mode: the prompt still requires
            # JSON and call_structured() validates it (and retries once if needed).
            if "json_validate_failed" not in str(exc):
                raise
            body = {k: v for k, v in body.items() if k != "response_format"}
            data = self._post(body)
        return message_text(data, "Groq")

    def _post(self, body: dict) -> dict:
        return post_json(f"{self.base_url}/chat/completions", self.api_key, body, timeout=self.timeout,
                         max_attempts=self.max_attempts, name="Groq", key_var="GROQ_API_KEY")

    def embed(self, texts: list[str]) -> list[list[float]]:
        return self.embedder.embed(texts)
