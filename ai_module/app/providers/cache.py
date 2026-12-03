"""Disk cache around a provider, driven by AI_MODE.

Modes:
    live    read the cache; on a miss call the network and save the answer (default).
    record  always call the network and overwrite the cache entry.
    replay  cache only; never touch the network; a miss raises CacheMissError.

Keys are sha256(kind + model + payload). One JSON file per entry under
``<cache_dir>/<kind>/<key>.json`` so the cache can be committed and diffed.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from app.providers.base import LLMProvider, Message


class CacheMissError(RuntimeError):
    """Raised in replay mode when an entry is not in the cache."""


def cache_key(kind: str, model: str, payload: str) -> str:
    """sha256 of the call kind, the model and the prompt/text."""
    return hashlib.sha256(f"{kind}\n{model}\n{payload}".encode("utf-8")).hexdigest()


class CachedProvider(LLMProvider):
    """Wrap any provider with a disk cache and the live/record/replay modes."""

    def __init__(self, inner: LLMProvider, mode: str, cache_dir: Path) -> None:
        if mode not in ("live", "record", "replay"):
            raise ValueError(f"unknown AI_MODE {mode!r}")
        self.inner = inner
        self.mode = mode
        self.cache_dir = Path(cache_dir)
        self.chat_model = inner.chat_model
        self.embed_model = inner.embed_model
        # Extra settings that change answers (e.g. Groq reasoning effort) are part of the key.
        self._chat_tag = getattr(inner, "cache_tag", inner.chat_model)

    # -- storage -----------------------------------------------------------
    def _path(self, kind: str, key: str) -> Path:
        return self.cache_dir / kind / f"{key}.json"

    def _read(self, kind: str, key: str) -> dict | None:
        path = self._path(kind, key)
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def _write(self, kind: str, key: str, entry: dict) -> None:
        path = self._path(kind, key)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(entry, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)

    def _miss(self, kind: str, key: str, preview: str) -> CacheMissError:
        return CacheMissError(
            f"AI_MODE=replay and no cached {kind} entry {key[:12]}... in {self.cache_dir} "
            f"(input starts with: {preview[:80]!r}). Run once with AI_MODE=record or live to fill the cache."
        )

    # -- interface ---------------------------------------------------------
    def chat_json(self, messages: list[Message]) -> str:
        payload = json.dumps(messages, ensure_ascii=False, sort_keys=True)
        key = cache_key("chat", self._chat_tag, payload)
        if self.mode != "record":
            hit = self._read("chat", key)
            if hit is not None:
                return hit["response"]
            if self.mode == "replay":
                raise self._miss("chat", key, messages[-1]["content"])
        response = self.inner.chat_json(messages)
        self._write("chat", key, {"model": self.chat_model, "messages": messages, "response": response})
        return response

    def embed(self, texts: list[str]) -> list[list[float]]:
        keys = [cache_key("embed", self.embed_model, t) for t in texts]
        out: list[list[float] | None] = [None] * len(texts)
        todo: list[int] = []
        for i, key in enumerate(keys):
            hit = None if self.mode == "record" else self._read("embed", key)
            if hit is not None:
                out[i] = hit["vector"]
            elif self.mode == "replay":
                raise self._miss("embed", key, texts[i])
            else:
                todo.append(i)
        if todo:
            vectors = self.inner.embed([texts[i] for i in todo])
            for i, vec in zip(todo, vectors):
                out[i] = vec
                self._write("embed", keys[i], {"model": self.embed_model, "text": texts[i], "vector": vec})
        return [v for v in out if v is not None]
