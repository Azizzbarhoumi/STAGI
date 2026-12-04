"""Notifications: every status change writes one (added to the caller's transaction)."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Notification, Utilisateur


def notify(db: Session, utilisateur_id: int, type_: str, message: str, lien: str | None = None) -> Notification:
    n = Notification(utilisateur_id=utilisateur_id, type=type_, message=message, lien=lien)
    db.add(n)
    return n


def notify_admins(db: Session, type_: str, message: str, lien: str | None = None) -> None:
    for admin_id in db.scalars(select(Utilisateur.id).where(Utilisateur.role == "admin")):
        notify(db, admin_id, type_, message, lien)
