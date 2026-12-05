"""CU28 Signaler un contenu ou un compte (tout utilisateur authentifié)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import services
from app.db import get_db
from app.deps import current_user
from app.models import OffreStage, Organisme, Signalement, Utilisateur
from app.schemas import SignalementIn, SignalementOut

router = APIRouter(prefix="/signalements", tags=["CU28 signalements"])


def libelle_cible(db: Session, cible_type: str, cible_id: int) -> str | None:
    if cible_type == "OFFRE":
        o = db.get(OffreStage, cible_id)
        return f"offre « {o.titre} »" if o else None
    if cible_type == "ORGANISME":
        o = db.get(Organisme, cible_id)
        return f"organisme {o.raison_sociale}" if o else None
    u = db.get(Utilisateur, cible_id)
    return f"compte {u.nom_affiche} ({u.email})" if u else None


def signalement_out(db: Session, s: Signalement) -> SignalementOut:
    return SignalementOut(id=s.id, cible_type=s.cible_type, cible_id=s.cible_id,
                          cible_libelle=libelle_cible(db, s.cible_type, s.cible_id) or "élément supprimé",
                          motif=s.motif, statut=s.statut, decision=s.decision, date_signalement=s.date_signalement,
                          date_traitement=s.date_traitement, auteur_nom=s.auteur.nom_affiche if s.auteur else None)


@router.post("", response_model=SignalementOut, status_code=201, summary="CU28 Signaler une offre, un organisme ou un compte")
def report(body: SignalementIn, user: Utilisateur = Depends(current_user), db: Session = Depends(get_db)):
    libelle = libelle_cible(db, body.cible_type, body.cible_id)
    if libelle is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Élément signalé introuvable")
    if body.cible_type == "UTILISATEUR" and body.cible_id == user.id:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Vous ne pouvez pas signaler votre propre compte")
    s = services.signaler(db, user, body.cible_type, body.cible_id, body.motif, libelle)
    db.commit()
    return signalement_out(db, s)


@router.get("", response_model=list[SignalementOut], summary="CU28 Mes signalements et leur suivi")
def my_reports(user: Utilisateur = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Signalement).where(Signalement.auteur_id == user.id).order_by(Signalement.id.desc()))
    return [signalement_out(db, s) for s in rows]
