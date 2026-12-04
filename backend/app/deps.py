"""Authentication and role guards."""
from __future__ import annotations

from collections.abc import Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Entreprise, Etudiant, Utilisateur
from app.security import decode_token

oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/token")


def current_user(token: str = Depends(oauth2), db: Session = Depends(get_db)) -> Utilisateur:
    unauthorized = HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token",
                                 headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = decode_token(token)
        user = db.get(Utilisateur, int(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise unauthorized
    if user is None:
        raise unauthorized
    if user.statut != "actif":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account suspended")
    return user


def require_role(*roles: str) -> Callable[..., Utilisateur]:
    """Dependency: the logged-in user must have one of ``roles``."""
    def guard(user: Utilisateur = Depends(current_user)) -> Utilisateur:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, f"Reserved to: {', '.join(roles)}")
        return user
    return guard


def current_etudiant(user: Utilisateur = Depends(require_role("etudiant"))) -> Etudiant:
    if user.etudiant is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No student profile")
    return user.etudiant


def current_entreprise(user: Utilisateur = Depends(require_role("entreprise"))) -> Entreprise:
    if user.entreprise is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No company profile")
    return user.entreprise


def validated_entreprise(ent: Entreprise = Depends(current_entreprise)) -> Entreprise:
    """A company must be validated by the administrator to publish offers or handle applications."""
    if ent.statut != "validee":
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            f"Company not validated by the administrator (status: {ent.statut})")
    return ent


require_admin = require_role("admin")
