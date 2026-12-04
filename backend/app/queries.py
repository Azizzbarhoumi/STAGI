"""Shared queries."""
from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.models import CV, Competence, Entreprise, Etudiant, OffreCompetence, OffreStage


def visible_offers_query() -> Select:
    """Offers a student can see: published, by a validated company."""
    return (select(OffreStage).join(Entreprise)
            .where(OffreStage.statut == "publiee", Entreprise.statut == "validee")
            .order_by(OffreStage.id))


def visible_offers(db: Session) -> list[OffreStage]:
    return list(db.scalars(visible_offers_query()))


def get_visible_offer(db: Session, offre_id: int) -> OffreStage:
    o = db.scalar(visible_offers_query().where(OffreStage.id == offre_id))
    if o is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Offer not found or not published")
    return o


def latest_cv(db: Session, etudiant: Etudiant) -> CV | None:
    return db.scalar(select(CV).where(CV.etudiant_id == etudiant.id).order_by(CV.date_import.desc(), CV.id.desc()))


def set_offer_skills(db: Session, offre: OffreStage, labels: list[str]) -> None:
    """Replace the offer's required skills, keeping the given order."""
    offre.competences.clear()
    db.flush()
    seen: set[str] = set()
    for i, label in enumerate(l.strip() for l in labels):
        if not label or label.lower() in seen:
            continue
        seen.add(label.lower())
        comp = db.scalar(select(Competence).where(Competence.libelle.ilike(label)))
        if comp is None:
            comp = Competence(libelle=label)
            db.add(comp)
            db.flush()
        offre.competences.append(OffreCompetence(competence_id=comp.id, ordre=i, competence=comp))
