"""Block 3 (heuristic part): content quality of the bullets, measured in code."""
from __future__ import annotations

import re
from dataclasses import dataclass

from app.ats_engine.layout import Layout, fold
from app.skills import match_skills

_YEAR = re.compile(r"\b(19|20)\d{2}\b")
# Action verbs (folded). French past participles / infinitives and English past tense.
_VERBS_FR = {
    "developpe", "concu", "realise", "automatise", "reduit", "optimise", "deploye", "cree", "implemente",
    "mis", "mene", "pilote", "construit", "entraine", "ameliore", "analyse", "integre", "redige", "gere",
    "lance", "teste", "conçu", "modelise", "programme", "configure", "migre", "encadre", "anime", "obtenu",
    "developper", "concevoir", "realiser", "automatiser", "optimiser", "deployer", "creer", "implementer",
}
_VERBS_EN = {
    "built", "developed", "designed", "created", "implemented", "optimised", "optimized", "trained", "deployed",
    "reduced", "improved", "automated", "led", "launched", "analysed", "analyzed", "integrated", "wrote",
    "managed", "tested", "migrated", "delivered", "increased", "achieved", "engineered", "architected",
}
_VAGUE = {"participation", "aide", "travail", "helped", "worked", "participated", "assisted", "plusieurs",
          "involved", "various", "divers"}


@dataclass
class ContentStats:
    bullets: int
    action_share: float
    quantified_share: float
    length_ok_share: float
    named_tech_share: float
    vague: int
    score: float  # weighted heuristic score in [0, 1]


def _first_word(bullet: str) -> str:
    words = re.findall(r"[\w'’-]+", bullet)
    return fold(words[0]) if words else ""


def is_action(bullet: str) -> bool:
    """Starts with a known action verb, a French past participle ("Optimisé") or an -ed verb."""
    w = _first_word(bullet)
    if not w or w in _VAGUE:
        return False
    raw = bullet.split()[0].lower()
    return w in _VERBS_FR or w in _VERBS_EN or raw.endswith(("é", "és")) or (len(w) > 4 and w.endswith("ed"))


def is_quantified(bullet: str) -> bool:
    return bool(re.search(r"\d", _YEAR.sub("", bullet)))


def content_stats(layout: Layout, cfg: dict) -> ContentStats:
    """Share of bullets that start with an action verb, carry a number, have a sane length,
    and name a technology (project/experience bullets)."""
    bullets = [b for _, b in layout.bullets]
    if not bullets:
        return ContentStats(0, 0, 0, 0, 0, 0, 0.05)
    n = len(bullets)
    lo, hi = cfg["bullet_words_min"], cfg["bullet_words_max"]
    action = sum(is_action(b) for b in bullets) / n
    quant = sum(is_quantified(b) for b in bullets) / n
    length_ok = sum(lo <= len(b.split()) <= hi for b in bullets) / n
    ctx = [b for s, b in layout.bullets if s in ("experience", "projects")] or bullets
    named = sum(bool(match_skills(b)) for b in ctx) / len(ctx)
    vague = sum(_first_word(b) in _VAGUE for b in bullets)
    h = cfg["heuristics"]
    score = (h["action_verbs"] * action + h["quantified"] * quant + h["bullet_length"] * length_ok
             + h["named_tech"] * named)
    return ContentStats(n, action, quant, length_ok, named, vague, round(score, 4))
