"""Notifications of the logged-in user (any role)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import current_user
from app.models import Notification, Utilisateur
from app.schemas import NotificationOut

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationOut], summary="Newest first")
def list_notifications(non_lues: bool = False, user: Utilisateur = Depends(current_user), db: Session = Depends(get_db)):
    stmt = select(Notification).where(Notification.utilisateur_id == user.id)
    if non_lues:
        stmt = stmt.where(Notification.lue.is_(False))
    return list(db.scalars(stmt.order_by(Notification.date_creation.desc(), Notification.id.desc())))


@router.post("/{notif_id}/lue", response_model=NotificationOut)
def mark_read(notif_id: int, user: Utilisateur = Depends(current_user), db: Session = Depends(get_db)):
    n = db.get(Notification, notif_id)
    if n is None or n.utilisateur_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notification not found")
    n.lue = True
    db.commit()
    return n


@router.post("/tout-lu", summary="Mark every notification as read")
def mark_all_read(user: Utilisateur = Depends(current_user), db: Session = Depends(get_db)):
    res = db.execute(update(Notification).where(Notification.utilisateur_id == user.id, Notification.lue.is_(False))
                     .values(lue=True))
    db.commit()
    return {"marquees": res.rowcount}
