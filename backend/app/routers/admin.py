"""Administrator: validate or reject companies, global statistics."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_admin
from app.models import (
    AnalyseCV, Candidature, Competence, Entreprise, Entretien, OffreCompetence, OffreStage, Utilisateur,
)
from app.notify import notify
from app.schemas import EntrepriseOut, MotifIn, StatistiquesOut

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("/entreprises", response_model=list[EntrepriseOut], summary="Companies, optionally by status (en_attente to validate)")
def list_companies(statut: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Entreprise).order_by(Entreprise.id)
    if statut:
        stmt = stmt.where(Entreprise.statut == statut)
    return list(db.scalars(stmt))


def _decide(db: Session, ent_id: int, new: str, motif: str | None) -> Entreprise:
    ent = db.get(Entreprise, ent_id)
    if ent is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Company not found")
    if ent.statut == new:
        return ent
    ent.statut = new
    ent.date_validation = datetime.now(timezone.utc) if new == "validee" else None
    if new == "validee":
        msg = f"Your company {ent.nom} has been validated: you can now publish offers"
    else:
        msg = f"Your company {ent.nom} has been rejected" + (f": {motif}" if motif else "")
    notify(db, ent.utilisateur_id, f"entreprise_{new}", msg, "/entreprise/profil")
    db.commit()
    return ent


@router.post("/entreprises/{ent_id}/valider", response_model=EntrepriseOut, summary="Validate a company (it is notified)")
def validate_company(ent_id: int, db: Session = Depends(get_db)):
    return _decide(db, ent_id, "validee", None)


@router.post("/entreprises/{ent_id}/rejeter", response_model=EntrepriseOut, summary="Reject a company (it is notified)")
def reject_company(ent_id: int, body: MotifIn | None = None, db: Session = Depends(get_db)):
    return _decide(db, ent_id, "rejetee", body.motif if body else None)


def _by(db: Session, column) -> dict[str, int]:
    return {k: v for k, v in db.execute(select(column, func.count()).group_by(column)).all()}


@router.get("/statistiques", response_model=StatistiquesOut)
def statistics(db: Session = Depends(get_db)):
    avg_ats = db.scalar(select(func.avg(AnalyseCV.score_ats)).where(AnalyseCV.statut_ia == "ok"))
    avg_match = db.scalar(select(func.avg(Candidature.score_matching)))
    top_skills = db.execute(
        select(Competence.libelle, func.count()).join(OffreCompetence).join(OffreStage)
        .where(OffreStage.statut == "publiee").group_by(Competence.libelle)
        .order_by(func.count().desc(), Competence.libelle).limit(10)).all()
    top_offers = db.execute(
        select(OffreStage.id, OffreStage.titre, func.count(Candidature.id)).join(Candidature)
        .group_by(OffreStage.id, OffreStage.titre).order_by(func.count(Candidature.id).desc(), OffreStage.id)
        .limit(5)).all()
    return StatistiquesOut(
        utilisateurs=_by(db, Utilisateur.role),
        entreprises=_by(db, Entreprise.statut),
        offres=_by(db, OffreStage.statut),
        candidatures=_by(db, Candidature.statut),
        entretiens=_by(db, Entretien.statut),
        cvs_analyses=db.scalar(select(func.count()).select_from(AnalyseCV).where(AnalyseCV.statut_ia == "ok")) or 0,
        score_ats_moyen=round(float(avg_ats), 1) if avg_ats is not None else None,
        score_matching_moyen=round(float(avg_match), 1) if avg_match is not None else None,
        top_competences_demandees=[{"competence": k, "offres": n} for k, n in top_skills],
        offres_les_plus_demandees=[{"offre_id": i, "titre": t, "candidatures": n} for i, t, n in top_offers],
    )
