"""ATS analysis of a CV on its own (no offer): one structured LLM call.

The model scores five criteria (0-20 each) against explicit anchors. Facts that code can
measure (contact details, standard headings, quantified bullets, filler words, keywords,
length; see ats_checks.py) cap each criterion, so the score cannot be generous about them.
The code adds the capped criteria up into score_ats.
"""
from __future__ import annotations

from datetime import date

from app.ats_checks import describe_caps, measure
from app.providers.base import LLMProvider, call_structured
from app.schemas import ATSCriteria, ATSLLMOutput, ATSReport

_LANG_NAME = {"fr": "French", "en": "English"}

_SYSTEM = """You are a strict recruiter who evaluates how well a CV will be parsed by an
Applicant Tracking System (ATS) and how convincing it is for a recruiter who skims it.

An ATS-friendly CV has:
- clear sections with standard headings (Summary/Profil, Education/Formation,
  Experience/Expérience, Projects/Projets, Skills/Compétences, Languages/Langues);
- full contact details at the top (email, phone, city, LinkedIn or GitHub);
- bullet points that start with an action verb and show a measurable result
  (a number, %, duration, volume, users, accuracy...);
- no tables, columns, images or icons hiding text;
- consistent, complete dates (month and year, the same format everywhere);
- relevant technical keywords for the targeted role, in their standard spelling.

Score each criterion from 0 to 20 with these anchors. Pick the LOWER band when in doubt.

structure  18-20 every standard section present with a standard heading, logical order
           12-15 one section missing or one non-standard heading
            6-11 several non-standard headings ("Ce que j'ai fait", "Divers", "Outils") or
                 experience and projects mixed together
            0-5  no recognisable sections
clarte     18-20 concise bullets, every date has month and year in one format
           12-15 a few long sentences or one date format inconsistency
            6-11 vague or generic wording ("motivé", "dynamique", "différentes tâches"),
                 several incomplete or inconsistent dates ("Summer 2024", "2021-2024", "...")
            0-5  hard to read
mots_cles  18-20 many precise, standard keywords for the target role, each backed by use
           12-15 relevant keywords but listed without context, or few of them
            6-11 few relevant keywords, or generic tools (Word) mixed with technical ones
            0-5  almost no technical keyword
impact     18-20 most experience/project bullets contain a quantified result
           12-15 about half of the bullets are quantified
            6-11 one or two numbers in the whole CV, most bullets describe duties
            0-5  no quantified result; vague verbs ("participation", "aide", "travail sur")
completude 18-20 contact with phone + LinkedIn/GitHub, education with dates, experience or
                 internship, projects, skills, languages with levels
           12-15 one of these missing (for example no phone, no links, languages without level)
            6-11 two or three missing
            0-5  most missing

Calibration: be as strict as a real ATS checker. Typical student CVs total 35 to 60, a
strong student CV 65 to 75. 80 or more is exceptional: several experiences, nearly every
bullet quantified, full contact with links, 400+ words of relevant content.
The "Measured facts" given with the CV were computed by code: they are true, rely on them.

Rules:
- Use ONLY information present in the CV text. Never invent experience, skills or facts.
- points_forts: 2 to 4 concrete strengths of this CV.
- competences_manquantes: 0 to 5 skills or keywords that are expected for the profile the CV
  targets but are absent or not evidenced (do not list skills the CV already shows).
- suggestions: at most 5 specific, actionable changes that name the section or bullet of this
  CV they apply to, ordered by impact on the score. No generic advice. Judge headings in
  the CV's own language and never ask to translate the CV. Never suggest writing a skill or
  result the CV does not show; missing skills belong in competences_manquantes.
- Write every text field in {language}.
- Answer with a single JSON object, nothing else:
  {{"criteres": {{"structure": <0-20>, "clarte": <0-20>, "mots_cles": <0-20>, "impact": <0-20>,
  "completude": <0-20>}}, "points_forts": [..], "competences_manquantes": [..], "suggestions": [..]}}
"""


def analyse_cv(text: str, lang: str = "fr", provider: LLMProvider | None = None) -> ATSReport:
    """Score the CV for ATS-friendliness and return strengths, gaps and suggestions.

    Raises:
        LLMOutputError: if the model returns invalid JSON twice.
    """
    if lang not in _LANG_NAME:
        raise ValueError("lang must be 'fr' or 'en'")
    if provider is None:
        from app.providers import get_provider

        provider = get_provider()
    system = _SYSTEM.format(language=_LANG_NAME[lang])
    facts = measure(text)
    user = (
        f"Measured facts:\n{facts.as_prompt()}\n\n"
        f"CV text (extracted from PDF):\n<<<\n{text[:12000]}\n>>>"
    )
    out = call_structured(provider, system, user, ATSLLMOutput)
    scores = out.criteres.model_dump()
    applied = {k: facts.caps[k] for k, v in scores.items() if k in facts.caps and facts.caps[k] < v}
    criteres = ATSCriteria(**(scores | applied))
    return ATSReport(
        score_ats=criteres.total(),
        criteres=criteres,
        controles=describe_caps(facts, applied, lang),
        date_analyse=date.today(),
        **out.model_dump(exclude={"criteres"}),
    )
