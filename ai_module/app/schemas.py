"""All Pydantic models of the AI module (API payloads and LLM outputs)."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Lang = Literal["fr", "en"]


class ExtractedCV(BaseModel):
    """Result of PDF text extraction."""

    text: str
    n_pages: int
    format_valid: bool
    reason_if_invalid: str | None = None
    # "unreadable" / "encrypted": the file cannot be used at all (API 422).
    # "no_text": the PDF opens but has (almost) no text layer, e.g. a scan: the ATS
    # analysis still runs and reports it.
    error_kind: Literal["unreadable", "encrypted", "no_text"] | None = None


class Offer(BaseModel):
    """An internship offer."""

    id: int
    title: str
    description: str
    duration_months: int = Field(ge=0)
    city: str
    required_skills: list[str] = Field(default_factory=list)
    nice_to_have_skills: list[str] = Field(default_factory=list)
    required_education_level: str | None = None
    required_languages: list[str] = Field(default_factory=list)


class Issue(BaseModel):
    """One problem an ATS parser would have with the CV."""

    severity: Literal["critical", "warning", "info"]
    category: str  # layout, tables, graphics, header_footer, headings, dates, contact, symbols, length, text_layer
    message: str
    fix: str
    penalty: float = 0.0  # points lost in the parsing block


class KeywordHit(BaseModel):
    """A skill of the offer found literally in the CV."""

    skill: str
    count: int
    in_context: bool  # appears in a project or experience section


class ParsedView(BaseModel):
    """What a simulated ATS parser understood from the file."""

    name: str | None = None
    email: str | None = None
    phone: str | None = None
    sections_found: list[str] = Field(default_factory=list)
    education_entries: list[str] = Field(default_factory=list)
    experience_count: int = 0
    project_count: int = 0
    skills: list[str] = Field(default_factory=list)
    pages: int = 0
    columns: int = 1
    text_chars: int = 0


class ATSReport(BaseModel):
    """Simulated ATS report: parsing + keyword match (offer mode) or general quality."""

    score_ats: int = Field(ge=0, le=100)
    mode: Literal["offer", "generic"]
    subscores: dict[str, float]
    max_points: dict[str, float]
    parsing_issues: list[Issue]
    keyword_hits: list[KeywordHit] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    near_misses: list[str] = Field(default_factory=list)
    ats_view: ParsedView
    points_forts: list[str]
    suggestions: list[str]
    notes: list[str] = Field(default_factory=list)  # e.g. LLM step skipped in replay mode
    date_analyse: datetime


class NearMiss(BaseModel):
    skill: str
    evidence: str = ""


class NearMissLLMOutput(BaseModel):
    """Skills the CV expresses in other words (LLM, not counted in the score)."""

    near_misses: list[NearMiss] = Field(default_factory=list)


class ContentJudgment(BaseModel):
    """Optional LLM judgment of the bullets' content quality."""

    clarity: int = Field(ge=0, le=10)
    impact: int = Field(ge=0, le=10)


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
class CVAnalysisResponse(BaseModel):  # noqa: D101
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
    ats_weights_hash: str
