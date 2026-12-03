"""LLM helpers of the ATS (both cached; neither returns the overall score).

* near misses: offer skills the CV expresses in other words. Not counted in the score: an
  ATS matches literal terms, so the advice is to add the exact term.
* content judgment: clarity and impact of the bullets, 0-10 each, blended with heuristics.

Both degrade gracefully: on a replay cache miss or an LLM failure they return ``None`` and
a note, and the report falls back to the deterministic part.
"""
from __future__ import annotations

import json
import re

from app.ats_engine.layout import fold
from app.providers.base import LLMError, LLMProvider, call_structured
from app.providers.cache import CacheMissError
from app.schemas import ContentJudgment, NearMissLLMOutput

_NEAR_SYSTEM = (
    "You compare a CV with skills an applicant tracking system searched for and did NOT find "
    "literally. For each skill in the list, decide whether the CV clearly expresses that same "
    "skill in other words (a synonym, a description of the technique, a translation, a specific "
    "tool of that exact category). Example: 'built a retrieval-augmented chatbot' expresses RAG. "
    "Do not infer from loosely related experience. Copy the exact CV excerpt (3 to 12 words) "
    "that shows it. Answer with JSON only: "
    '{"near_misses": [{"skill": "<skill from the list>", "evidence": "<exact CV excerpt>"}]} '
    "(empty list if none)."
)

_JUDGE_SYSTEM = (
    "You rate the bullet points of a CV, as a strict recruiter. Give two integers from 0 to 10.\n"
    "clarity: 0 = vague duties with no concrete detail; 5 = understandable but generic; "
    "10 = every bullet says precisely what was done, with which technology, in one short line.\n"
    "impact: 0 = no result at all; 5 = some results, few numbers; 10 = every bullet names a "
    "technology and a measurable result (number, %, time, volume).\n"
    'Use only the bullets given. Answer with JSON only: {"clarity": <0-10>, "impact": <0-10>}'
)

_WS = re.compile(r"\s+")


def _squash(text: str) -> str:
    return _WS.sub(" ", fold(text)).strip()


def near_misses(provider: LLMProvider, cv_text: str, missing: list[str]) -> tuple[list[str], str | None]:
    """Return (skills expressed in other words, note if the step was skipped)."""
    if not missing or not cv_text.strip():
        return [], None
    user = f"Skills not found literally:\n{json.dumps(missing, ensure_ascii=False)}\n\nCV text:\n<<<\n{cv_text[:12000]}\n>>>"
    try:
        out = call_structured(provider, _NEAR_SYSTEM, user, NearMissLLMOutput)
    except CacheMissError:
        return [], "near_misses_cache_miss"
    except LLMError:
        return [], "near_misses_llm_error"
    haystack = _squash(cv_text)
    wanted = {m.lower(): m for m in missing}
    found: list[str] = []
    for item in out.near_misses:
        skill = wanted.get(item.skill.strip().lower())
        if skill and skill not in found and item.evidence and _squash(item.evidence) in haystack:
            found.append(skill)
    return found, None


def judge_content(provider: LLMProvider, bullets: list[str]) -> tuple[ContentJudgment | None, str | None]:
    """Return (judgment, note if the step was skipped)."""
    if not bullets:
        return None, None
    user = "Bullets:\n" + "\n".join(f"- {b}" for b in bullets)
    try:
        return call_structured(provider, _JUDGE_SYSTEM, user, ContentJudgment), None
    except CacheMissError:
        return None, "judgment_cache_miss"
    except LLMError:
        return None, "judgment_llm_error"
