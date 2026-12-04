"""STAGI backend API (FastAPI). The AI module is called over HTTP (AI_BASE_URL)."""
from __future__ import annotations

from fastapi import FastAPI
from sqlalchemy import text

from app.db import SessionLocal
from app.routers import auth, entreprise, etudiant, notifications, offres

app = FastAPI(
    title="STAGI API",
    version="1.0.0",
    description="Internship matching platform: students, companies, administrator. "
                "Log in with the Authorize button (email + password of a demo account).",
)

app.include_router(auth.router)
app.include_router(offres.router)
app.include_router(etudiant.router)
app.include_router(entreprise.router)
app.include_router(notifications.router)


@app.get("/health", tags=["health"])
def health():
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    return {"status": "ok"}
