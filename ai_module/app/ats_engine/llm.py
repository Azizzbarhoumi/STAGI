"""LLM helpers of the ATS (both cached; neither returns the overall score).

* near misses: offer skills the CV expresses in other words. Not counted in the score: an
  ATS matches literal terms, so the advice is to add the exact term.
* checklist checks: project completeness, a targeted summary and spelling, each answer backed
  by an exact quote that code verifies (an unverified quote scores 0).

Both degrade gracefully: on a replay cache miss or an LLM failure they return nothing and a
note; the llm+quote items then score 0.
"""
from __future__ import annotations

import json
import re

from app.ats_engine.layout import fold
from app.providers.base import LLMError, LLMProvider, call_structured
from app.providers.cache import CacheMissError
from app.schemas import ChecklistLLMOutput, NearMissLLMOutput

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

_CHECK_SYSTEM = (
    "You check a CV for an applicant tracking system. Answer only from the text given and copy every "
    "quote EXACTLY as it appears (same words, same order, 3 to 20 words); a quote that is not in the "
    "text will be discarded and the check will fail.\n"
    "1. projects: for EACH project or experience listed in PROJECTS (in order), say whether it states "
    "its goal (what it was for), the technologies used, and a result or the candidate's role. For each "
    "of the three give ok and the quote that shows it (empty quote when ok is false).\n"
    "2. profile_target: does the SUMMARY name a target role or domain (for example 'internship in "
    "generative AI', 'data engineer')? Generic motivation ('passionate about technology') is not a "
    "target. Quote it.\n"
    "3. spelling_errors: clear spelling or grammar mistakes in the CV TEXT. Do not report style, "
    "capitalisation choices, missing accents in names, abbreviations, technical terms or words split "
    "by a line break. Quote the wrong words exactly and give the correction. Empty list if none.\n"
    'Answer with JSON only: {"projects": [{"name": "...", "goal": {"ok": true, "quote": "..."}, '
    '"technologies": {"ok": true, "quote": "..."}, "result_or_role": {"ok": false, "quote": ""}}], '
    '"profile_target": {"ok": true, "quote": "..."}, "spelling_errors": [{"quote": "...", "correction": "..."}]}'
)

_WS = re.compile(r"\s+")
_BULLETS = re.compile(r"[•▪◦●■□➤►▶✓✔★☆❖◆◇→⇒✦✧❯➔➢♦]")
_SPLIT_WORD = re.compile(r"\w-\s+\w")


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


def normalize_quote(text: str) -> str:
    """Whitespace, bullet glyphs, apostrophes and dashes normalised; case and accents kept."""
    text = text.replace("’", "'").replace("‘", "'").replace("–", "-").replace("—", "-")
    text = _BULLETS.sub(" ", text)
    return _WS.sub(" ", text).strip()


def line_break_artifact(quote: str) -> bool:
    """'pre- diction': a word split at a line break by the PDF, not a spelling error."""
    return bool(_SPLIT_WORD.search(quote))


def verified(quote: str, source: str) -> bool:
    """A quote counts only if it is a real substring of the source (whitespace normalised)."""
    q = normalize_quote(quote)
    return len(q) >= 3 and q in normalize_quote(source)


def checklist_checks(provider: LLMProvider, projects_text: str, summary_text: str,
                     cv_text: str) -> tuple[ChecklistLLMOutput | None, str | None]:
    """One call for the reading-comprehension items. Returns (output, note key if skipped)."""
    user = (f"PROJECTS:\n<<<\n{projects_text[:6000]}\n>>>\n\nSUMMARY:\n<<<\n{summary_text[:1500]}\n>>>\n\n"
            f"CV TEXT:\n<<<\n{cv_text[:9000]}\n>>>")
    try:
        return call_structured(provider, _CHECK_SYSTEM, user, ChecklistLLMOutput), None
    except CacheMissError:
        return None, "checklist_cache_miss"
    except LLMError:
        return None, "checklist_llm_error"
