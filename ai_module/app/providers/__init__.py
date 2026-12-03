"""LLM / embedding providers and the disk cache."""
from __future__ import annotations

from app.config import get_settings
from app.providers.base import LLMProvider
from app.providers.cache import CachedProvider


def get_provider() -> LLMProvider:
    """Return the configured provider (Mistral) wrapped by the disk cache."""
    from app.providers.mistral import MistralProvider

    s = get_settings()
    inner = MistralProvider(
        api_key=s.mistral_api_key,
        chat_model=s.chat_model,
        embed_model=s.embed_model,
        base_url=s.mistral_base_url,
        temperature=s.temperature,
        random_seed=s.random_seed,
        timeout=s.http_timeout,
    )
    return CachedProvider(inner, mode=s.ai_mode, cache_dir=s.cache_dir)
