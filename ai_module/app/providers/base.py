"""Provider interface and the structured-output helper (validation + one retry)."""
from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from typing import TypeVar

from pydantic import BaseModel, ValidationError

Message = dict[str, str]
T = TypeVar("T", bound=BaseModel)


class LLMError(RuntimeError):
    """The provider failed (network, HTTP error, bad response)."""


class LLMOutputError(LLMError):
    """The model returned invalid JSON twice in a row."""


class LLMProvider(ABC):
    """Minimal interface every LLM backend implements."""

    chat_model: str
    embed_model: str

    @abstractmethod
    def chat_json(self, messages: list[Message]) -> str:
        """Run a chat completion in JSON mode and return the raw text answer."""

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one embedding vector per input text, in order."""


_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def _clean(raw: str) -> str:
    """Strip markdown code fences some models wrap around JSON."""
    return _FENCE.sub("", raw.strip())


def call_structured(provider: LLMProvider, system: str, user: str, model_cls: type[T]) -> T:
    """Ask for JSON matching ``model_cls``; retry once with the error, then raise.

    Raises:
        LLMOutputError: if both answers are invalid.
    """
    messages: list[Message] = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    raw = provider.chat_json(messages)
    try:
        return model_cls.model_validate_json(_clean(raw))
    except (ValidationError, ValueError) as first_err:
        error_1 = _short_error(first_err)
    retry = messages + [
        {"role": "assistant", "content": raw},
        {
            "role": "user",
            "content": (
                "Your previous answer was not valid for the required JSON schema: "
                f"{error_1}\nReturn ONLY one valid JSON object with exactly these fields: "
                f"{json.dumps(model_cls.model_json_schema()['properties'], ensure_ascii=False)}"
            ),
        },
    ]
    raw_2 = provider.chat_json(retry)
    try:
        return model_cls.model_validate_json(_clean(raw_2))
    except (ValidationError, ValueError) as second_err:
        raise LLMOutputError(
            f"Model returned invalid JSON for {model_cls.__name__} twice. "
            f"First error: {error_1}. Second error: {_short_error(second_err)}"
        ) from second_err


def _short_error(err: Exception) -> str:
    text = str(err).replace("\n", " ")
    return text[:300]
