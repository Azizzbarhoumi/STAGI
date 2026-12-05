"""Shared queries."""
from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.etats import StatutOffre, StatutOrganisme
from app.models import Competence, OffreCompetence, OffreStage, Organisme


def visible_offers_query() -> Select:
    """Offers anybody can see: published, by a verified organisation."""
    return (select(OffreStage).join(Organisme)
            .where(OffreStage.statut == StatutOffre.PUBLIEE, Organisme.statut == StatutOrganisme.VERIFIE)
            .order_by(OffreStage.id))


def visible_offers(db: Session) -> list[OffreStage]:
    return list(db.scalars(visible_offers_query()))


def get_visible_offer(db: Session, offre_id: int) -> OffreStage:
    o = db.scalar(visible_offers_query().where(OffreStage.id == offre_id))
    if o is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Offre introuvable ou non publiée")
    return o


def competence(db: Session, libelle: str) -> Competence:
    comp = db.scalar(select(Competence).where(Competence.libelle == libelle))
    if comp is None:
        comp = db.scalar(select(Competence).where(Competence.libelle.ilike(libelle)))
    if comp is None:
        comp = Competence(libelle=libelle)
        db.add(comp)
        db.flush()
    return comp


def set_offer_skills(db: Session, offre: OffreStage, labels: list[str]) -> None:
    """Replace the offer's required skills, keeping the given order."""
    offre.competences.clear()
    db.flush()
    seen: set[str] = set()
    for i, label in enumerate(l.strip() for l in labels):
        if not label or label.lower() in seen:
            continue
        seen.add(label.lower())
        comp = competence(db, label)
        offre.competences.append(OffreCompetence(competence_id=comp.id, ordre=i, competence=comp))
