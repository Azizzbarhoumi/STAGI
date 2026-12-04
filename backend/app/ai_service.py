"""AI results for the routes. STEP 4 STUB: no AI call, a fixed placeholder score."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import CV, AnalyseCV, Candidature, Etudiant

STUB_SCORE = 50.0


def analyse_cv(db: Session, cv: CV, pdf: bytes) -> None:
    cv.analyse = AnalyseCV(statut_ia="indisponible", erreur_ia="AI module not wired yet")


def score_candidature(db: Session, cand: Candidature) -> None:
    cand.score_matching = STUB_SCORE
    cand.detail_matching = {"stub": True}


def recommandations(db: Session, etudiant: Etudiant, cv: CV | None):
    return None, "AI module not wired yet"


def lacunes(db: Session, etudiant: Etudiant, cv: CV | None):
    return None, "AI module not wired yet"
