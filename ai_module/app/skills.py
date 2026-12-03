"""Skill detection: deterministic alias matching, then one LLM pass for the misses."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache

from app.config import DATA_DIR
from app.providers.base import LLMProvider, call_structured
from app.schemas import SkillsLLMOutput

# A skill token must not be glued to letters/digits or to the symbols that build other
# skill names: "C" must not match inside "Docker", "C++", "C#", "Objective-C" or "C'est".
_BEFORE = r"(?<![\w+#.\-])"
_AFTER = r"(?![\w+#]|['’]\w)"


@dataclass(frozen=True)
class Skill:
    label: str
    patterns: tuple[re.Pattern[str], ...]


def _compile(alias: str, force_case: bool) -> re.Pattern[str]:
    # Short upper-case acronyms (C, ML, SQL, PIC...) are matched case-sensitively.
    case_sensitive = force_case or (len(alias) <= 3 and alias.isupper())
    body = r"\s+".join(re.escape(part) for part in alias.split())
    return re.compile(_BEFORE + body + _AFTER, 0 if case_sensitive else re.IGNORECASE)


@lru_cache(maxsize=1)
def load_skills() -> tuple[Skill, ...]:
    """Load ``data/skills.json`` and compile one regex per label/alias."""
    raw = json.loads((DATA_DIR / "skills.json").read_text(encoding="utf-8"))
    skills = []
    for item in raw:
        names = ([item["label"]] if item.get("match_label", True) else []) + item.get("aliases", [])
        force = bool(item.get("case_sensitive", False))
        skills.append(Skill(item["label"], tuple(_compile(n, force) for n in names)))
    return tuple(skills)


def reference_labels() -> list[str]:
    """Canonical labels, in reference order."""
    return [s.label for s in load_skills()]


def normalize_label(name: str) -> str | None:
    """Map any label or alias (case-insensitive) to its canonical label, else None."""
    key = name.strip().lower()
    raw = json.loads((DATA_DIR / "skills.json").read_text(encoding="utf-8"))
    for item in raw:
        if key == item["label"].lower() or key in (a.lower() for a in item.get("aliases", [])):
            return item["label"]
    return None


def match_skills(text: str) -> list[str]:
    """Deterministic first pass: word-boundary matching of labels and aliases."""
    return [s.label for s in load_skills() if any(p.search(text) for p in s.patterns)]


_SYSTEM = (
    "You extract technical skills from a CV. You receive the CV text and a closed list of "
    "candidate skill labels that a keyword search did NOT find. Return a label only if the CV "
    "names that skill explicitly, possibly with a different spelling, abbreviation, translation "
    "or a specific tool of that category (for example 'YOLO' does not prove TensorFlow, but "
    "'convolutional neural network' proves Deep learning). Do not infer skills from related "
    "tools, from the hardware used or from the field of study. Be conservative: when the excerpt "
    "does not name the skill itself or a product that unambiguously belongs to it, leave the "
    "label out. For each label, copy the exact CV excerpt (3 to 12 words) "
    "that proves it. Never return a label that is not in the list. "
    'Answer with JSON only: {"skills": [{"label": "<label from the list>", '
    '"evidence": "<exact excerpt from the CV>"}]} (an empty list if none).'
)

_WS = re.compile(r"\s+")


def _squash(text: str) -> str:
    return _WS.sub(" ", text).strip().lower()


def extract_skills(text: str, provider: LLMProvider | None = None) -> list[str]:
    """Return normalized skill labels from ``skills.json`` found in ``text``.

    Pass 1 is regex matching on labels and aliases. Pass 2 is one LLM call restricted to the
    labels pass 1 missed; anything outside the reference list is rejected, and so is any
    label whose evidence excerpt does not appear in the CV text (anti-hallucination check).
    """
    found = match_skills(text)
    remaining = [label for label in reference_labels() if label not in found]
    if not remaining or not text.strip():
        return found
    if provider is None:
        from app.providers import get_provider

        provider = get_provider()
    user = (
        f"Candidate labels (choose only among these):\n{json.dumps(remaining, ensure_ascii=False)}\n\n"
        f"CV text:\n<<<\n{text[:12000]}\n>>>"
    )
    extra = call_structured(provider, _SYSTEM, user, SkillsLLMOutput).skills
    allowed = set(remaining)
    haystack = _squash(text)
    for item in extra:
        label = normalize_label(item.label)
        evidence = _squash(item.evidence)
        if label in allowed and label not in found and evidence and evidence in haystack:
            found.append(label)
    order = {label: i for i, label in enumerate(reference_labels())}
    return sorted(found, key=order.__getitem__)
