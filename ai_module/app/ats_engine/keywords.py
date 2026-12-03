"""Block 2: literal keyword match between the parsed CV and an offer (deterministic).

Real ATS mostly match literal terms: a skill counts only when its label or one of its
aliases from ``skills.json`` appears in the text (case/accents folded, plural tolerated).
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache

from app.ats_engine.layout import Layout, fold
from app.config import DATA_DIR
from app.schemas import KeywordHit, Offer

_BEFORE = r"(?<![\w+#.\-])"
_AFTER = r"(?![\w+#]|['’]\w)"
_STOP = {"de", "des", "du", "la", "le", "les", "et", "en", "pour", "with", "and", "for", "the", "of", "a",
         "an", "in", "un", "une", "au", "aux", "par", "sur", "by", "on", "to",
         # generic role words say nothing about the domain
         "engineer", "ingenieur", "intern", "internship", "stage", "stagiaire", "student", "etudiant",
         "eleve", "junior", "trainee"}
# A few FR/EN equivalents so a French CV can match an English offer title.
_TRANSLATE = {"ia": "ai", "donnees": "data", "developpeur": "developer", "ingenieur": "engineer",
              "stagiaire": "intern", "agent": "agent", "conversationnel": "chatbot", "assistant": "agent",
              "vision": "vision", "detection": "detection", "maintenance": "maintenance",
              "predictive": "predictive", "analyste": "analyst", "systemes": "system", "systeme": "system",
              "embarque": "embedded", "embarques": "embedded", "commercial": "commercial", "vente": "commercial",
              "chute": "fall", "chutes": "fall", "apprentissage": "learning", "automatique": "machine"}


@lru_cache(maxsize=1)
def _reference() -> dict[str, list[str]]:
    raw = json.loads((DATA_DIR / "skills.json").read_text(encoding="utf-8"))
    out: dict[str, list[str]] = {}
    for item in raw:
        names = ([item["label"]] if item.get("match_label", True) else []) + item.get("aliases", [])
        out[item["label"].lower()] = [item["label"]] + names
    return out


def _pattern(term: str) -> re.Pattern[str]:
    """Literal pattern on folded text: words joined by flexible spaces, optional plural."""
    t = fold(term)
    case_sensitive = len(term) <= 3 and term.isupper()
    body = r"\s+".join(re.escape(p) for p in t.split())
    if t[-1:].isalpha() and len(t) > 3:
        body += r"(?:s|es)?"
    if case_sensitive:  # short acronyms (C, ML, SQL): match the original case only
        body = r"\s+".join(re.escape(p) for p in term.split())
    return re.compile(_BEFORE + body + _AFTER, 0 if case_sensitive else re.IGNORECASE)


def _terms(skill: str) -> list[str]:
    ref = _reference().get(skill.strip().lower())
    if ref is None:  # maybe given as an alias
        for names in _reference().values():
            if skill.strip().lower() in (n.lower() for n in names):
                ref = names
                break
    names = ref[1:] if ref else [skill]
    return list(dict.fromkeys(n for n in names if n))


def count_skill(text: str, skill: str) -> int:
    """Literal occurrences of a skill (label or alias) in ``text``.

    Overlapping matches of several aliases ("C" inside "langage C", "large language model"
    inside "large language models") count once.
    """
    base = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    folded = base.lower() if len(base.lower()) == len(base) else base
    spans: list[tuple[int, int]] = []
    for term in _terms(skill):
        target = base if (len(term) <= 3 and term.isupper()) else folded
        spans += [m.span() for m in _pattern(term).finditer(target)]
    taken: list[tuple[int, int]] = []
    for start, end in sorted(spans, key=lambda sp: (sp[0], -(sp[1] - sp[0]))):
        if not taken or start >= taken[-1][1]:
            taken.append((start, end))
    return len(taken)


def _stem(word: str) -> str:
    w = fold(word)
    w = _TRANSLATE.get(w, w)
    for suffix in ("s", "e"):
        if len(w) > 4 and w.endswith(suffix):
            w = w[: -len(suffix)]
    return _TRANSLATE.get(w, w)


def _words(text: str) -> set[str]:
    stems = {_stem(w) for w in re.findall(r"[\w'’]+", text) if fold(w) not in _STOP and len(w) >= 2}
    return stems - _STOP


@dataclass
class KeywordResult:
    hits: list[KeywordHit] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    nice_found: list[str] = field(default_factory=list)
    hard_share: float = 0.0
    evidence_share: float = 0.0
    title_share: float = 0.0
    edu_lang_share: float = 1.0
    edu_lang_missing: list[str] = field(default_factory=list)
    stuffed: list[str] = field(default_factory=list)
    skills_section_share: float = 0.0


_LEVELS = {
    "bac+5": ("master", "mastere", "msc", "bac+5", "bac + 5", "ingenieur", "engineering degree",
              "cycle ingenieur", "engineer"),
    "master": ("master", "mastere", "msc", "bac+5", "ingenieur", "engineering degree", "cycle ingenieur"),
    "bac+3": ("licence", "bachelor", "bac+3", "bsc", "ingenieur", "master", "engineering degree"),
    "licence": ("licence", "bachelor", "bac+3", "bsc", "master", "ingenieur"),
}
_LANGS = {"french": ("francais", "french"), "english": ("anglais", "english"), "arabic": ("arabe", "arabic"),
          "german": ("allemand", "german"), "spanish": ("espagnol", "spanish")}


def match_offer(layout: Layout, offer: Offer, weights: dict) -> KeywordResult:
    """Coverage, evidence, title relevance, education/languages and stuffing for one offer."""
    cfg = weights["offer_mode"]["keywords"]
    res = KeywordResult()
    text = layout.text
    context = "\n".join(layout.sections.get("experience", []) + layout.sections.get("projects", []))
    evidence_credit = 0.0
    for skill in offer.required_skills:
        n = count_skill(text, skill)
        if n:
            in_ctx = count_skill(context, skill) > 0
            res.hits.append(KeywordHit(skill=skill, count=n, in_context=in_ctx))
            evidence_credit += 1.0 if in_ctx else cfg["evidence_partial"]
        else:
            res.missing.append(skill)
    req = len(offer.required_skills)
    res.hard_share = len(res.hits) / req if req else 1.0
    res.evidence_share = evidence_credit / req if req else 1.0
    res.nice_found = [s for s in offer.nice_to_have_skills if count_skill(text, s)]

    # title relevance: offer title words in the profile, the top of the CV and project/experience titles
    title_words = _words(re.sub(r"[()]", " ", offer.title))
    where = "\n".join(layout.sections.get("profile", []) + layout.sections.get("top", [])
                      + layout.entries.get("projects", []) + layout.entries.get("experience", []))
    res.title_share = len(title_words & _words(where)) / len(title_words) if title_words else 1.0

    # education level and languages (full points when the offer does not ask)
    checks: list[bool] = []
    folded = fold(text)
    if offer.required_education_level:
        level = fold(offer.required_education_level).replace(" ", "")
        options = _LEVELS.get(level, (fold(offer.required_education_level),))
        ok = any(o in folded for o in options)
        checks.append(ok)
        if not ok:
            res.edu_lang_missing.append(offer.required_education_level)
    for lang in offer.required_languages:
        options = _LANGS.get(fold(lang), (fold(lang),))
        ok = any(re.search(rf"\b{re.escape(o)}\b", folded) for o in options)
        checks.append(ok)
        if not ok:
            res.edu_lang_missing.append(lang)
    res.edu_lang_share = sum(checks) / len(checks) if checks else 1.0
    stuffing(layout, res, weights["stuffing"]["max_repeats"])
    return res


def stuffing(layout: Layout, res: KeywordResult, max_repeats: int) -> None:
    """Skills repeated suspiciously often, and the weight of the skills section."""
    from app.skills import reference_labels

    res.stuffed = [label for label in reference_labels() if count_skill(layout.text, label) > max_repeats]
    skills_chars = sum(len(x) for x in layout.sections.get("skills", []))
    res.skills_section_share = skills_chars / max(1, len(layout.text))


def stuffing_penalty(res: KeywordResult, cfg: dict) -> float:
    pen = cfg["per_stuffed_skill"] * len(res.stuffed)
    if res.skills_section_share > cfg["skills_section_max_share"]:
        pen += cfg["skills_section_penalty"]
    return min(cfg["max_penalty"], pen)


def keyword_points(res: KeywordResult, kw: dict, block_max: float, n_required: int, stuff_cfg: dict) -> float:
    """Points of the keyword block, capped at its maximum, minus the stuffing penalty."""
    pts = (kw["hard_skills"] * res.hard_share + kw["evidence"] * res.evidence_share
           + kw["title_relevance"] * res.title_share + kw["education_languages"] * res.edu_lang_share)
    if res.nice_found and n_required:
        per = kw["hard_skills"] / n_required * kw["nice_to_have_weight"]
        pts += min(kw["nice_to_have_bonus_max"], per * len(res.nice_found))
    pts = min(block_max, pts) - stuffing_penalty(res, stuff_cfg)
    return max(0.0, pts)
