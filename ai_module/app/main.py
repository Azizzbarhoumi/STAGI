"""FastAPI app exposing the AI module (no database, no authentication).

Run from ai_module/:  uvicorn app.main:app --reload --port 8001
"""
from __future__ import annotations

from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.ats import analyse_cv
from app.ats_engine.weights import weights_hash
from app.config import get_settings
from app.explain import advice_for_student, explain_for_company
from app.guidance import improvement_plan, skill_gaps
from app.matching import match, recommend
from app.pdf import extract_text
from app.providers.base import LLMError, LLMOutputError
from app.providers.cache import CacheMissError
from app.schemas import (
    CVAnalysisResponse,
    ExplainRequest,
    ExplainResponse,
    HealthResponse,
    ImprovementPlan,
    ImprovementPlanRequest,
    MatchRequest,
    MatchResult,
    Offer,
    RecommendRequest,
    SkillGapReport,
    SkillGapRequest,
)
from app.skills import extract_skills

MAX_UPLOAD_BYTES = 5 * 1024 * 1024

app = FastAPI(title="STAGI AI module", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(CacheMissError)
async def _cache_miss(_: Request, exc: CacheMissError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(exc), "error": "cache_miss"})


@app.exception_handler(LLMOutputError)
async def _bad_output(_: Request, exc: LLMOutputError) -> JSONResponse:
    return JSONResponse(status_code=502, content={"detail": str(exc), "error": "invalid_llm_output"})


@app.exception_handler(LLMError)
async def _llm_error(_: Request, exc: LLMError) -> JSONResponse:
    return JSONResponse(status_code=502, content={"detail": str(exc), "error": "llm_unavailable"})


@app.post("/ai/cv/analyse", response_model=CVAnalysisResponse)
def cv_analyse(
    file: UploadFile = File(...),
    offer: str | None = Form(None, description="Optional offer as a JSON string: enables offer mode."),
    lang: Literal["fr", "en"] = Query("fr"),
    with_plan: bool = Query(False, description="Also return the CV improvement plan (key `plan`)."),
):
    """Upload a PDF CV: extracted text, detected skills and the simulated ATS report.

    Without ``offer`` the ATS runs in generic mode; with it, in offer mode (keyword match).
    422 only when the file cannot be read at all (not a PDF, empty, encrypted, too large) or the
    offer is malformed. A scanned PDF is not an error: it gets a report capped at 10/100.
    """
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=422, detail="File too large (max 5 MB).")
    parsed_offer = None
    if offer:
        try:
            parsed_offer = Offer.model_validate_json(offer)
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail=f"Invalid offer JSON: {exc.errors()[:3]}") from exc
    cv = extract_text(data)
    if cv.error_kind in ("unreadable", "encrypted"):
        raise HTTPException(status_code=422, detail=cv.reason_if_invalid)
    skills = extract_skills(cv.text) if cv.format_valid else []
    analysis = analyse_cv(data, parsed_offer, lang=lang)
    if not with_plan:  # the response keeps its previous shape: no `plan` key at all
        body = CVAnalysisResponse(text=cv.text, skills=skills, analysis=analysis)
        return JSONResponse(jsonable_encoder(body, exclude={"plan"}))
    plan = improvement_plan(analysis, cv.text, lang=lang)
    return CVAnalysisResponse(text=cv.text, skills=skills, analysis=analysis, plan=plan)


@app.post("/ai/match", response_model=MatchResult)
def ai_match(req: MatchRequest) -> MatchResult:
    """Score one CV against one offer."""
    return match(req.cv_text, req.cv_skills, req.offer)


@app.post("/ai/recommendations", response_model=list[MatchResult])
def ai_recommendations(req: RecommendRequest) -> list[MatchResult]:
    """Score one CV against several offers, best first."""
    return recommend(req.cv_text, req.cv_skills, req.offers)


@app.post("/ai/explain", response_model=ExplainResponse)
def ai_explain(req: ExplainRequest) -> ExplainResponse:
    """Short explanation of a match for a company, or advice for the student."""
    fn = explain_for_company if req.audience == "company" else advice_for_student
    return ExplainResponse(text=fn(req.match, req.cv_text, req.offer, lang=req.lang))


@app.post("/ai/skill-gaps", response_model=SkillGapReport)
def ai_skill_gaps(req: SkillGapRequest) -> SkillGapReport:
    """Skills to learn to match more of the CV's best offers, with the match-score gain of each."""
    return skill_gaps(req.cv_text, req.cv_skills, req.offers, top_n=req.top_n, lang=req.lang)


@app.post("/ai/improvement-plan", response_model=ImprovementPlan)
def ai_improvement_plan(req: ImprovementPlanRequest) -> ImprovementPlan:
    """Prioritized CV changes from an ATS report, each with the points it would earn back."""
    return improvement_plan(req.report, req.cv_text, lang=req.lang)


@app.get("/ai/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Current AI_MODE, configured models, cache size and the hash of the ATS weights file."""
    s = get_settings()
    entries = sum(1 for _ in s.cache_dir.glob("*/*.json")) if s.cache_dir.exists() else 0
    groq = s.chat_provider == "groq"
    return HealthResponse(
        mode=s.ai_mode,
        chat_provider=s.chat_provider,
        chat_model=s.groq_chat_model if groq else s.chat_model,
        embed_model=s.embed_model,
        api_key_set=bool(s.mistral_api_key) and (bool(s.groq_api_key) if groq else True),
        cache_entries=entries,
        ats_weights_hash=weights_hash(),
    )
