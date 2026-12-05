"""CU04 Gérer son compte et sa confidentialité (export, suppression), CU27 préférences de notification."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.deps import current_user
from app.models import Utilisateur
from app.schemas import Ok, PreferencesNotificationIn, SuppressionCompteIn
from app.views import candidature_etudiant_out, cv_out, preference_out, representant_out

router = APIRouter(prefix="/compte", tags=["CU04 compte et confidentialité", "CU27 notifications"])


@router.get("/export", summary="CU04 Exporter toutes ses données (droit d'accès et de portabilité)")
def export(user: Utilisateur = Depends(current_user)):
    data: dict = {
        "compte": {"email": user.email, "role": user.role, "statut": user.statut,
                   "date_inscription": user.date_inscription, "date_consentement": user.date_consentement,
                   "recevoir_emails": user.recevoir_emails},
        "notifications": [{"type": n.type, "message": n.message, "date_envoi": n.date_envoi, "lue": n.lue}
                          for n in user.notifications],
    }
    if user.etudiant:
        et = user.etudiant
        data["profil"] = {k: getattr(et, k) for k in ("prenom", "nom", "telephone", "ville", "filiere", "niveau",
                                                       "etablissement", "profil_visible")}
        data["preferences"] = preference_out(et.preference)
        data["cvs"] = [cv_out(cv).model_dump(exclude={"analyse"}) for cv in et.cvs]
        data["favoris"] = [{"offre_id": f.offre_id, "date_ajout": f.date_ajout} for f in et.favoris]
        data["candidatures"] = [candidature_etudiant_out(c) for c in et.candidatures]
    if user.representant:
        data["profil"] = representant_out(user.representant)
        data["organisme"] = {"id": user.representant.organisme_id,
                             "raison_sociale": user.representant.organisme.raison_sociale}
    return jsonable_encoder(data)


@router.patch("/preferences", response_model=Ok, summary="CU27 Recevoir ou non les emails de notification")
def preferences(body: PreferencesNotificationIn, user: Utilisateur = Depends(current_user),
                db: Session = Depends(get_db)):
    user.recevoir_emails = body.recevoir_emails
    db.commit()
    return Ok(message="Préférences enregistrées : " + ("emails activés" if body.recevoir_emails
                                                        else "notifications internes seulement"))


@router.delete("", response_model=Ok, summary="CU04 Supprimer définitivement son compte et ses données")
def delete_account(body: SuppressionCompteIn, user: Utilisateur = Depends(current_user), db: Session = Depends(get_db)):
    if not body.confirmation:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Confirmez la suppression définitive")
    if not user.sAuthentifier(body.password):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Mot de passe incorrect")
    if user.role == "administrateur":
        raise HTTPException(status.HTTP_409_CONFLICT, "Un compte administrateur ne se supprime pas ici")
    if user.representant and len(user.representant.organisme.representants) == 1:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "Vous êtes le seul représentant de votre organisme : ajoutez un autre membre avant "
                            "de supprimer votre compte")
    fichiers = [cv.fichier_pdf for cv in user.etudiant.cvs] if user.etudiant else []
    db.delete(user)
    db.commit()
    for rel in fichiers:  # the PDFs go with the account
        (get_settings().upload_dir / rel).unlink(missing_ok=True)
    return Ok(message="Compte et données supprimés")
