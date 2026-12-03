"""Settings read from environment variables.

Settings are read on every call to :func:`get_settings` (it is cheap), so tests and
scripts can change environment variables at runtime.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

MODULE_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = MODULE_ROOT / "data"
DOTENV_PATH = MODULE_ROOT / ".env"


def load_dotenv(path: Path = DOTENV_PATH) -> None:
    """Load KEY=value lines from ``ai_module/.env`` into the environment.

    Variables already set in the environment win over the file. Set AI_DOTENV=0 to skip
    (the test suite does, so a local .env never changes test results).
    """
    if os.getenv("AI_DOTENV", "1") == "0" or not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.removeprefix("export ").strip()
        value = value.split(" #", 1)[0].strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value


load_dotenv()

# Defaults verified against the Mistral API (GET /v1/models + test calls) on 2026-12-03.
# "ministral-14b-latest" resolves to "ministral-14b-2512" (Ministral 3 14B Instruct) and
# "mistral-embed" to "mistral-embed-2312". The docs' general-purpose pick,
# "mistral-small-latest" (= mistral-small-2603, Mistral Small 4), was rate-limited to
# 0 requests/minute on the project's key, so the default is the strongest chat model the
# key can call. Override with MISTRAL_CHAT_MODEL=mistral-small-latest on a higher tier.
# Pinned versions keep the cache keys stable.
DEFAULT_CHAT_MODEL = "ministral-14b-2512"
DEFAULT_EMBED_MODEL = "mistral-embed-2312"

# Groq (optional chat provider). "openai/gpt-oss-120b" is listed as a production model on
# console.groq.com/docs/models (checked 2026-12-03); Groq has no embedding model.
DEFAULT_GROQ_CHAT_MODEL = "openai/gpt-oss-120b"

VALID_MODES = ("live", "record", "replay")
VALID_CHAT_PROVIDERS = ("mistral", "groq")


def _float(name: str, default: float) -> float:
    raw = os.getenv(name)
    return float(raw) if raw not in (None, "") else default


def _int(name: str, default: int) -> int:
    raw = os.getenv(name)
    return int(raw) if raw not in (None, "") else default


@dataclass(frozen=True)
class Settings:
    """All tunable parameters of the module."""

    chat_provider: str
    groq_api_key: str
    groq_chat_model: str
    groq_reasoning_effort: str
    mistral_api_key: str
    mistral_base_url: str
    chat_model: str
    embed_model: str
    ai_mode: str
    cache_dir: Path
    temperature: float
    random_seed: int
    http_timeout: float
    min_text_length: int
    # Matching: score = 100 * (w_sem * s_sem + w_comp * c_comp)
    w_sem: float
    w_comp: float
    # Linear rescaling of the raw cosine into s_sem (see matching.py and README).
    sem_cos_low: float
    sem_cos_high: float


def get_settings() -> Settings:
    """Build the settings from the current environment."""
    mode = os.getenv("AI_MODE", "live").strip().lower()
    if mode not in VALID_MODES:
        raise ValueError(f"AI_MODE must be one of {VALID_MODES}, got {mode!r}")
    chat_provider = os.getenv("AI_CHAT_PROVIDER", "mistral").strip().lower()
    if chat_provider not in VALID_CHAT_PROVIDERS:
        raise ValueError(f"AI_CHAT_PROVIDER must be one of {VALID_CHAT_PROVIDERS}, got {chat_provider!r}")
    return Settings(
        chat_provider=chat_provider,
        groq_api_key=os.getenv("GROQ_API_KEY", ""),
        groq_chat_model=os.getenv("GROQ_CHAT_MODEL", DEFAULT_GROQ_CHAT_MODEL),
        groq_reasoning_effort=os.getenv("GROQ_REASONING_EFFORT", "low"),
        mistral_api_key=os.getenv("MISTRAL_API_KEY", ""),
        mistral_base_url=os.getenv("MISTRAL_BASE_URL", "https://api.mistral.ai/v1"),
        chat_model=os.getenv("MISTRAL_CHAT_MODEL", DEFAULT_CHAT_MODEL),
        embed_model=os.getenv("MISTRAL_EMBED_MODEL", DEFAULT_EMBED_MODEL),
        ai_mode=mode,
        cache_dir=Path(os.getenv("AI_CACHE_DIR", str(MODULE_ROOT / "cache"))),
        temperature=_float("AI_TEMPERATURE", 0.0),
        random_seed=_int("AI_RANDOM_SEED", 42),
        http_timeout=_float("AI_HTTP_TIMEOUT", 60.0),
        min_text_length=_int("CV_MIN_TEXT_LENGTH", 200),
        w_sem=_float("MATCH_W_SEM", 0.6),
        w_comp=_float("MATCH_W_COMP", 0.4),
        sem_cos_low=_float("MATCH_SEM_COS_LOW", 0.65),
        sem_cos_high=_float("MATCH_SEM_COS_HIGH", 0.85),
    )
