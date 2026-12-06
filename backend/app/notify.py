"""CU35 Notifier un événement métier.

``notifier`` adds the internal notification to the caller's transaction: it is saved with the event or
not at all. The email (Prestataire email, optional) is queued and sent only after the commit, and a
failure of the provider is logged and swallowed: it can never roll back the event.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Protocol

from sqlalchemy import event, select
from sqlalchemy.orm import Session

from app.etats import TypeNotification
from app.models import Notification, Utilisateur

log = logging.getLogger("stagi.email")


@dataclass
class Email:
    destinataire: str
    sujet: str
    corps: str


class PrestataireEmail(Protocol):
    def envoyer(self, email: Email) -> None: ...


@dataclass
class PrestataireConsole:
    """Default provider: writes the email to the log and keeps the last ones (no real email is sent)."""
    envoyes: list[Email] = field(default_factory=list)

    def envoyer(self, email: Email) -> None:
        self.envoyes.append(email)
        del self.envoyes[:-200]
        log.warning("EMAIL à %s | %s | %s", email.destinataire, email.sujet, email.corps)


prestataire: PrestataireEmail = PrestataireConsole()

_FILE = "emails_a_envoyer"


def envoyer_email(db: Session, destinataire: str, sujet: str, corps: str) -> None:
    """Queue an email: sent after the commit of ``db``, dropped if the transaction rolls back."""
    db.info.setdefault(_FILE, []).append(Email(destinataire, sujet, corps))


Texte = str | tuple[str, str]  # French text, or (French, English)


def notifier(db: Session, utilisateur: Utilisateur, type_: TypeNotification, texte: Texte,
             lien: str | None = None, email: bool = True) -> Notification:
    message, message_en = texte if isinstance(texte, tuple) else (texte, None)
    n = Notification(utilisateur=utilisateur, type=str(type_), message=message, message_en=message_en, lien=lien)
    db.add(n)
    if email and utilisateur.recevoir_emails:
        envoyer_email(db, utilisateur.email, f"STAGI : {message[:80]}", message)
    return n


def notifier_admins(db: Session, type_: TypeNotification, message: Texte, lien: str | None = None) -> None:
    for admin in db.scalars(select(Utilisateur).where(Utilisateur.role == "administrateur")):
        notifier(db, admin, type_, message, lien)


@event.listens_for(Session, "after_commit")
def _envoyer_apres_commit(session: Session) -> None:
    for email in session.info.pop(_FILE, []):
        try:
            prestataire.envoyer(email)
        except Exception:  # the event is already saved: an email failure never undoes it
            log.exception("échec de l'envoi de l'email à %s", email.destinataire)


@event.listens_for(Session, "after_rollback")
def _oublier_apres_rollback(session: Session) -> None:
    session.info.pop(_FILE, None)
