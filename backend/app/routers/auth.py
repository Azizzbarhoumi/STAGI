"""CU01 Créer un compte et vérifier son email, CU02 S'authentifier et terminer sa session,
CU03 Réinitialiser son mot de passe."""
from __future__ import annotations

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.deps import current_user
from app.etats import StatutCompte, TransitionInterdite
from app.models import Etudiant, Organisme, RepresentantOrganisme, Utilisateur, now
from app.notify import envoyer_email
from app.schemas import (
    DemandeReinitialisationOut, EmailIn, InscriptionEtudiantIn, InscriptionOut, InscriptionRepresentantIn,
    JetonIn, LoginIn, MeOut, NouveauMotDePasseIn, Ok, OrganismeOut, TokenOut, EtudiantOut,
)
from app.security import create_purpose_token, create_token, decode_purpose_token, hash_password
from app.services import organisme_inscrit
from app.views import representant_out

router = APIRouter(prefix="/auth", tags=["CU01-CU03 compte et session"])


def _login(db: Session, email: str, password: str) -> TokenOut:
    user = db.scalar(select(Utilisateur).where(Utilisateur.email == email.lower()))
    # each refusal carries a stable code: the front end shows its own translated message for it
    if user is None or not user.sAuthentifier(password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED,
                            {"code": "IDENTIFIANTS_INVALIDES", "message": "Email ou mot de passe incorrect"})
    if user.statut == StatutCompte.SUSPENDU:
        raise HTTPException(status.HTTP_403_FORBIDDEN, {"code": "COMPTE_SUSPENDU", "message": "Compte suspendu"})
    if user.statut == StatutCompte.EN_ATTENTE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, {"code": "COMPTE_EN_ATTENTE",
                            "message": "Compte non activé : cliquez sur le lien reçu par email"})
    return TokenOut(access_token=create_token(user.id, user.role, user.version_jeton), role=user.role,
                    utilisateur_id=user.id)


@router.post("/login", response_model=TokenOut, summary="CU02 S'authentifier (JSON)")
def login(body: LoginIn, db: Session = Depends(get_db)):
    return _login(db, body.email, body.password)


@router.post("/token", response_model=TokenOut, summary="CU02 S'authentifier (formulaire, bouton Authorize de Swagger)")
def token(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    return _login(db, form.username, form.password)


@router.post("/deconnexion", response_model=Ok, summary="CU02 Terminer sa session (invalide les jetons émis)")
def logout(user: Utilisateur = Depends(current_user), db: Session = Depends(get_db)):
    user.seDeconnecter()
    db.commit()
    return Ok(message="Session terminée")


def _ensure_free(db: Session, email: str) -> None:
    if db.scalar(select(Utilisateur.id).where(Utilisateur.email == email.lower())):
        raise HTTPException(status.HTTP_409_CONFLICT, "Cet email est déjà utilisé")


def _lien(chemin: str, jeton: str) -> str:
    return f"{get_settings().app_url}{chemin}?jeton={jeton}"


def _envoyer_verification(db: Session, user: Utilisateur) -> str:
    lien = _lien("/verifier-email", create_purpose_token(user.id, "verification", user.version_jeton))
    envoyer_email(db, user.email, "PFE Connect : vérifiez votre adresse email",
                  f"Bienvenue sur PFE Connect. Pour activer votre compte, ouvrez ce lien : {lien}")
    return lien


def _inscription_out(lien: str) -> InscriptionOut:
    return InscriptionOut(message="Compte créé : ouvrez le lien envoyé par email pour l'activer",
                          lien_verification=lien if get_settings().demo_liens_email else None)


def _consentement(ok: bool) -> None:
    if not ok:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                            "Vous devez accepter la politique de confidentialité pour créer un compte")


@router.post("/inscription/etudiant", response_model=InscriptionOut, status_code=201,
             summary="CU01 Créer un compte étudiant (statut EN_ATTENTE jusqu'à la vérification de l'email)")
def register_etudiant(body: InscriptionEtudiantIn, db: Session = Depends(get_db)):
    _consentement(body.consentement)
    _ensure_free(db, body.email)
    user = Utilisateur(email=body.email.lower(), mot_de_passe_hash=hash_password(body.password), role="etudiant",
                       statut=StatutCompte.EN_ATTENTE, date_consentement=now())
    user.etudiant = Etudiant(**body.model_dump(exclude={"email", "password", "consentement"}))
    db.add(user)
    db.flush()
    lien = _envoyer_verification(db, user)
    db.commit()
    return _inscription_out(lien)


@router.post("/inscription/representant", response_model=InscriptionOut, status_code=201,
             summary="CU01 + CU17 Créer un compte de représentant et son organisme (EN_ATTENTE_VERIFICATION)")
def register_representant(body: InscriptionRepresentantIn, db: Session = Depends(get_db)):
    _consentement(body.consentement)
    _ensure_free(db, body.email)
    user = Utilisateur(email=body.email.lower(), mot_de_passe_hash=hash_password(body.password), role="representant",
                       statut=StatutCompte.EN_ATTENTE, date_consentement=now())
    org = Organisme(raison_sociale=body.raison_sociale.strip(), secteur=body.secteur, adresse=body.adresse,
                    site_web=body.site_web, description=body.description, justificatif=body.justificatif)
    user.representant = RepresentantOrganisme(organisme=org, prenom=body.prenom, nom=body.nom, fonction=body.fonction)
    db.add(user)
    db.flush()
    lien = _envoyer_verification(db, user)
    organisme_inscrit(db, org)
    db.commit()
    return _inscription_out(lien)


@router.post("/verifier-email", response_model=Ok, summary="CU01 Vérifier son email (lien reçu par email)")
def verify_email(body: JetonIn, db: Session = Depends(get_db)):
    try:
        p = decode_purpose_token(body.jeton, "verification")
        user = db.get(Utilisateur, int(p["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Lien de vérification invalide ou expiré")
    if user is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Lien de vérification invalide ou expiré")
    if user.statut == StatutCompte.ACTIF:
        return Ok(message="Votre email est déjà vérifié : vous pouvez vous connecter")
    try:
        user.verifierEmail()
    except TransitionInterdite as e:
        raise HTTPException(status.HTTP_409_CONFLICT, str(e))
    db.commit()
    return Ok(message="Email vérifié : vous pouvez vous connecter")


@router.post("/mot-de-passe/demande", response_model=DemandeReinitialisationOut,
             summary="CU03 Demander un lien de réinitialisation (même réponse si l'email est inconnu)")
def ask_reset(body: EmailIn, db: Session = Depends(get_db)):
    user = db.scalar(select(Utilisateur).where(Utilisateur.email == body.email.lower()))
    lien = None
    if user is not None and user.statut != StatutCompte.SUSPENDU:
        lien = _lien("/reinitialiser-mot-de-passe",
                     create_purpose_token(user.id, "reinitialisation", user.version_jeton, minutes=60))
        envoyer_email(db, user.email, "PFE Connect : réinitialisation du mot de passe",
                      f"Pour choisir un nouveau mot de passe, ouvrez ce lien (valable 1 heure) : {lien}")
        db.commit()
    return DemandeReinitialisationOut(
        message="Si un compte existe pour cet email, un lien de réinitialisation vient d'être envoyé",
        lien_reinitialisation=lien if get_settings().demo_liens_email else None)


@router.post("/mot-de-passe/reinitialiser", response_model=Ok, summary="CU03 Choisir un nouveau mot de passe")
def reset_password(body: NouveauMotDePasseIn, db: Session = Depends(get_db)):
    erreur = HTTPException(status.HTTP_400_BAD_REQUEST, "Lien de réinitialisation invalide, expiré ou déjà utilisé")
    try:
        p = decode_purpose_token(body.jeton, "reinitialisation")
        user = db.get(Utilisateur, int(p["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise erreur
    if user is None or p.get("v") != user.version_jeton:
        raise erreur
    user.reinitialiserMotDePasse(body.password)
    if user.statut == StatutCompte.EN_ATTENTE:  # a member invited by a representative (CU18) activates here
        user.verifierEmail()
    db.commit()
    return Ok(message="Mot de passe modifié : vous pouvez vous connecter")


@router.get("/me", response_model=MeOut, summary="Utilisateur connecté")
def me(user: Utilisateur = Depends(current_user)):
    rep = user.representant
    return MeOut(
        id=user.id, email=user.email, role=user.role, statut=user.statut, recevoir_emails=user.recevoir_emails,
        date_consentement=user.date_consentement,
        etudiant=EtudiantOut.model_validate(user.etudiant) if user.etudiant else None,
        representant=representant_out(rep) if rep else None,
        organisme=OrganismeOut.model_validate(rep.organisme) if rep else None,
    )
