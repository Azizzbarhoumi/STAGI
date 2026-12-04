"""Public offer list and detail (published offers of validated companies)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Competence, OffreCompetence, OffreStage
from app.queries import get_visible_offer, visible_offers_query
from app.schemas import OffreOut
from app.views import offre_out

router = APIRouter(prefix="/offres", tags=["offres"])


@router.get("", response_model=list[OffreOut], summary="Published offers (search filters optional)")
def list_offres(
    q: str | None = Query(None, description="text in the title or description"),
    ville: str | None = None,
    competence: str | None = Query(None, description="a required skill, e.g. Python"),
    db: Session = Depends(get_db),
):
    stmt = visible_offers_query()
    if q:
        stmt = stmt.where(or_(OffreStage.titre.ilike(f"%{q}%"), OffreStage.description.ilike(f"%{q}%")))
    if ville:
        stmt = stmt.where(OffreStage.ville.ilike(ville))
    if competence:
        stmt = stmt.where(OffreStage.id.in_(
            select(OffreCompetence.offre_id).join(Competence).where(Competence.libelle.ilike(competence))))
    return [offre_out(o) for o in db.scalars(stmt)]


@router.get("/competences", response_model=list[str], summary="Skills catalogue (labels), for the offer form")
def list_competences(db: Session = Depends(get_db)):
    return list(db.scalars(select(Competence.libelle).order_by(Competence.libelle)))


@router.get("/{offre_id}", response_model=OffreOut)
def get_offre(offre_id: int, db: Session = Depends(get_db)):
    return offre_out(get_visible_offer(db, offre_id))
