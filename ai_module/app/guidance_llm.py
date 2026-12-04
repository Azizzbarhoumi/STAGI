"""LLM phrasing for the skill gaps and the improvement plan, and the checks applied to it.

The LLM never changes a number. It writes:
* ``how_to_learn`` for each skill gap (topics and a small project idea, no course, platform,
  author or URL: a tip that names one is dropped);
* a rephrased ``action`` for each plan step (kept only if it adds no figure and no skill the
  code's action does not already contain);
* for bullet items, one example: a real CV bullet (``original``, checked as a substring of the
  CV text) and a rewrite (``suggested``) whose new figures are placeholders such as ``[N]%``.

Each call is cached. On a replay cache miss or an LLM failure the code-computed data is
returned without LLM text, with a note; nothing raises.
"""
from __future__ import annotations

import json
import re

from app.ats_engine.llm import normalize_quote, verified
from app.providers.base import LLMError, LLMProvider, call_structured
from app.providers.cache import CacheMissError
from app.schemas import BulletExample, PlanLLMOutput, SkillGapLLMOutput
from app.skills import match_skills

_LANG = {"fr": "French", "en": "English"}

_LEARN_SYSTEM = (
    "You advise a student who wants to learn skills required by internship offers. For EACH skill in "
    "the list, write how_to_learn: at most two sentences in {language}, giving (1) the topics or concepts "
    "to search for and practise, and (2) one small project idea that would demonstrate the skill on a CV, "
    "if possible building on the student's current skills. Do NOT name any course, platform, website, "
    "book, author, certification or URL. Plain text, no markdown. Answer with JSON only: "
    '{{"skills": [{{"skill": "<skill from the list>", "how_to_learn": "..."}}]}}'
)

_PLAN_SYSTEM = (
    "You help a student improve their CV for applicant tracking systems. You get the steps of a plan "
    "(computed by code) and the CV text. For EACH step:\n"
    "1. action: rephrase the step's action in {language}, addressed to the student, 1 or 2 short sentences, "
    "same meaning. Never state that the candidate has a skill, tool, experience or result the CV does not "
    "show: use conditional wording ('if you did X, say so'). Do not add figures or technologies that the "
    "action does not mention.\n"
    "2. example: ONLY for steps with \"bullet\": true. Pick ONE bullet of the CV that the step applies to "
    "and copy it EXACTLY as original (same words, same order). Write suggested: the same facts rewritten "
    "to satisfy the step, entirely in the language of the original bullet, placeholders included (a French "
    "bullet gets [N] utilisateurs, an English one [N] users). Every number or percentage that is not "
    "already in the original MUST be a placeholder in brackets, such as [N]%, [N] users, [X] h; never "
    "invent a figure. Do not add technologies the CV does not mention. If no bullet fits, example is null.\n"
    "Plain text, no markdown. Answer with one JSON object only, with one entry in steps per plan step, "
    "for example: "
    '{{"steps": [{{"item_id": "quantified", "action": "...", "example": {{"original": "...", "suggested": "..."}}}}, '
    '{{"item_id": "profile_link", "action": "...", "example": null}}]}}'
)

NOTES = {
    "fr": {
        "learn_cache_miss": "Conseils d'apprentissage absents du cache (AI_MODE=replay) : compétences et chiffres seuls.",
        "learn_llm_error": "Conseils d'apprentissage indisponibles (erreur LLM) : compétences et chiffres seuls.",
        "learn_dropped": "{n} conseil(s) d'apprentissage écarté(s) : ils citaient un cours, une plateforme ou un lien.",
        "plan_cache_miss": "Reformulation du plan absente du cache (AI_MODE=replay) : actions de la checklist, sans exemple.",
        "plan_llm_error": "Reformulation du plan indisponible (erreur LLM) : actions de la checklist, sans exemple.",
        "plan_dropped": "{n} exemple(s) écarté(s) : puce introuvable dans le CV, chiffre inventé ou compétence absente du CV.",
        "plan_language": "{n} exemple(s) omis : la réécriture n'était pas dans la langue de la puce d'origine.",
    },
    "en": {
        "learn_cache_miss": "Learning tips not in the cache (AI_MODE=replay): skills and numbers only.",
        "learn_llm_error": "Learning tips unavailable (LLM error): skills and numbers only.",
        "learn_dropped": "{n} learning tip(s) dropped: they named a course, a platform or a link.",
        "plan_cache_miss": "Plan wording not in the cache (AI_MODE=replay): checklist actions, no example.",
        "plan_llm_error": "Plan wording unavailable (LLM error): checklist actions, no example.",
        "plan_dropped": "{n} example(s) dropped: bullet not found in the CV, invented figure or skill the CV does not show.",
        "plan_language": "{n} example(s) omitted: the rewrite was not in the language of the original bullet.",
    },
}

# Learning resources the tips must not name (the brief: no course names, platforms, authors, URLs).
_PLATFORMS = re.compile(
    r"\b(coursera|udemy|edx|udacity|youtube|openclassrooms|datacamp|kaggle|freecodecamp|codecademy|"
    r"pluralsight|linkedin learning|khan academy|w3schools|mooc|fun-mooc|google cloud skills|aws skill builder|"
    r"microsoft learn|o'reilly|packt|manning|medium\.com|towards data science|stack overflow)\b", re.I)
_URL = re.compile(r"https?://|www\.|\b[\w-]+\.(?:com|org|io|fr|dev|ai|net|edu)\b", re.I)
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_BRACKETS = re.compile(r"\[[^\]]*\]")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")


def _two_sentences(text: str) -> str:
    return " ".join(_SENTENCE_END.split(" ".join(text.split()))[:2])


def names_a_resource(text: str) -> bool:
    return bool(_PLATFORMS.search(text) or _URL.search(text))


def invented_numbers(suggested: str, original: str) -> list[str]:
    """Figures written outside [brackets] in ``suggested`` that the original bullet does not contain."""
    real = set(_NUMBER.findall(original.replace(" ", "").replace(" ", "")))
    outside = _BRACKETS.sub(" ", suggested)
    return [n for n in _NUMBER.findall(outside.replace(" ", "").replace(" ", "")) if n not in real]


def _skills(text: str) -> set[str]:
    return set(match_skills(text))


def learning_tips(provider: LLMProvider, skills: list[str], cv_skills: list[str], lang: str,
                  notes: list[str]) -> dict[str, str]:
    """skill -> verified how_to_learn text (missing skills get nothing)."""
    if not skills:
        return {}
    user = (f"Skills to learn:\n{json.dumps(skills, ensure_ascii=False)}\n\n"
            f"Skills the student already has:\n{json.dumps(sorted(cv_skills), ensure_ascii=False)}")
    try:
        out = call_structured(provider, _LEARN_SYSTEM.format(language=_LANG[lang]), user, SkillGapLLMOutput)
    except CacheMissError:
        notes.append(NOTES[lang]["learn_cache_miss"])
        return {}
    except LLMError:
        notes.append(NOTES[lang]["learn_llm_error"])
        return {}
    wanted = {s.lower(): s for s in skills}
    tips, dropped = {}, 0
    for tip in out.skills:
        skill = wanted.get(tip.skill.strip().lower())
        text = _two_sentences(tip.how_to_learn)
        if not skill or not text or skill in tips:
            continue
        if names_a_resource(text):
            dropped += 1
            continue
        tips[skill] = text
    if dropped:
        notes.append(NOTES[lang]["learn_dropped"].format(n=dropped))
    return tips


def check_example(example: BulletExample | None, cv_text: str) -> BulletExample | None:
    """Keep an example only if the original is in the CV and the rewrite invents nothing."""
    if example is None:
        return None
    original, suggested = normalize_quote(example.original), normalize_quote(example.suggested)
    if not (15 <= len(original) <= 400) or not suggested or suggested == original:
        return None
    if not verified(original, cv_text):
        return None
    if invented_numbers(suggested, original):
        return None
    if _skills(suggested) - _skills(cv_text):
        return None
    return BulletExample(original=original, suggested=suggested)


# ---- language of a bullet (stopwords, enough to tell French from English) -----------------------
_FR_STOP = {"le", "la", "les", "l", "de", "des", "du", "d", "un", "une", "et", "en", "à", "au", "aux", "pour",
            "avec", "sur", "dans", "par", "est", "sont", "qui", "que", "ou", "plus", "son", "sa", "ses", "leur",
            "leurs", "ce", "cette", "ces", "été", "entre", "lors", "grâce", "chez", "pendant", "environ", "près",
            "nombre", "temps", "réduit", "gagné", "utilisateurs", "heures", "jours", "mois", "fois", "données"}
_EN_STOP = {"the", "a", "an", "and", "of", "to", "in", "for", "with", "on", "by", "is", "are", "was", "were",
            "from", "at", "as", "that", "this", "into", "over", "about", "per", "than", "its", "their", "using",
            "which", "number", "time", "reduced", "saved", "users", "hours", "days", "months", "times", "data",
            "processed", "achieving", "improving", "increasing", "resulting"}
_WORDS = re.compile(r"[^\W\d_]+", re.UNICODE)


def detect_lang(text: str) -> str | None:
    """'fr', 'en', or None when the text has too few clues (or as many of each)."""
    words = [w.lower() for w in _WORDS.findall(text)]
    fr = sum(w in _FR_STOP for w in words)
    en = sum(w in _EN_STOP for w in words)
    return "fr" if fr > en else "en" if en > fr else None


def same_language(original: str, suggested: str) -> bool:
    """The rewrite, and the words it adds (placeholders included), are in the original's language."""
    lang = detect_lang(original)
    if lang is None:
        return True
    added = set(w.lower() for w in _WORDS.findall(suggested)) - set(w.lower() for w in _WORDS.findall(original))
    return detect_lang(suggested) in (lang, None) and detect_lang(" ".join(sorted(added))) in (lang, None)


def check_action(action: str, code_action: str) -> bool:
    """A rephrased action may not add a figure or a skill that the code's action does not have."""
    if not action.strip():
        return False
    if set(_NUMBER.findall(action)) - set(_NUMBER.findall(code_action)):
        return False
    return not (_skills(action) - _skills(code_action))


def phrase_plan(provider: LLMProvider, steps: list[dict], cv_text: str, bullet_items: set[str], lang: str,
                notes: list[str]) -> dict[str, tuple[str | None, BulletExample | None]]:
    """item_id -> (verified action or None, verified example or None)."""
    if not steps:
        return {}
    payload = [{"item_id": s["item_id"], "label": s["label"], "action": s["action"], "evidence": s["evidence"],
                "bullet": s["item_id"] in bullet_items} for s in steps]
    user = (f"Plan steps:\n{json.dumps(payload, ensure_ascii=False)}\n\nCV text:\n<<<\n{cv_text[:9000]}\n>>>")
    try:
        out = call_structured(provider, _PLAN_SYSTEM.format(language=_LANG[lang]), user, PlanLLMOutput)
    except CacheMissError:
        notes.append(NOTES[lang]["plan_cache_miss"])
        return {}
    except LLMError:
        notes.append(NOTES[lang]["plan_llm_error"])
        return {}
    code_action = {s["item_id"]: s["action"] for s in steps}
    result, dropped, wrong_lang = {}, 0, []
    for st in out.steps:
        if st.item_id not in code_action or st.item_id in result:
            continue
        action = " ".join(st.action.split())
        action = action if check_action(action, code_action[st.item_id]) else None
        example = None
        if st.item_id in bullet_items and st.example is not None:
            example = check_example(st.example, cv_text)
            if example is None:
                dropped += 1
            elif not same_language(example.original, example.suggested):
                wrong_lang.append(st.item_id)
                example = None
        result[st.item_id] = (action, example)
    if wrong_lang:  # one retry for the examples written in the wrong language
        fixed = _retry_language(provider, _PLAN_SYSTEM.format(language=_LANG[lang]), user, wrong_lang, cv_text)
        for item_id in wrong_lang:
            if item_id in fixed:
                result[item_id] = (result[item_id][0], fixed[item_id])
        if len(fixed) < len(wrong_lang):
            notes.append(NOTES[lang]["plan_language"].format(n=len(wrong_lang) - len(fixed)))
    if dropped:
        notes.append(NOTES[lang]["plan_dropped"].format(n=dropped))
    return result


def _retry_language(provider: LLMProvider, system: str, user: str, item_ids: list[str],
                    cv_text: str) -> dict[str, BulletExample]:
    """Ask once more for the examples of ``item_ids``; keep those that now pass every check."""
    retry = (user + "\n\nCorrection: the example of step(s) " + ", ".join(item_ids) + " was not written in the "
             "language of its original bullet. Rewrite those examples so that suggested is entirely in the language "
             "of the original bullet, placeholders included (French: [N] utilisateurs, [N] % de temps gagné; "
             "English: [N] users, [N]% time saved). Return the whole JSON again.")
    try:
        out = call_structured(provider, system, retry, PlanLLMOutput)
    except (CacheMissError, LLMError):
        return {}
    fixed = {}
    for st in out.steps:
        if st.item_id in item_ids and st.item_id not in fixed and st.example is not None:
            ex = check_example(st.example, cv_text)
            if ex is not None and same_language(ex.original, ex.suggested):
                fixed[st.item_id] = ex
    return fixed
