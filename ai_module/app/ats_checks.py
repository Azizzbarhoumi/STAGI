"""Deterministic ATS checks on the extracted CV text.

These facts are measured by code, not judged by the LLM, so the score cannot be generous
about them. Each check yields a cap on one rubric criterion; the final criterion score is
min(LLM score, cap). The facts are also given to the LLM as context.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.skills import match_skills

# Standard section headings (lower-case, accents kept). "Parcours", "Outils", "Divers",
# "A propos de moi", "Ce que j'ai fait" are deliberately NOT standard.
_HEADINGS: dict[str, tuple[str, ...]] = {
    "summary": ("profil", "profile", "summary", "résumé", "profil professionnel",
                "professional summary", "objectif", "objective"),
    "education": ("formation", "formations", "education", "études", "parcours académique",
                  "academic background"),
    "experience": ("expérience", "expériences", "expérience professionnelle",
                   "expériences professionnelles", "experience", "work experience",
                   "professional experience", "stages", "internships"),
    "projects": ("projets", "projects", "projets académiques", "academic projects",
                 "projets personnels", "personal projects"),
    "skills": ("compétences", "compétences techniques", "skills", "technical skills"),
    "languages": ("langues", "languages"),
}
_BULLET = re.compile(r"^[•●▪◦\-–*]\s+")
_YEAR = re.compile(r"\b(19|20)\d{2}\b")
_PHONE = re.compile(r"(\+\d{1,3}[\s.]?)?(\d[\s.]?){8,}")
_LINK = re.compile(r"linkedin\.com|github\.com|gitlab\.com|\blinkedin\b|\bgithub\b", re.I)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_FILLER = re.compile(
    r"\b(motivée?|dynamique|passionnée?|sérieux|sérieuse|polyvalente?|rigoureuse?|"
    r"différentes tâches|divers(es)?|team player|hard[- ]?working|motivated|passionate|"
    r"dynamic|various tasks)\b",
    re.I,
)
_VAGUE_VERB = re.compile(r"^(participation|aide|travail|helped|worked on|participated|assisted)\b", re.I)


@dataclass
class ATSFacts:
    """Measured facts about the CV and the caps they imply."""

    has_email: bool
    has_phone: bool
    has_link: bool
    sections: list[str]
    bullets: int
    quantified_bullets: int
    vague_bullets: int
    fillers: list[str]
    known_skills: int
    words: int
    caps: dict[str, int] = field(default_factory=dict)
    reasons: dict[str, list[str]] = field(default_factory=dict)

    def as_prompt(self) -> str:
        """Short factual summary handed to the LLM."""
        return (
            f"- email: {self.has_email}, phone: {self.has_phone}, LinkedIn/GitHub link: {self.has_link}\n"
            f"- standard sections found: {', '.join(self.sections) or 'none'} (of summary, education, "
            "experience, projects, skills, languages)\n"
            f"- bullet points: {self.bullets}, with a quantified result: {self.quantified_bullets}, "
            f"starting with a vague verb: {self.vague_bullets}\n"
            f"- filler words: {', '.join(self.fillers) or 'none'}\n"
            f"- recognised technical skills: {self.known_skills}; total words: {self.words}"
        )


def _bullets(text: str) -> list[str]:
    """Bullet points, with wrapped continuation lines joined back."""
    items: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        if _BULLET.match(line):
            items.append(_BULLET.sub("", line))
        elif items and line and line[0].islower():
            items[-1] += " " + line
    return items


def _quantified(bullet: str) -> bool:
    """True if the bullet contains a number that is not just a year."""
    return bool(re.search(r"\d", _YEAR.sub("", bullet)))


def measure(text: str) -> ATSFacts:
    """Measure the facts and compute one cap (0-20) per criterion."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    heads = {ln.lower().rstrip(" :") for ln in lines if len(ln) <= 40}
    sections = [name for name, variants in _HEADINGS.items() if heads & set(variants)]
    bullets = _bullets(text)
    quantified = sum(_quantified(b) for b in bullets)
    vague = sum(bool(_VAGUE_VERB.match(b)) for b in bullets)
    fillers = sorted({m.group(0).lower() for m in _FILLER.finditer(text)})
    facts = ATSFacts(
        has_email=bool(_EMAIL.search(text)),
        has_phone=bool(_PHONE.search(_EMAIL.sub("", text))),
        has_link=bool(_LINK.search(text)),
        sections=sections,
        bullets=len(bullets),
        quantified_bullets=quantified,
        vague_bullets=vague,
        fillers=fillers,
        known_skills=len(match_skills(text)),
        words=len(re.findall(r"\w+", text)),
    )
    _apply_caps(facts)
    return facts


def _cap(facts: ATSFacts, criterion: str, value: int, reason: str) -> None:
    value = max(3, min(20, value))  # floor: a cap never zeroes a criterion on its own
    if value < facts.caps.get(criterion, 20):
        facts.caps[criterion] = value
    facts.reasons.setdefault(criterion, []).append(reason)


def _apply_caps(f: ATSFacts) -> None:
    # structure: share of the 6 standard sections that are present
    missing = 6 - len(f.sections)
    if missing:
        _cap(f, "structure", 20 - 3 * missing, f"missing_sections:{missing}")
    # impact: share of bullets with a measurable result, minus vague verbs
    if f.bullets == 0:
        _cap(f, "impact", 3, "no_bullets")
    else:
        ratio = f.quantified_bullets / f.bullets
        _cap(f, "impact", round(2 + 16 * ratio) - 2 * f.vague_bullets, f"quantified:{f.quantified_bullets}/{f.bullets}")
    # clarte: filler words and vague bullets
    if f.fillers or f.vague_bullets:
        _cap(f, "clarte", 16 - 2 * len(f.fillers) - f.vague_bullets, "fillers_or_vague")
    # mots_cles: number of recognised technical skills
    if f.known_skills < 9:
        _cap(f, "mots_cles", 6 if f.known_skills < 3 else 11 if f.known_skills < 6 else 15,
             f"known_skills:{f.known_skills}")
    # completude: contact details and depth of content
    penalty = (0 if f.has_email else 5) + (0 if f.has_phone else 3) + (0 if f.has_link else 3)
    penalty += 0 if f.words >= 450 else 3 if f.words >= 300 else 6
    if penalty:
        _cap(f, "completude", 20 - penalty, "contact_or_length")


_MESSAGES = {
    "fr": {
        "missing_sections": "Sections standard absentes ou mal nommées : {n} sur 6",
        "no_bullets": "Aucune puce : les réalisations ne sont pas listées",
        "quantified": "Puces avec un résultat chiffré : {q}",
        "fillers_or_vague": "Formulations vagues ou mots creux détectés",
        "known_skills": "Peu de mots-clés techniques reconnus ({n})",
        "contact_or_length": "Coordonnées incomplètes (téléphone, LinkedIn/GitHub) ou CV trop court",
    },
    "en": {
        "missing_sections": "Standard sections missing or non-standard: {n} of 6",
        "no_bullets": "No bullet points: achievements are not listed",
        "quantified": "Bullets with a quantified result: {q}",
        "fillers_or_vague": "Vague wording or filler words detected",
        "known_skills": "Few recognised technical keywords ({n})",
        "contact_or_length": "Incomplete contact details (phone, LinkedIn/GitHub) or CV too short",
    },
}


def describe_caps(facts: ATSFacts, applied: dict[str, int], lang: str) -> list[str]:
    """Human-readable lines for the caps that actually lowered a criterion."""
    out = []
    for criterion, cap in applied.items():
        for reason in facts.reasons.get(criterion, []):
            key, _, arg = reason.partition(":")
            msg = _MESSAGES[lang][key].format(n=arg, q=arg)
            out.append(f"{criterion} ≤ {cap}/20 : {msg}" if lang == "fr" else f"{criterion} ≤ {cap}/20: {msg}")
    return out
