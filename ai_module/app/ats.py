"""ATS analysis of a CV on its own (no offer): one structured LLM call."""
from __future__ import annotations

from datetime import date

from app.providers.base import LLMProvider, call_structured
from app.schemas import ATSLLMOutput, ATSReport

_LANG_NAME = {"fr": "French", "en": "English"}

_SYSTEM = """You are an expert recruiter who evaluates how well a CV will be read by an
Applicant Tracking System (ATS) and by a recruiter skimming it.

An ATS-friendly CV has:
- clear sections with standard headings (Summary/Profil, Education/Formation,
  Experience/Expérience, Projects/Projets, Skills/Compétences, Languages/Langues);
- contact details at the top;
- bullet points that start with action verbs and show measurable results (numbers, %, scale);
- no tables, columns, images or icons hiding text;
- consistent, complete dates (month and year, same format everywhere);
- relevant technical keywords for the targeted role, spelled in their standard form.

Score from 0 to 100 as the sum of five criteria, 20 points each:
1. structure (standard sections and headings, logical order);
2. clarity (concise, readable, consistent dates and formatting);
3. keywords (precise, standard technical keywords for the targeted profile);
4. impact (action verbs and quantified results rather than vague duties);
5. completeness (contact, education, experience or projects, skills, languages).

Rules:
- Use ONLY information present in the CV text. Never invent experience, skills or facts.
- points_forts: 2 to 4 concrete strengths of this CV.
- competences_manquantes: 0 to 5 skills or keywords that are expected for the profile the CV
  targets but are absent or not evidenced (do not list skills the CV already shows).
- suggestions: at most 5 specific, actionable changes that reference parts of this CV
  (e.g. "Add a result to the bullet about <named project>: accuracy, users or time saved"),
  not generic advice.
- Write every text field in {language}.
- Answer with a single JSON object, nothing else:
  {{"score_ats": <int 0-100>, "points_forts": [..], "competences_manquantes": [..], "suggestions": [..]}}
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
    user = f"CV text (extracted from PDF):\n<<<\n{text[:12000]}\n>>>"
    out = call_structured(provider, system, user, ATSLLMOutput)
    return ATSReport(**out.model_dump(), date_analyse=date.today())
