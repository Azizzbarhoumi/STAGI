"""STAGI backend API (FastAPI). The AI module is called over HTTP (AI_BASE_URL)."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app import ai_client
from app.config import get_settings
from app.db import SessionLocal
from app.routers import admin, auth, entreprise, etudiant, notifications, offres

app = FastAPI(
    title="STAGI API",
    version="1.0.0",
    description="Internship matching platform: students, companies, administrator. "
                "Log in with the Authorize button (email + password of a demo account).",
)

# the front end (Vite dev server or the frontend container) calls the API from another origin
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins, allow_credentials=False,
                   allow_methods=["*"], allow_headers=["*"])

app.include_router(auth.router)
app.include_router(offres.router)
app.include_router(etudiant.router)
app.include_router(entreprise.router)
app.include_router(notifications.router)
app.include_router(admin.router)


@app.get("/health", tags=["health"], summary="Database and AI module status")
def health():
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    try:
        ai = ai_client.health()
        ia = {"disponible": True, "mode": ai.get("mode"), "chat_model": ai.get("chat_model"),
              "cache_entries": ai.get("cache_entries")}
    except ai_client.AIUnavailable as e:
        ia = {"disponible": False, "message": f"AI analysis unavailable: {e.reason}"}
    return {"status": "ok", "ia": ia}
