"""All Pydantic models of the AI module (API payloads and LLM outputs)."""
from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator

Lang = Literal["fr", "en"]


class ExtractedCV(BaseModel):
    """Result of PDF text extraction."""

    text: str
    n_pages: int
    format_valid: bool
    reason_if_invalid: str | None = None


class Offer(BaseModel):
    """An internship offer."""

    id: int
    title: str
    description: str
    duration_months: int = Field(ge=0)
    city: str
    required_skills: list[str] = Field(default_factory=list)


class ATSLLMOutput(BaseModel):
    """What the LLM must return for the ATS analysis (the date is added by code)."""

    score_ats: int = Field(ge=0, le=100)
    points_forts: list[str]
    competences_manquantes: list[str]
    suggestions: list[str] = Field(min_length=1)

    @field_validator("suggestions")
    @classmethod
    def _at_most_five(cls, v: list[str]) -> list[str]:
        return [s for s in v if s.strip()][:5]


class ATSReport(ATSLLMOutput):
    """ATS analysis of a CV on its own."""

    date_analyse: date


class SkillEvidence(BaseModel):
    """One skill proposed by the LLM, with the CV excerpt that proves it."""

    label: str
    evidence: str = ""


class SkillsLLMOutput(BaseModel):
    """LLM output of the second skill-detection pass."""

    skills: list[SkillEvidence] = Field(default_factory=list)


class TextLLMOutput(BaseModel):
    """LLM output for the short explanations."""

    text: str = Field(min_length=1)


class MatchResult(BaseModel):
    """Match between one CV and one offer."""

    offer_id: int
    score: float = Field(ge=0, le=100)
    s_sem: float = Field(ge=0, le=1)
    c_comp: float = Field(ge=0, le=1)
    matching_skills: list[str]
    missing_skills: list[str]


# ---- API payloads -----------------------------------------------------------
class CVAnalysisResponse(BaseModel):
    text: str
    skills: list[str]
    analysis: ATSReport


class MatchRequest(BaseModel):
    cv_text: str
    cv_skills: list[str]
    offer: Offer


class RecommendRequest(BaseModel):
    cv_text: str
    cv_skills: list[str]
    offers: list[Offer]


class ExplainRequest(BaseModel):
    match: MatchResult
    cv_text: str
    offer: Offer
    audience: Literal["company", "student"]
    lang: Lang = "fr"


class ExplainResponse(BaseModel):
    text: str


class HealthResponse(BaseModel):
    mode: str
    chat_provider: str
    chat_model: str
    embed_model: str
    api_key_set: bool
    cache_entries: int
