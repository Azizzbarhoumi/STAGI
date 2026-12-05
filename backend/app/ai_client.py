"""HTTP client of the AI module (never imported: called over HTTP at AI_BASE_URL).

Every call has a timeout. Any failure (module down, timeout, replay cache miss, provider error)
raises ``AIUnavailable`` with a short reason, so callers can keep the page working and show
"AI analysis unavailable". A PDF the AI module cannot read raises ``AIInvalidFile`` (HTTP 422).
"""
from __future__ import annotations

import json
from typing import Any

import httpx

from app.config import get_settings

# Tests replace this with an httpx.MockTransport (fake AI module, no network).
transport: httpx.BaseTransport | None = None


class AIUnavailable(Exception):
    """The AI module could not answer; ``reason`` is safe to show to the user."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class AIInvalidFile(Exception):
    """The AI module rejected the PDF (not a PDF, empty, encrypted, too large)."""

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


def _client() -> httpx.Client:
    s = get_settings()
    return httpx.Client(base_url=s.ai_base_url, timeout=s.ai_timeout_s, transport=transport)


def _detail(r: httpx.Response) -> str:
    try:
        d = r.json().get("detail")
        return d if isinstance(d, str) else json.dumps(d)[:300]
    except (ValueError, AttributeError):
        return r.text[:300]


def _call(method: str, path: str, **kwargs: Any) -> Any:
    try:
        with _client() as c:
            r = c.request(method, path, **kwargs)
    except httpx.TimeoutException:
        raise AIUnavailable("le module IA n'a pas répondu à temps")
    except httpx.HTTPError:
        raise AIUnavailable("le module IA est injoignable")
    if r.status_code == 503:
        raise AIUnavailable("cette demande n'est pas dans le cache de démonstration du module IA")
    if r.status_code == 502:
        raise AIUnavailable("le fournisseur IA a échoué")
    if r.status_code >= 400:
        raise AIUnavailable(f"erreur du module IA {r.status_code} : {_detail(r)}")
    return r.json()


def health() -> dict:
    return _call("GET", "/ai/health")


def analyse_cv(pdf: bytes, filename: str, lang: str, with_plan: bool = True) -> dict:
    """POST /ai/cv/analyse -> {text, skills, analysis, plan}."""
    try:
        with _client() as c:
            r = c.post("/ai/cv/analyse", params={"lang": lang, "with_plan": str(with_plan).lower()},
                       files={"file": (filename, pdf, "application/pdf")})
    except httpx.TimeoutException:
        raise AIUnavailable("le module IA n'a pas répondu à temps")
    except httpx.HTTPError:
        raise AIUnavailable("le module IA est injoignable")
    if r.status_code == 422:
        raise AIInvalidFile(_detail(r))
    if r.status_code == 503:
        raise AIUnavailable("ce CV n'est pas dans le cache de démonstration du module IA")
    if r.status_code == 502:
        raise AIUnavailable("le fournisseur IA a échoué")
    if r.status_code >= 400:
        raise AIUnavailable(f"erreur du module IA {r.status_code} : {_detail(r)}")
    return r.json()


def recommendations(cv_text: str, cv_skills: list[str], offers: list[dict]) -> list[dict]:
    return _call("POST", "/ai/recommendations", json={"cv_text": cv_text, "cv_skills": cv_skills, "offers": offers})


def match(cv_text: str, cv_skills: list[str], offer: dict) -> dict:
    return _call("POST", "/ai/match", json={"cv_text": cv_text, "cv_skills": cv_skills, "offer": offer})


# audience values of the AI module's public interface (/ai/explain): the organisation side and the student side
AUDIENCE_ORGANISME = "company"  # value fixed by ai_module, not a PFE Connect name
AUDIENCE_ETUDIANT = "student"


def explain(match_result: dict, cv_text: str, offer: dict, audience: str, lang: str) -> str:
    body = {"match": match_result, "cv_text": cv_text, "offer": offer, "audience": audience, "lang": lang}
    return _call("POST", "/ai/explain", json=body)["text"]


def skill_gaps(cv_text: str, cv_skills: list[str], offers: list[dict], top_n: int, lang: str) -> dict:
    body = {"cv_text": cv_text, "cv_skills": cv_skills, "offers": offers, "top_n": top_n, "lang": lang}
    return _call("POST", "/ai/skill-gaps", json=body)
