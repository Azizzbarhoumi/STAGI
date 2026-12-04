"""Block B (code part): content quality of the experience and project bullets."""
from __future__ import annotations

import re

from app.ats_engine.layout import Layout, fold
from app.skills import match_skills

_YEAR = re.compile(r"^(19|20)\d{2}$")
# A standalone figure: not glued to letters or digits on either side (so not VGG16, Qwen2.5-7B,
# MP3, 2nd, F1) and not followed by "-word" (3-fold, 5-layer). Thousands may be spaced: 3 000.
_NUMBER = re.compile(r"(?<![\w.,\-/])(\d{1,3}(?:[   ]\d{3})+|\d+(?:[.,]\d+)?)(?![\w]|-[A-Za-z]|[.,]\d)")


_NOT_WORK = ("skills", "languages", "profile", "education", "top", "certifications", "interests", "contact")


def context_bullets(lay: Layout) -> list[str]:
    """Bullets of the experience and project sections. When the CV has no recognised
    Experience/Projects heading, the bullets of unrecognised sections stand in for them."""
    found = [b for s, b in lay.bullets if s in ("experience", "projects")]
    return found or [b for s, b in lay.bullets if s not in _NOT_WORK]


def first_word(bullet: str) -> str:
    words = re.findall(r"[\w'’-]+", bullet)
    return fold(words[0]) if words else ""


def is_action(bullet: str, verbs: set[str]) -> bool:
    return first_word(bullet) in verbs


def numbers(bullet: str) -> list[str]:
    """Standalone figures of a bullet that are not years."""
    return [m.group(1) for m in _NUMBER.finditer(bullet) if not _YEAR.match(m.group(1))]


def is_quantified(bullet: str) -> bool:
    return bool(numbers(bullet))


def names_tech(bullet: str) -> bool:
    return bool(match_skills(bullet))


def word_count(bullet: str) -> int:
    return len(bullet.split())
