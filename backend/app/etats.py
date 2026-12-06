"""Every state machine of STAGI in one place (document sections 5.1 and 5.3).

Each table maps (current status, event) to the next status. An event is the name of the entity method
of the class diagram (``preselectionner``, ``publier``, ...). Anything not listed is refused with
``TransitionInterdite`` and a French message; the routes answer 409 with that message.
"""
from __future__ import annotations

from enum import StrEnum


# --- enumerations (exactly the values of section 5.1) -----------------------------------------
class StatutCompte(StrEnum):
    EN_ATTENTE = "EN_ATTENTE"
    ACTIF = "ACTIF"
    SUSPENDU = "SUSPENDU"


class StatutOrganisme(StrEnum):
    EN_ATTENTE_VERIFICATION = "EN_ATTENTE_VERIFICATION"
    VERIFIE = "VERIFIE"
    REFUSE = "REFUSE"


class StatutOffre(StrEnum):
    BROUILLON = "BROUILLON"
    PUBLIEE = "PUBLIEE"
    SUSPENDUE = "SUSPENDUE"
    CLOTUREE = "CLOTUREE"


class StatutCandidature(StrEnum):
    EN_ATTENTE = "EN_ATTENTE"
    PRESELECTIONNEE = "PRESELECTIONNEE"
    ACCEPTEE = "ACCEPTEE"
    REFUSEE = "REFUSEE"
    RETIREE = "RETIREE"


class StatutEntretien(StrEnum):
    PLANIFIE = "PLANIFIE"
    CONFIRME = "CONFIRME"
    ANNULE = "ANNULE"
    TERMINE = "TERMINE"


class StatutProposition(StrEnum):
    ENVOYEE = "ENVOYEE"
    ACCEPTEE = "ACCEPTEE"
    REFUSEE = "REFUSEE"
    EXPIREE = "EXPIREE"


class StatutSignalement(StrEnum):
    OUVERT = "OUVERT"
    TRAITE = "TRAITE"
    REJETE = "REJETE"


class TypeNotification(StrEnum):
    CANDIDATURE = "CANDIDATURE"
    PRESELECTION = "PRESELECTION"
    DECISION = "DECISION"
    ENTRETIEN = "ENTRETIEN"
    PROPOSITION = "PROPOSITION"
    MESSAGE = "MESSAGE"
    VALIDATION_ORGANISME = "VALIDATION_ORGANISME"
    # not in the document: outcome of a report or of an account moderation (CU28, CU30), see the report
    MODERATION = "MODERATION"


# --- transition tables -------------------------------------------------------------------------
C, O, G, E, P, S, K = StatutCandidature, StatutOffre, StatutOrganisme, StatutEntretien, StatutProposition, \
    StatutSignalement, StatutCompte

TRANSITIONS: dict[str, dict[tuple[str | None, str], str]] = {
    # section 5.3 is the contract; "cloturerOffre" is the [offre clôturée] row
    "Candidature": {
        (None, "deposerCandidature"): C.EN_ATTENTE,
        (C.EN_ATTENTE, "preselectionner"): C.PRESELECTIONNEE,
        (C.EN_ATTENTE, "refuser"): C.REFUSEE,
        (C.PRESELECTIONNEE, "accepter"): C.ACCEPTEE,
        (C.PRESELECTIONNEE, "refuser"): C.REFUSEE,
        (C.EN_ATTENTE, "retirer"): C.RETIREE,
        (C.PRESELECTIONNEE, "retirer"): C.RETIREE,
        (C.EN_ATTENTE, "cloturerOffre"): C.REFUSEE,
    },
    "OffreStage": {
        (O.BROUILLON, "publier"): O.PUBLIEE,
        (O.PUBLIEE, "suspendre"): O.SUSPENDUE,
        (O.PUBLIEE, "cloturer"): O.CLOTUREE,
        (O.SUSPENDUE, "publier"): O.PUBLIEE,
        (O.SUSPENDUE, "cloturer"): O.CLOTUREE,
    },
    "Organisme": {
        (G.EN_ATTENTE_VERIFICATION, "valider"): G.VERIFIE,
        (G.EN_ATTENTE_VERIFICATION, "refuser"): G.REFUSE,
    },
    "Entretien": {
        (None, "planifier"): E.PLANIFIE,
        (E.PLANIFIE, "confirmer"): E.CONFIRME,
        (E.PLANIFIE, "annuler"): E.ANNULE,
        (E.CONFIRME, "annuler"): E.ANNULE,
        (E.CONFIRME, "terminer"): E.TERMINE,
    },
    "PropositionPFE": {
        (None, "envoyer"): P.ENVOYEE,
        (P.ENVOYEE, "accepter"): P.ACCEPTEE,
        (P.ENVOYEE, "refuser"): P.REFUSEE,
        (P.ENVOYEE, "expirer"): P.EXPIREE,
    },
    "Signalement": {
        (None, "signaler"): S.OUVERT,
        (S.OUVERT, "traiter"): S.TRAITE,
        (S.OUVERT, "rejeter"): S.REJETE,
    },
    "Compte": {
        (None, "sInscrire"): K.EN_ATTENTE,
        (K.EN_ATTENTE, "verifierEmail"): K.ACTIF,
        (K.ACTIF, "suspendre"): K.SUSPENDU,
        (K.EN_ATTENTE, "suspendre"): K.SUSPENDU,
        (K.SUSPENDU, "reactiver"): K.ACTIF,
    },
}

FINAUX: dict[str, set[str]] = {
    "Candidature": {C.ACCEPTEE, C.REFUSEE, C.RETIREE},
    "OffreStage": {O.CLOTUREE},
    "Organisme": {G.VERIFIE, G.REFUSE},
    "Entretien": {E.ANNULE, E.TERMINE},
    "PropositionPFE": {P.ACCEPTEE, P.REFUSEE, P.EXPIREE},
    "Signalement": {S.TRAITE, S.REJETE},
    "Compte": set(),
}

# French labels of the statuses, for the error messages
LIBELLES: dict[str, str] = {
    "EN_ATTENTE": "en attente", "ACTIF": "actif", "SUSPENDU": "suspendu",
    "EN_ATTENTE_VERIFICATION": "en attente de vérification", "VERIFIE": "vérifié", "REFUSE": "refusé",
    "BROUILLON": "brouillon", "PUBLIEE": "publiée", "SUSPENDUE": "suspendue", "CLOTUREE": "clôturée",
    "PRESELECTIONNEE": "présélectionnée", "ACCEPTEE": "acceptée", "REFUSEE": "refusée", "RETIREE": "retirée",
    "PLANIFIE": "planifié", "CONFIRME": "confirmé", "ANNULE": "annulé", "TERMINE": "terminé",
    "ENVOYEE": "envoyée", "EXPIREE": "expirée", "OUVERT": "ouvert", "TRAITE": "traité", "REJETE": "rejeté",
}
OBJETS: dict[str, str] = {
    "Candidature": "La candidature", "OffreStage": "L'offre", "Organisme": "L'organisme", "Entretien": "L'entretien",
    "PropositionPFE": "La proposition", "Signalement": "Le signalement", "Compte": "Le compte",
}


class ErreurMetier(ValueError):
    """A business rule that refuses the input (date in the past, empty subject...): HTTP 422.
    ``code`` (optional) is a stable identifier the UI and the tests can rely on, e.g. CRENEAUX_NOMBRE."""

    def __init__(self, message: str, code: str | None = None):
        self.code = code
        super().__init__(message)


class TransitionInterdite(Exception):
    """A status change that the state machine does not allow. ``str(e)`` is the French message.
    A guard (``accepter() [entretien terminé]``) gives its own ``message`` and ``code``."""

    def __init__(self, objet: str, statut: str | None, evenement: str, message: str | None = None,
                 code: str | None = None):
        self.objet, self.statut, self.evenement, self.code = objet, statut, evenement, code
        etat = LIBELLES.get(statut or "", statut or "nouveau")
        super().__init__(message or
                         f"{OBJETS.get(objet, objet)} est {etat} : l'action « {evenement} » n'est pas autorisée.")


def detail_erreur(message: str, code: str | None) -> str | dict:
    """The ``detail`` of an error response: the message alone, or {message, code} when the error has a code."""
    return {"message": message, "code": code} if code else message


def suivant(objet: str, statut: str | None, evenement: str) -> str:
    """The next status of ``objet`` after ``evenement``, or ``TransitionInterdite``."""
    nouveau = TRANSITIONS[objet].get((statut, evenement))
    if nouveau is None:
        raise TransitionInterdite(objet, statut, evenement)
    return str(nouveau)


def autorisee(objet: str, statut: str | None, evenement: str) -> bool:
    return (statut, evenement) in TRANSITIONS[objet]


def evenements_possibles(objet: str, statut: str | None) -> list[str]:
    """Events allowed from ``statut`` (used by the UI to show only the buttons that make sense)."""
    return [ev for (st, ev) in TRANSITIONS[objet] if st == statut]
