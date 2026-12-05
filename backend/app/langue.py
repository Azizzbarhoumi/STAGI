"""The language of the current request (FR or EN), for the texts the AI module writes.

The frontend sends its FR | EN choice in the ``X-Lang`` header; the middleware in ``main.py`` keeps it
in a context variable for the request. Without the header (API clients, background jobs) the language
is ``AI_LANG`` (French by default).
"""
from __future__ import annotations

from contextvars import ContextVar

from app.config import get_settings

LANGUES = ("fr", "en")
_langue: ContextVar[str | None] = ContextVar("langue", default=None)


def langue_defaut() -> str:
    return get_settings().ai_lang


def langue() -> str:
    """The language of the request in progress, else the default one."""
    return _langue.get() or langue_defaut()


def definir_langue(valeur: str | None):
    """Sets the request's language from a header value ("en", "en-US", "fr"...); returns the reset token."""
    code = (valeur or "").strip().lower()[:2]
    return _langue.set(code if code in LANGUES else None)


def reinitialiser_langue(token) -> None:
    _langue.reset(token)
