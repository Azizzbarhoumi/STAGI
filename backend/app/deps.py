"""Authentication and role guards."""
from __future__ import annotations

from collections.abc import Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.etats import StatutCompte, StatutOrganisme
from app.models import Administrateur, Etudiant, RepresentantOrganisme, Utilisateur
from app.security import decode_token

oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/token")
oauth2_optionnel = OAuth2PasswordBearer(tokenUrl="/auth/token", auto_error=False)


def _user_from_token(token: str, db: Session) -> Utilisateur:
    unauthorized = HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expirée : reconnectez-vous",
                                 headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = decode_token(token)
        if payload.get("but") != "session":
            raise unauthorized
        user = db.get(Utilisateur, int(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise unauthorized
    if user is None or payload.get("v") != user.version_jeton:
        raise unauthorized
    if user.statut == StatutCompte.SUSPENDU:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Compte suspendu")
    if user.statut != StatutCompte.ACTIF:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Compte non activé : vérifiez votre email")
    return user


def current_user(token: str = Depends(oauth2), db: Session = Depends(get_db)) -> Utilisateur:
    return _user_from_token(token, db)


def optional_user(token: str | None = Depends(oauth2_optionnel), db: Session = Depends(get_db)) -> Utilisateur | None:
    return _user_from_token(token, db) if token else None


ROLE_LABEL = {"etudiant": "étudiant", "representant": "représentant d'organisme", "administrateur": "administrateur"}


def require_role(*roles: str) -> Callable[..., Utilisateur]:
    def guard(user: Utilisateur = Depends(current_user)) -> Utilisateur:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN,
                                "Réservé au rôle : " + ", ".join(ROLE_LABEL[r] for r in roles))
        return user
    return guard


def current_etudiant(user: Utilisateur = Depends(require_role("etudiant"))) -> Etudiant:
    return user.etudiant


def current_representant(user: Utilisateur = Depends(require_role("representant"))) -> RepresentantOrganisme:
    return user.representant


def representant_verifie(rep: RepresentantOrganisme = Depends(current_representant)) -> RepresentantOrganisme:
    """Handling applications and searching profiles needs an organisation verified by the administrator."""
    if rep.organisme.statut != StatutOrganisme.VERIFIE:
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            "Votre organisme n'est pas encore vérifié par l'administrateur")
    return rep


def current_admin(user: Utilisateur = Depends(require_role("administrateur"))) -> Administrateur:
    return user.administrateur
