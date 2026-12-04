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


class ChecklistItem(BaseModel):
    """One yes/no check of the ATS checklist (or a ratio banded in code)."""

    block: Literal["parsing", "content", "skills"]
    id: str
    label: str
    earned: float
    max: float
    how_checked: Literal["code", "llm+quote"]
    evidence: str | None = None  # measured value or verified CV quote
    fix: str | None = None       # only when earned < max


class LayoutMultiplier(BaseModel):
    """A layout problem that makes the reading unreliable: blocks B and C are multiplied."""

    id: Literal["multi_column", "content_table"]
    factor: float
    blocks: list[str]
    evidence: str


class ATSCriteria(BaseModel):
    """Legacy 0-20 view of the checklist (kept for existing API consumers).

    Each criterion is 20 x (points earned / points available) over a fixed group of checklist
    items, so their sum is not exactly ``score_ats``.
    """

    structure: int = Field(ge=0, le=20)
    clarte: int = Field(ge=0, le=20)
    mots_cles: int = Field(ge=0, le=20)
    impact: int = Field(ge=0, le=20)
    completude: int = Field(ge=0, le=20)


class ATSReport(BaseModel):
    """Evidence-based ATS checklist: every point is earned by a check reported in ``items``."""

    score_ats: int = Field(ge=0, le=100)
    label: Literal["poor", "needs_work", "good", "strong"]
    mode: Literal["offer", "generic"]
    blocks: dict[str, dict[str, float]]  # {"parsing": {"earned", "max", "items_sum"}, ...}
    items: list[ChecklistItem]
    multipliers: list[LayoutMultiplier] = Field(default_factory=list)  # applied to blocks B and C
    issues: list[Issue]
    near_misses: list[str] = Field(default_factory=list)
    points_forts: list[str]
    suggestions: list[str]
    notes: list[str] = Field(default_factory=list)  # e.g. LLM step skipped in replay mode
    date_analyse: datetime
    # kept for existing consumers
    criteres: ATSCriteria
    subscores: dict[str, float]
    max_points: dict[str, float]
    parsing_issues: list[Issue]  # same list as ``issues``
    keyword_hits: list[KeywordHit] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    ats_view: ParsedView


class NearMiss(BaseModel):
    skill: str
    evidence: str = ""


class NearMissLLMOutput(BaseModel):
    """Skills the CV expresses in other words (LLM, not counted in the score)."""

    near_misses: list[NearMiss] = Field(default_factory=list)


class QuotedCheck(BaseModel):
    ok: bool = False
    quote: str = ""


class ProjectCheck(BaseModel):
    name: str = ""
    goal: QuotedCheck = Field(default_factory=QuotedCheck)
    technologies: QuotedCheck = Field(default_factory=QuotedCheck)
    result_or_role: QuotedCheck = Field(default_factory=QuotedCheck)


class SpellingError(BaseModel):
    quote: str
    correction: str = ""


class ChecklistLLMOutput(BaseModel):
    """Reading-comprehension checks; every true answer must come with an exact CV quote."""

    projects: list[ProjectCheck] = Field(default_factory=list)
    profile_target: QuotedCheck = Field(default_factory=QuotedCheck)
    spelling_errors: list[SpellingError] = Field(default_factory=list)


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


# ---- Skill gaps and CV improvement plan ---------------------------------------
class SkillGap(BaseModel):
    """A required skill the CV lacks in its best offers. Numbers computed in code."""

    skill: str
    priority: int = Field(ge=1)          # 1 = learn first
    offers_affected: int = Field(ge=1)   # how many of the considered offers require it
    offer_ids: list[int]
    score_gain: float                    # average match-score increase over those offers
    how_to_learn: str | None = None      # LLM phrasing (None if unavailable)


class SkillGapReport(BaseModel):
    offers_considered: list[int]         # the top_n offers by match score
    gaps: list[SkillGap]                 # at most 8, by priority
    notes: list[str] = Field(default_factory=list)


class BulletExample(BaseModel):
    original: str                        # a real bullet of the CV (verified substring)
    suggested: str                       # figures only as placeholders such as [N]%


class PlanStep(BaseModel):
    item_id: str
    block: str
    label: str
    action: str
    points_gain: float                   # max - earned of the checklist item
    effort: Literal["quick", "medium", "long"]
    example: BulletExample | None = None


class ImprovementPlan(BaseModel):
    score_ats: int
    steps: list[PlanStep]                # at most 6, most points first, quick first on ties
    potential_gain: float
    potential_score: int                 # score_ats + potential_gain, capped by improvement.potential_cap
    potential_label: str                 # "up to N" / "jusqu'à N": a potential, not a prediction
    disclaimer: str
    notes: list[str] = Field(default_factory=list)


class LearnTip(BaseModel):
    skill: str
    how_to_learn: str = ""


class SkillGapLLMOutput(BaseModel):
    skills: list[LearnTip] = Field(default_factory=list)


class StepPhrasing(BaseModel):
    item_id: str
    action: str = ""
    example: BulletExample | None = None


class PlanLLMOutput(BaseModel):
    steps: list[StepPhrasing] = Field(default_factory=list)


# ---- API payloads -----------------------------------------------------------
class CVAnalysisResponse(BaseModel):  # noqa: D101
    text: str
    skills: list[str]
    analysis: ATSReport
    plan: ImprovementPlan | None = None  # only with ?with_plan=true (key absent otherwise)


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


class SkillGapRequest(BaseModel):
    cv_text: str                         # needed to rank the offers (semantic part of the match)
    cv_skills: list[str]
    offers: list[Offer]
    top_n: int = Field(5, ge=1, le=50)
    lang: Lang = "fr"


class ImprovementPlanRequest(BaseModel):
    report: ATSReport
    cv_text: str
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
    ats_weights_hash: str  # sha256[:12] of config/ats_checklist.yaml
