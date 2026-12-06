"""English versions of the messages the API writes in French (errors, confirmations), for X-Lang: en.

The routes keep raising their French messages; ``traduire`` is applied once, where the answer leaves the
API (exception handlers, the Ok schema). A message without an English version stays in French.
"""
from __future__ import annotations

import re

from app.langue import langue

EXACT: dict[str, str] = {
    # 404
    "CV introuvable": "CV not found",
    "Candidature introuvable": "Application not found",
    "Cette offre n'est pas dans vos favoris": "This offer is not in your favourites",
    "Compte introuvable": "Account not found",
    "Entretien introuvable": "Interview not found",
    "Membre introuvable": "Member not found",
    "Notification introuvable": "Notification not found",
    "Offre introuvable ou non publiée": "Offer not found or not published",
    "Offre introuvable": "Offer not found",
    "Organisme introuvable": "Organisation not found",
    "Profil introuvable": "Profile not found",
    "Proposition introuvable": "Proposal not found",
    "Référentiel inconnu": "Unknown reference list",
    "Signalement introuvable": "Report not found",
    "Élément introuvable": "Item not found",
    "Élément signalé introuvable": "Reported item not found",
    # 400 / 403
    "Lien de réinitialisation invalide, expiré ou déjà utilisé": "Reset link invalid, expired or already used",
    "Lien de vérification invalide ou expiré": "Verification link invalid or expired",
    "Compte non activé : vérifiez votre email": "Account not activated: check your email",
    "Compte suspendu": "Account suspended",
    "Mot de passe incorrect": "Incorrect password",
    # 409
    "Ce CV accompagne une candidature : il est conservé": "This CV is attached to an application: it is kept",
    "Cet email est déjà utilisé": "This email is already in use",
    "Seul un brouillon se supprime : clôturez l'offre": "Only a draft can be deleted: close the offer",
    "Un compte administrateur ne se modère pas ici": "An administrator account is not moderated here",
    "Un compte administrateur ne se supprime pas ici": "An administrator account is not deleted here",
    "Un organisme garde au moins un représentant": "An organisation keeps at least one representative",
    "Vous ne pouvez pas vous retirer vous-même (CU04 pour supprimer votre compte)":
        "You cannot remove yourself (use account deletion instead)",
    "Élément utilisé : il ne se supprime pas": "Item in use: it cannot be deleted",
    "Élément utilisé par des offres ou des CV : il ne se renomme pas": "Item used by offers or CVs: it cannot be renamed",
    "Suspendez l'offre avant de la modifier": "Suspend the offer before editing it",
    # 422
    "Confirmez la suppression définitive": "Confirm the permanent deletion",
    "La somme des deux poids doit être égale à 1": "The two weights must add up to 1",
    "Vous ne pouvez pas signaler votre propre compte": "You cannot report your own account",
    "La sanction « suspendre l'offre » vise une offre": "The “suspend the offer” action applies to an offer",
    "La sanction « suspendre le compte » vise un compte": "The “suspend the account” action applies to an account",
    "Le motif du refus est obligatoire": "The reason for the refusal is required",
    "Le poids doit être compris entre 0 et 1": "The weight must be between 0 and 1",
    "La fin de disponibilité doit suivre le début": "The end of availability must come after the start",
    "Mode de stage inconnu": "Unknown internship mode",
    "La date de l'entretien doit être dans le futur": "The interview date must be in the future",
    "Indiquez un lieu ou un lien de visioconférence": "Give a place or a video call link",
    "Le sujet est obligatoire": "The topic is required",
    # CU24 / CU40 slots, CU52 guard, CU51 invitations
    "Proposez entre 2 et 5 créneaux": "Propose between 2 and 5 slots",
    "Chaque créneau doit être dans le futur": "Every slot must be in the future",
    "Deux créneaux proposés sont identiques": "Two proposed slots are the same",
    "Ce créneau ne fait pas partie des créneaux proposés": "This slot is not one of the proposed slots",
    "Ce créneau est passé : choisissez-en un autre ou déclinez": "This slot has passed: choose another one or decline",
    "L'entretien n'a pas encore eu lieu : il se termine après la date choisie":
        "The interview has not taken place yet: it can be marked as finished after the chosen date",
    "Le candidat s'accepte après un entretien terminé : marquez d'abord son entretien comme terminé.":
        "A candidate is accepted after a finished interview: mark their interview as finished first.",
    "Seule une offre publiée permet d'inviter à postuler": "Only a published offer allows invitations to apply",
    "Ce candidat a déjà postulé à cette offre": "This candidate has already applied to this offer",
    "Ce candidat a déjà une invitation en cours pour cette offre":
        "This candidate already has a pending invitation for this offer",
    "Invitation introuvable": "Invitation not found",
    "Le message est vide": "The message is empty",
    # CU33 admissibility
    "Votre compte n'est pas actif.": "Your account is not active.",
    "Cette offre n'est pas publiée : elle ne reçoit pas de candidature.":
        "This offer is not published: it does not accept applications.",
    "Vous avez déjà déposé une candidature pour cette offre.": "You have already applied to this offer.",
    "Importez un CV avant de postuler.": "Upload a CV before applying.",
    "Ce CV ne vous appartient pas.": "This CV does not belong to you.",
    # AI unavailable: the reasons
    "Analyse IA indisponible": "AI analysis unavailable",
    "le module IA n'a pas répondu à temps": "the AI module did not answer in time",
    "le module IA est injoignable": "the AI module cannot be reached",
    "cette demande n'est pas dans le cache de démonstration du module IA":
        "this request is not in the demo cache of the AI module",
    "ce CV n'est pas dans le cache de démonstration du module IA": "this CV is not in the demo cache of the AI module",
    "le fournisseur IA a échoué": "the AI provider failed",
    "importez d'abord un CV": "upload a CV first",
    "offre absente des recommandations": "offer not in the recommendations",
    "ce candidat n'a pas de recommandation pour cette offre": "this candidate has no recommendation for this offer",
    "CV pas encore analysé": "CV not analysed yet",
    # confirmations (Ok)
    "Élément supprimé": "Item deleted",
    "Session terminée": "Signed out",
    "Votre email est déjà vérifié : vous pouvez vous connecter": "Your email is already verified: you can sign in",
    "Email vérifié : vous pouvez vous connecter": "Email verified: you can sign in",
    "Mot de passe modifié : vous pouvez vous connecter": "Password changed: you can sign in",
    "Compte et données supprimés": "Account and data deleted",
    "CV supprimé": "CV deleted",
    "Offre retirée des favoris": "Offer removed from favourites",
    "Représentant retiré": "Representative removed",
    "Brouillon supprimé": "Draft deleted",
}

OBJETS_EN = {"Candidature": "The application", "OffreStage": "The offer", "Organisme": "The organisation",
             "Entretien": "The interview", "PropositionPFE": "The proposal", "Signalement": "The report",
             "Compte": "The account"}
ETATS_EN = {
    "EN_ATTENTE": "pending", "ACTIF": "active", "SUSPENDU": "suspended", "EN_ATTENTE_VERIFICATION": "awaiting verification",
    "VERIFIE": "verified", "REFUSE": "refused", "BROUILLON": "a draft", "PUBLIEE": "published", "SUSPENDUE": "suspended",
    "CLOTUREE": "closed", "PRESELECTIONNEE": "shortlisted", "ACCEPTEE": "accepted", "REFUSEE": "declined",
    "RETIREE": "withdrawn", "PLANIFIE": "planned", "CONFIRME": "confirmed", "ANNULE": "cancelled", "TERMINE": "over",
    "ENVOYEE": "sent", "EXPIREE": "expired", "OUVERT": "open", "TRAITE": "handled", "REJETE": "dismissed",
}

PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"^Domaine inconnu : (.+) \(l'administrateur gère la liste\)$"),
     r"Unknown field: \1 (the administrator manages the list)"),
    (re.compile(r"^Ville inconnue : (.+) \(l'administrateur gère la liste\)$"),
     r"Unknown city: \1 (the administrator manages the list)"),
    (re.compile(r"^Le PDF est illisible : (.+)$"), r"The PDF cannot be read: \1"),
    (re.compile(r"^Le fichier doit être un PDF de (\d+) Mo au plus$"), r"The file must be a PDF of \1 MB at most"),
    (re.compile(r"^« (.+) » existe déjà$"), r"“\1” already exists"),
    (re.compile(r"^La date limite de candidature \((.+)\) est dépassée\.$"), r"The application deadline (\1) has passed."),
    (re.compile(r"^Analyse IA indisponible : (.+)$"), r"AI analysis unavailable: \1"),
]

OBJETS_FR_EN = {"La candidature": "The application", "L'offre": "The offer", "L'organisme": "The organisation",
                "L'entretien": "The interview", "La proposition": "The proposal", "Le signalement": "The report",
                "Le compte": "The account"}
_TRANSITION = re.compile(r"^(.+?) est (.+?) : l'action « (.+?) » n'est pas autorisée\.\s*(.*)$")


def _transition(message: str) -> str | None:
    """'L'offre est publiée : l'action « modifier » n'est pas autorisée.' in English."""
    m = _TRANSITION.match(message)
    if not m:
        return None
    from app.etats import LIBELLES
    objet, etat, evenement, reste = m.groups()
    code = next((k for k, v in LIBELLES.items() if v == etat), None)
    etat_en = ETATS_EN.get(code, etat) if code else ("new" if etat == "nouveau" else etat)
    reste = {"Suspendez-la d'abord pour la modifier.": "Suspend it first to edit it."}.get(reste, reste)
    return f"{OBJETS_FR_EN.get(objet, objet)} is {etat_en}: the action “{evenement}” is not allowed. {reste}".strip()


def traduire(message: str | None) -> str | None:
    """The English version of an API message when the request is in English, else the message itself."""
    if not message or langue() != "en":
        return message
    if message in EXACT:
        return EXACT[message]
    for pattern, repl in PATTERNS:
        if pattern.match(message):
            return pattern.sub(repl, message)
    if (t := _transition(message)) is not None:
        return t
    #"<transition message> Suspendez-la d'abord pour la modifier." and similar: translate the known parts
    for fr, en in EXACT.items():
        if fr in message:
            message = message.replace(fr, en)
    return message


def traduire_detail(detail):
    """An HTTPException detail: a string, {"message": ...} or a list of {"message": ...}."""
    if isinstance(detail, str):
        return traduire(detail)
    if isinstance(detail, dict):
        out = dict(detail)
        if "message" in out:
            out["message"] = traduire(out["message"])
        if isinstance(out.get("echecs"), list):  # CU33: one message per failed check, joined in "message"
            out["echecs"] = traduire_detail(out["echecs"])
            if "message" in out and langue() == "en":
                out["message"] = " ".join(x.get("message") or "" for x in out["echecs"])
        return out
    if isinstance(detail, list):
        return [traduire_detail(d) for d in detail]
    return detail


# Notifications saved before they carried an English text (notification.message_en is empty)
_D = {"présélectionnée": "shortlisted", "acceptée": "accepted", "refusée": "declined", "accepté": "accepted",
      "refusé": "declined", "traité": "handled", "rejeté": "dismissed",
      "par l'administrateur": "the administrator", "par l'organisme": "the organisation"}
NOTIFICATIONS: list[tuple[re.Pattern, object]] = [
    (re.compile(r"^Nouvelle candidature de (.+) pour « (.+) »$"), r"New application from \1 for “\2”"),
    (re.compile(r"^(.+) a retiré sa candidature pour « (.+) »$"), r"\1 withdrew their application for “\2”"),
    (re.compile(r"^Votre candidature pour « (.+) » chez (.+?) a été (présélectionnée|acceptée|refusée)(?: : (.*))?$"),
     lambda m: f"Your application for “{m[1]}” at {m[2]} was {_D[m[3]]}" + (f": {m[4]}" if m[4] else "")),
    (re.compile(r"^L'offre « (.+) » est suspendue (par l'administrateur|par l'organisme) : votre candidature est conservée$"),
     lambda m: f"The offer “{m[1]}” was suspended by {_D[m[2]]}: your application is kept"),
    (re.compile(r"^Votre offre « (.+) » a été suspendue par l'administrateur$"),
     r"Your offer “\1” was suspended by the administrator"),
    (re.compile(r"^L'offre « (.+) » est clôturée : votre candidature n'a pas été retenue$"),
     r"The offer “\1” is closed: your application was not selected"),
    (re.compile(r"^L'offre « (.+) » est clôturée : votre candidature reste examinée$"),
     r"The offer “\1” is closed: your application is still being reviewed"),
    (re.compile(r"^(.+) vous propose un entretien pour « (.+) » le (.+) \((.+)\)\. Merci de le confirmer\.$"),
     r"\1 invites you to an interview for “\2” on \3 (\4). Please confirm it."),
    (re.compile(r"^(.+) a confirmé l'entretien du (.+) pour « (.+) »$"), r"\1 confirmed the interview of \2 for “\3”"),
    (re.compile(r"^(.+) a annulé l'entretien du (.+) pour « (.+) »$"), r"\1 cancelled the interview of \2 for “\3”"),
    (re.compile(r"^L'entretien du (.+) pour « (.+) » est terminé : la décision suit$"),
     r"The interview of \1 for “\2” is over: the decision will follow"),
    (re.compile(r"^(.+) vous propose un sujet de PFE pour « (.+) »\. Répondez avant le (.+)\.$"),
     r"\1 offers you a PFE topic for “\2”. Please answer before \3."),
    (re.compile(r"^(.+) a (accepté|refusé) la proposition de PFE pour « (.+) »$"),
     lambda m: f"{m[1]} {_D[m[2]]} the PFE proposal for “{m[3]}”"),
    (re.compile(r"^La proposition de PFE à (.+) a expiré sans réponse$"),
     r"The PFE proposal to \1 expired without an answer"),
    (re.compile(r"^Message de (.+?) sur « (.+) » : (.*)$", re.S), r"Message from \1 about “\2”: \3"),
    (re.compile(r"^Votre organisme (.+) est vérifié : vous pouvez publier vos offres$"),
     r"Your organisation \1 is verified: you can publish your offers"),
    (re.compile(r"^La vérification de votre organisme (.+?) est refusée : (.*)$"),
     r"The verification of your organisation \1 was refused: \2"),
    (re.compile(r"^Nouvel organisme à vérifier : (.+)$"), r"New organisation to verify: \1"),
    (re.compile(r"^Nouveau signalement \((.+?)\) : (.*)$", re.S), lambda m: f"New report ({cible_en(m[1])}): {m[2]}"),
    (re.compile(r"^Votre signalement a été (traité|rejeté) : (.*)$", re.S),
     lambda m: f"Your report was {_D[m[1]]}: {m[2]}"),
    (re.compile(r"^Votre compte a été réactivé par l'administrateur$"), "Your account was reactivated by the administrator"),
]


def cible_en(libelle: str) -> str:
    """'offre « X »' -> 'offer “X”' (the reported item of a report)."""
    premier, _, reste = libelle.partition(" ")
    mot = {"offre": "offer", "organisme": "organisation", "compte": "account"}.get(premier, premier)
    return f"{mot} {reste.replace('« ', '“').replace(' »', '”')}".strip()


def notification_en(message: str) -> str | None:
    """The English text of a French notification (None when no template matches)."""
    for pattern, repl in NOTIFICATIONS:
        m = pattern.match(message)
        if m:
            return repl(m) if callable(repl) else m.expand(repl)
    return None
