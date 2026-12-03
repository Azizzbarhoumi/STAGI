"""CV / offer matching: semantic similarity + skill coverage.

score = 100 * (w_sem * s_sem + w_comp * c_comp)   (weights from config, default 0.6 / 0.4)

s_sem rescaling: mistral-embed cosines between any two professional texts sit in a narrow
high band (0.70 to 0.80 on our 24 test pairs: unrelated CV/offer pairs about 0.70-0.72,
strong matches about 0.78-0.80), so clipping the cosine to [0, 1] would give every pair
roughly 0.75 and the semantic part would barely discriminate. We map the cosine linearly
from [MATCH_SEM_COS_LOW, MATCH_SEM_COS_HIGH] (default [0.65, 0.85]) to [0, 1] and clip:
unrelated pairs land near 0.25-0.35, strong matches near 0.65-0.75, leaving headroom on both
sides. The bounds are fixed (not min-max over the current offers) so a score does not change
when other offers are added; scripts/evaluate.py -v prints the observed cosine range to
re-calibrate them.
"""
from __future__ import annotations

import math

from app.config import get_settings
from app.providers.base import LLMProvider
from app.schemas import MatchResult, Offer
from app.skills import normalize_label


def offer_text(offer: Offer) -> str:
    """Text embedded for an offer: title, description and required skills."""
    skills = ", ".join(offer.required_skills)
    return f"{offer.title}\n{offer.description}\nRequired skills: {skills}"


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def rescale_cosine(cos: float) -> float:
    """Map a raw cosine to s_sem in [0, 1] with the configured bounds."""
    s = get_settings()
    span = s.sem_cos_high - s.sem_cos_low
    value = (cos - s.sem_cos_low) / span if span > 0 else cos
    return min(1.0, max(0.0, value))


def _canon(skill: str) -> str:
    return (normalize_label(skill) or skill.strip()).lower()


def skill_overlap(cv_skills: list[str], required: list[str]) -> tuple[float, list[str], list[str]]:
    """Return (c_comp, matching, missing) using canonical labels; c_comp=0 without requirements."""
    have = {_canon(s) for s in cv_skills}
    matching = [r for r in required if _canon(r) in have]
    missing = [r for r in required if _canon(r) not in have]
    c_comp = len(matching) / len(required) if required else 0.0
    return c_comp, matching, missing


def _result(offer: Offer, cos: float, cv_skills: list[str]) -> MatchResult:
    s = get_settings()
    s_sem = rescale_cosine(cos)
    c_comp, matching, missing = skill_overlap(cv_skills, offer.required_skills)
    score = 100 * (s.w_sem * s_sem + s.w_comp * c_comp)
    return MatchResult(
        offer_id=offer.id,
        score=round(min(100.0, max(0.0, score)), 1),
        s_sem=round(s_sem, 4),
        c_comp=round(c_comp, 4),
        matching_skills=matching,
        missing_skills=missing,
    )


def semantic_cosines(cv_text: str, offers: list[Offer], provider: LLMProvider | None = None) -> list[float]:
    """Raw cosine between the CV embedding and each offer embedding (one batched call)."""
    if provider is None:
        from app.providers import get_provider

        provider = get_provider()
    vectors = provider.embed([cv_text] + [offer_text(o) for o in offers])
    return [cosine(vectors[0], v) for v in vectors[1:]]


def match(cv_text: str, cv_skills: list[str], offer: Offer, provider: LLMProvider | None = None) -> MatchResult:
    """Score one CV against one offer."""
    cos = semantic_cosines(cv_text, [offer], provider)[0]
    return _result(offer, cos, cv_skills)


def recommend(
    cv_text: str, cv_skills: list[str], offers: list[Offer], provider: LLMProvider | None = None
) -> list[MatchResult]:
    """Score a CV against every offer, best first (ties: more skills covered, then offer id)."""
    if not offers:
        return []
    cosines = semantic_cosines(cv_text, offers, provider)
    results = [_result(o, c, cv_skills) for o, c in zip(offers, cosines)]
    return sorted(results, key=lambda r: (-r.score, -r.c_comp, r.offer_id))
