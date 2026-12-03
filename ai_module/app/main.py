"""FastAPI app exposing the AI module (no database, no authentication).

Run from ai_module/:  uvicorn app.main:app --reload --port 8001
"""
from __future__ import annotations

from typing import Literal

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.ats import analyse_cv
from app.config import get_settings
from app.explain import advice_for_student, explain_for_company
from app.matching import match, recommend
from app.pdf import extract_text
from app.providers.base import LLMError, LLMOutputError
from app.providers.cache import CacheMissError
from app.schemas import (
    CVAnalysisResponse,
    ExplainRequest,
    ExplainResponse,
    HealthResponse,
    MatchRequest,
    MatchResult,
    RecommendRequest,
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
def cv_analyse(file: UploadFile = File(...), lang: Literal["fr", "en"] = Query("fr")) -> CVAnalysisResponse:
    """Upload a PDF CV: extracted text, detected skills and ATS analysis (422 if unusable)."""
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=422, detail="File too large (max 5 MB).")
    cv = extract_text(data)
    if not cv.format_valid:
        raise HTTPException(status_code=422, detail=cv.reason_if_invalid)
    skills = extract_skills(cv.text)
    analysis = analyse_cv(cv.text, lang=lang)
    return CVAnalysisResponse(text=cv.text, skills=skills, analysis=analysis)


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


@app.get("/ai/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Current AI_MODE, configured models and cache size."""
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
    )
