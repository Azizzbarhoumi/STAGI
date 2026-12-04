"""Login, registration and the current user."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import current_user
from app.models import Entreprise, Etudiant, Utilisateur
from app.notify import notify_admins
from app.schemas import (
    EntrepriseOut, EtudiantOut, LoginIn, MeOut, RegisterEntrepriseIn, RegisterEtudiantIn, TokenOut,
)
from app.security import create_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


def _login(db: Session, email: str, password: str) -> TokenOut:
    user = db.scalar(select(Utilisateur).where(Utilisateur.email == email.lower()))
    if user is None or not verify_password(password, user.mot_de_passe_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")
    if user.statut != "actif":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account suspended")
    return TokenOut(access_token=create_token(user.id, user.role), role=user.role, utilisateur_id=user.id)


@router.post("/login", response_model=TokenOut, summary="Log in with a JSON body")
def login(body: LoginIn, db: Session = Depends(get_db)):
    return _login(db, body.email, body.password)


@router.post("/token", response_model=TokenOut, summary="Log in with a form (used by the Swagger Authorize button)")
def token(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    return _login(db, form.username, form.password)


def _ensure_free(db: Session, email: str) -> None:
    if db.scalar(select(Utilisateur.id).where(Utilisateur.email == email.lower())):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already used")


@router.post("/register/etudiant", response_model=TokenOut, status_code=201)
def register_etudiant(body: RegisterEtudiantIn, db: Session = Depends(get_db)):
    _ensure_free(db, body.email)
    user = Utilisateur(email=body.email.lower(), mot_de_passe_hash=hash_password(body.password), role="etudiant")
    db.add(Etudiant(utilisateur=user, **body.model_dump(exclude={"email", "password"})))
    db.commit()
    return TokenOut(access_token=create_token(user.id, user.role), role=user.role, utilisateur_id=user.id)


@router.post("/register/entreprise", response_model=TokenOut, status_code=201,
             summary="Register a company (status en_attente until the administrator validates it)")
def register_entreprise(body: RegisterEntrepriseIn, db: Session = Depends(get_db)):
    _ensure_free(db, body.email)
    user = Utilisateur(email=body.email.lower(), mot_de_passe_hash=hash_password(body.password), role="entreprise")
    ent = Entreprise(utilisateur=user, statut="en_attente", **body.model_dump(exclude={"email", "password"}))
    db.add(ent)
    db.flush()
    notify_admins(db, "entreprise_inscrite", f"New company to validate: {ent.nom}", f"/admin/entreprises/{ent.id}")
    db.commit()
    return TokenOut(access_token=create_token(user.id, user.role), role=user.role, utilisateur_id=user.id)


@router.get("/me", response_model=MeOut)
def me(user: Utilisateur = Depends(current_user)):
    return MeOut(
        id=user.id, email=user.email, role=user.role, statut=user.statut,
        etudiant=EtudiantOut.model_validate(user.etudiant) if user.etudiant else None,
        entreprise=EntrepriseOut.model_validate(user.entreprise) if user.entreprise else None,
    )
