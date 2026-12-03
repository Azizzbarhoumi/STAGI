"""Mistral implementation of :class:`LLMProvider` (plain REST calls with httpx)."""
from __future__ import annotations

import time

import httpx

from app.providers.base import LLMError, LLMProvider, Message

_RETRY_STATUS = {429, 500, 502, 503, 504}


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
        self.max_attempts = max_attempts
        self.api_key = api_key
        self.chat_model = chat_model
        self.embed_model = embed_model
        self.base_url = base_url.rstrip("/")
        self.temperature = temperature
        self.random_seed = random_seed
        self.timeout = timeout

    def _post(self, path: str, body: dict) -> dict:
        if not self.api_key:
            raise LLMError("MISTRAL_API_KEY is not set (or use AI_MODE=replay with a filled cache).")
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        last_error = ""
        for attempt in range(self.max_attempts):
            wait = 2.0 * (attempt + 1)
            try:
                resp = httpx.post(f"{self.base_url}{path}", json=body, headers=headers, timeout=self.timeout)
            except httpx.HTTPError as exc:
                last_error = f"network error: {exc}"
            else:
                if resp.status_code == 200:
                    return resp.json()
                last_error = f"HTTP {resp.status_code}: {resp.text[:300]}"
                if resp.status_code not in _RETRY_STATUS:
                    break
                if resp.status_code == 429:
                    # Low tiers allow a few requests per minute: wait for the window to reset.
                    retry_after = resp.headers.get("retry-after")
                    wait = float(retry_after) if retry_after and retry_after.isdigit() else 31.0
            if attempt < self.max_attempts - 1:
                time.sleep(wait)
        raise LLMError(f"Mistral call to {path} failed: {last_error}")

    def chat_json(self, messages: list[Message]) -> str:
        body: dict = {
            "model": self.chat_model,
            "messages": messages,
            "temperature": self.temperature,
            "response_format": {"type": "json_object"},
        }
        if self.random_seed is not None:
            body["random_seed"] = self.random_seed
        data = self._post("/chat/completions", body)
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"Unexpected chat response shape: {str(data)[:300]}") from exc
        if isinstance(content, list):  # reasoning models may return typed chunks
            content = "".join(c.get("text", "") for c in content if c.get("type") == "text")
        return content

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), 16):
            batch = texts[start : start + 16]
            data = self._post("/embeddings", {"model": self.embed_model, "input": batch})
            items = sorted(data["data"], key=lambda d: d["index"])
            vectors.extend(item["embedding"] for item in items)
        return vectors
