"""Short natural-language explanations of a match (company view, student view)."""
from __future__ import annotations

import json
import re

from app.providers.base import LLMProvider, call_structured
from app.schemas import MatchResult, Offer, TextLLMOutput

_LANG_NAME = {"fr": "French", "en": "English"}

_RULES = """Rules:
- Use ONLY facts present in the CV text, the offer and the match data below. Never invent
  experience, employers, numbers or skills. A skill listed in missing_skills is NOT shown in
  the CV: never present it as something the candidate has.
- Short sentences, at most 4 sentences and 80 words in total.
- Plain text only: no markdown, no asterisks, no bullet points, no greeting.
- Write in {language}.
- Answer with JSON only: {{"text": "<your answer>"}}"""

_COMPANY = """You help a company recruiter understand a candidate's match score for an internship.
Write exactly 3 sentences: (1) the main strengths of the candidate for this offer, citing
skills or projects from the CV; (2) the main gaps, based on missing_skills; (3) one concrete
interview question that checks the most important gap or claim.
""" + _RULES

_STUDENT = """You coach a student who wants this internship. Write 2 or 3 sentences, one per
action, addressed to the student, giving the most valuable actions to improve their fit for
THIS offer. An action is either learning a missing skill (with a small project idea that uses
it) or a precise change to the CV that better shows experience the CV already contains.
If a skill or result is not already in the CV, the action is to learn or practise it, never to
add it to the CV: do not ask the student to write that they used a tool or measured a metric
unless the CV text already says so.
""" + _RULES

_MARKDOWN = re.compile(r"\*\*|__|(?<!\w)[*_](?=\S)|(?<=\S)[*_](?!\w)|^#+\s*|`", re.MULTILINE)


def _plain(text: str) -> str:
    """Remove markdown emphasis that small models sometimes add despite the instructions."""
    return re.sub(r"\s+", " ", _MARKDOWN.sub("", text)).strip()


def _context(match: MatchResult, cv_text: str, offer: Offer) -> str:
    match_data = {
        "score": match.score,
        "semantic_similarity_0_1": match.s_sem,
        "skill_coverage_0_1": match.c_comp,
        "matching_skills": match.matching_skills,
        "missing_skills": match.missing_skills,
    }
    offer_data = offer.model_dump(include={"title", "description", "city", "duration_months", "required_skills"})
    return (
        f"Offer:\n{json.dumps(offer_data, ensure_ascii=False)}\n\n"
        f"Match data (score out of 100):\n{json.dumps(match_data, ensure_ascii=False)}\n\n"
        f"CV text:\n<<<\n{cv_text[:12000]}\n>>>"
    )


def _run(system: str, match: MatchResult, cv_text: str, offer: Offer, lang: str,
         provider: LLMProvider | None) -> str:
    if lang not in _LANG_NAME:
        raise ValueError("lang must be 'fr' or 'en'")
    if provider is None:
        from app.providers import get_provider

        provider = get_provider()
    out = call_structured(provider, system.format(language=_LANG_NAME[lang]),
                          _context(match, cv_text, offer), TextLLMOutput)
    return _plain(out.text)


def explain_for_company(match: MatchResult, cv_text: str, offer: Offer, lang: str = "fr",
                        provider: LLMProvider | None = None) -> str:
    """Why this score: strengths, gaps and one interview question (max 4 sentences)."""
    return _run(_COMPANY, match, cv_text, offer, lang, provider)


def advice_for_student(match: MatchResult, cv_text: str, offer: Offer, lang: str = "fr",
                       provider: LLMProvider | None = None) -> str:
    """The 2-3 most valuable skills or CV changes to improve the fit (max 4 sentences)."""
    return _run(_STUDENT, match, cv_text, offer, lang, provider)
