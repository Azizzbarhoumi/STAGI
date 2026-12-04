"""Student guidance: skills to learn (skill gaps) and a prioritized CV improvement plan.

Every number is computed here, in code: which skills are missing, how many offers need them,
how much the match score would rise, how many ATS points a change is worth. The LLM only
phrases the advice (see ``app/guidance_llm.py``), and its text is checked before it is used.
"""
from __future__ import annotations

from app.ats_engine.weights import load_weights
from app.matching import _canon, _result, semantic_cosines
from app.providers.base import LLMProvider
from app.schemas import ATSReport, ImprovementPlan, Offer, PlanStep, SkillGap, SkillGapReport

MAX_GAPS = 8
_EFFORT_RANK = {"quick": 0, "medium": 1, "long": 2}
UP_TO = {"fr": "jusqu'à {n}", "en": "up to {n}"}
DISCLAIMER = {
    "fr": "Score potentiel si toutes les étapes sont faites : un ordre de grandeur, pas une prédiction.",
    "en": "Potential score if every step is done: an order of magnitude, not a prediction.",
}


def _provider(provider: LLMProvider | None) -> LLMProvider:
    if provider is None:
        from app.providers import get_provider

        provider = get_provider()
    return provider


# ---- Feature 1: skill gaps ---------------------------------------------------------------------
def compute_gaps(cv_text: str, cv_skills: list[str], offers: list[Offer], top_n: int = 5,
                 provider: LLMProvider | None = None) -> tuple[list[int], list[SkillGap]]:
    """The top_n offers by match score, and the required skills the CV lacks in them.

    ``score_gain`` re-runs the match formula with the skill added to ``cv_skills``: only the
    skill-coverage part changes, so the semantic part (the embeddings) is reused as is.
    """
    if not offers:
        return [], []
    provider = _provider(provider)
    cosines = dict(zip((o.id for o in offers), semantic_cosines(cv_text, offers, provider)))
    results = sorted((_result(o, cosines[o.id], cv_skills) for o in offers),
                     key=lambda r: (-r.score, -r.c_comp, r.offer_id))[:top_n]
    by_id = {o.id: o for o in offers}
    have = {_canon(s) for s in cv_skills}

    found: dict[str, dict] = {}  # canonical label -> {skill, offer_ids, gains}
    for res in results:
        offer = by_id[res.offer_id]
        for skill in res.missing_skills:
            key = _canon(skill)
            if key in have:  # never suggest a skill the CV already has
                continue
            entry = found.setdefault(key, {"skill": skill, "offer_ids": [], "gains": []})
            if offer.id in entry["offer_ids"]:
                continue
            after = _result(offer, cosines[offer.id], cv_skills + [skill])
            entry["offer_ids"].append(offer.id)
            entry["gains"].append(after.score - res.score)

    # priority: offers affected, then average gain; ties (frequent: every offer with 5 required
    # skills gives the same +8.0) go to the skill needed by the better-matching offer
    rank = {r.offer_id: n for n, r in enumerate(results)}
    for e in found.values():  # scores are rounded to 0.1, so is the gain (no float noise in the order)
        e["gain"] = round(sum(e["gains"]) / len(e["gains"]), 1)
    ranked = sorted(found.values(), key=lambda e: (-len(e["offer_ids"]), -e["gain"],
                                                   min(rank[i] for i in e["offer_ids"]), e["skill"].lower()))[:MAX_GAPS]
    gaps = [SkillGap(skill=e["skill"], priority=i, offers_affected=len(e["offer_ids"]), offer_ids=e["offer_ids"],
                     score_gain=e["gain"])
            for i, e in enumerate(ranked, start=1)]
    return [r.offer_id for r in results], gaps


def skill_gaps(cv_text: str, cv_skills: list[str], offers: list[Offer], top_n: int = 5, lang: str = "fr",
               provider: LLMProvider | None = None) -> SkillGapReport:
    """Skills to learn to match more of the best offers, most useful first (at most 8)."""
    if lang not in DISCLAIMER:
        raise ValueError("lang must be 'fr' or 'en'")
    from app.guidance_llm import learning_tips

    provider = _provider(provider)
    considered, gaps = compute_gaps(cv_text, cv_skills, offers, top_n, provider)
    notes: list[str] = []
    tips = learning_tips(provider, [g.skill for g in gaps], cv_skills, lang, notes)
    for g in gaps:
        g.how_to_learn = tips.get(g.skill)
    return SkillGapReport(offers_considered=considered, gaps=gaps, notes=notes)


# ---- Feature 2: CV improvement plan ------------------------------------------------------------
def compute_plan(report: ATSReport, lang: str = "fr") -> ImprovementPlan:
    """One step per checklist item that lost points; most points first, quick first on ties."""
    cfg = load_weights()["improvement"]
    effort = cfg["effort"]
    order = {i.id: n for n, i in enumerate(report.items)}
    lost = [i for i in report.items if i.earned < i.max or (i.max == 0 and i.earned < 0)]
    lost.sort(key=lambda i: (-(i.max - i.earned), _EFFORT_RANK[effort[i.id]], order[i.id]))
    steps = [PlanStep(item_id=i.id, block=i.block, label=i.label, action=i.fix or i.label,
                      points_gain=round(i.max - i.earned, 2), effort=effort[i.id])
             for i in lost[: cfg["max_steps"]]]
    gain = round(sum(s.points_gain for s in steps), 2)
    # capped (YAML), and never below the current score when that is already above the cap
    potential = int(round(max(report.score_ats, min(report.score_ats + gain, cfg["potential_cap"]))))
    return ImprovementPlan(score_ats=report.score_ats, steps=steps, potential_gain=gain, potential_score=potential,
                           potential_label=UP_TO[lang].format(n=potential), disclaimer=DISCLAIMER[lang])


def improvement_plan(report: ATSReport, cv_text: str, lang: str = "fr",
                     provider: LLMProvider | None = None) -> ImprovementPlan:
    """Prioritized CV changes, each with the ATS points it would earn back."""
    if lang not in DISCLAIMER:
        raise ValueError("lang must be 'fr' or 'en'")
    from app.guidance_llm import phrase_plan

    plan = compute_plan(report, lang)
    evidence = {i.id: i.evidence or "" for i in report.items}
    steps = [{"item_id": st.item_id, "label": st.label, "action": st.action, "evidence": evidence[st.item_id]}
             for st in plan.steps]
    bullet_items = set(load_weights()["improvement"]["bullet_items"])
    phrased = phrase_plan(_provider(provider), steps, cv_text, bullet_items, lang, plan.notes)
    for st in plan.steps:
        action, example = phrased.get(st.item_id, (None, None))
        st.action = action or st.action
        st.example = example
    return plan
