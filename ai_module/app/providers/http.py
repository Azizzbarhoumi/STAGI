"""Shared HTTP POST with retries for OpenAI-style APIs (Mistral, Groq)."""
from __future__ import annotations

import time

import httpx

from app.providers.base import LLMError

_RETRY_STATUS = {429, 500, 502, 503, 504}


def post_json(url: str, api_key: str, body: dict, *, timeout: float, max_attempts: int, name: str,
              key_var: str) -> dict:
    """POST ``body`` and return the JSON answer; retry on 429/5xx and network errors.

    On HTTP 429 it waits for ``retry-after`` (or 31 s): low tiers allow a few requests/minute.
    """
    if not api_key:
        raise LLMError(f"{key_var} is not set (or use AI_MODE=replay with a filled cache).")
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    last_error = ""
    for attempt in range(max_attempts):
        wait = 2.0 * (attempt + 1)
        try:
            resp = httpx.post(url, json=body, headers=headers, timeout=timeout)
        except httpx.HTTPError as exc:
            last_error = f"network error: {exc}"
        else:
            if resp.status_code == 200:
                return resp.json()
            last_error = f"HTTP {resp.status_code}: {resp.text[:300]}"
            if resp.status_code not in _RETRY_STATUS:
                break
            if resp.status_code == 429:
                retry_after = resp.headers.get("retry-after", "")
                try:
                    wait = min(65.0, float(retry_after)) if retry_after else 31.0
                except ValueError:
                    wait = 31.0
        if attempt < max_attempts - 1:
            time.sleep(wait)
    raise LLMError(f"{name} call to {url} failed: {last_error}")


def message_text(data: dict, name: str) -> str:
    """Extract the assistant text from an OpenAI-style chat completion."""
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError(f"Unexpected {name} chat response shape: {str(data)[:300]}") from exc
    if isinstance(content, list):  # reasoning models may return typed chunks
        content = "".join(c.get("text", "") for c in content if c.get("type") == "text")
    if not isinstance(content, str):
        raise LLMError(f"{name} returned no text content")
    return content
