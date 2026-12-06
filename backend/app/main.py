"""STAGI backend API (FastAPI). The AI module is called over HTTP (AI_BASE_URL)."""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app import ai_client
from app.config import get_settings
from app.db import SessionLocal
from app.etats import ErreurMetier, TransitionInterdite, detail_erreur
from app.langue import definir_langue, reinitialiser_langue
from app.traduction import traduire, traduire_detail
from app.routers import admin, auth, candidatures, compte, etudiant, notifications, organisme, public, signalements

app = FastAPI(
    title="STAGI API",
    version="2.0.0",
    description="Plateforme PFE : étudiants, représentants d'organismes, administrateur. "
                "Connectez-vous avec le bouton Authorize (email et mot de passe d'un compte de démonstration). "
                "Chaque route indique le cas d'utilisation (CU) qu'elle réalise.",
)

@app.middleware("http")
async def _langue_requete(request: Request, call_next):
    """X-Lang (FR | EN choice of the interface) selects the language of the AI texts for this request."""
    token = definir_langue(request.headers.get("x-lang"))
    try:
        return await call_next(request)
    finally:
        reinitialiser_langue(token)


app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins, allow_credentials=False,
                   allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(TransitionInterdite)
def _transition(_: Request, e: TransitionInterdite):
    return JSONResponse(status_code=409, content={"detail": detail_erreur(traduire(str(e)), e.code)})


@app.exception_handler(ErreurMetier)
def _metier(_: Request, e: ErreurMetier):
    return JSONResponse(status_code=422, content={"detail": detail_erreur(traduire(str(e)), e.code)})


@app.exception_handler(StarletteHTTPException)
async def _http(request: Request, e: StarletteHTTPException):
    """The French messages of the routes, in English when the request asks for it (X-Lang: en)."""
    e.detail = traduire_detail(e.detail)
    return await http_exception_handler(request, e)


for r in (auth, compte, public, etudiant, organisme, candidatures, notifications, signalements, admin):
    app.include_router(r.router)


@app.get("/health", tags=["santé"], summary="État de la base et du module IA (sonde de disponibilité)")
def health():
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    try:
        ai = ai_client.health()
        ia = {"disponible": True, "mode": ai.get("mode"), "chat_model": ai.get("chat_model"),
              "cache_entries": ai.get("cache_entries")}
    except ai_client.AIUnavailable as e:
        ia = {"disponible": False, "message": f"Analyse IA indisponible : {e.reason}"}
    return {"status": "ok", "ia": ia}
