"""CU26 Échanger des messages sur une candidature (l'étudiant et les représentants de l'organisme)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import services
from app.db import get_db
from app.deps import current_user
from app.etats import StatutOrganisme, TransitionInterdite
from app.models import Candidature, Utilisateur
from app.schemas import MessageIn, MessageOut
from app.views import message_out

router = APIRouter(prefix="/candidatures", tags=["CU26 messages"])


def candidature_visible(db: Session, user: Utilisateur, cand_id: int) -> Candidature:
    """An application is visible only to its student and to the organisation concerned (404 otherwise)."""
    c = db.get(Candidature, cand_id)
    if c is not None:
        if user.etudiant is not None and c.etudiant_id == user.etudiant.id:
            return c
        rep = user.representant
        if rep is not None and c.offre.organisme_id == rep.organisme_id and rep.organisme.statut == StatutOrganisme.VERIFIE:
            return c
    raise HTTPException(status.HTTP_404_NOT_FOUND, "Candidature introuvable")


@router.get("/{cand_id}/messages", response_model=list[MessageOut], summary="CU26 Messages d'une candidature")
def list_messages(cand_id: int, user: Utilisateur = Depends(current_user), db: Session = Depends(get_db)):
    c = candidature_visible(db, user, cand_id)
    for m in c.messages:  # the messages of the other side are now read
        if m.auteur_id != user.id and (m.auteur is None or m.auteur.role != user.role):
            m.lu = True
    db.commit()
    return [message_out(m, user) for m in c.messages]


@router.post("/{cand_id}/messages", response_model=MessageOut, status_code=201,
             summary="CU26 Envoyer un message (l'autre partie est notifiée)")
def send_message(cand_id: int, body: MessageIn, user: Utilisateur = Depends(current_user), db: Session = Depends(get_db)):
    c = candidature_visible(db, user, cand_id)
    try:
        m = services.envoyer_message(db, user, c, body.contenu)
    except TransitionInterdite as e:
        raise HTTPException(status.HTTP_409_CONFLICT, str(e))
    db.commit()
    return message_out(m, user)
