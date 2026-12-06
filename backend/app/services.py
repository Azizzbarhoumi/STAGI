"""Controllers of the design sequences (section 5.2): call the entity methods, then notify (CU35).

Each function changes the state through the entities (which check the transitions), adds the
notifications to the same transaction and leaves the commit to the route.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import ai_service
from app.etats import StatutCandidature, StatutOffre, StatutProposition, TypeNotification as T
from app.models import (
    CV, Administrateur, Candidature, Entretien, Etudiant, Message, OffreStage, Organisme, PropositionPFE,
    RepresentantOrganisme, Signalement, Utilisateur, now,
)
from app.notify import Texte, notifier, notifier_admins
from app.regles import AUTO_REFUSE_ON_CLOSE, Echec, candidatures_en_cours, recevabilite


def _date(d: datetime, lang: str = "fr") -> str:
    """'10 déc. 2026, 10:00' (or '10 Dec 2026, 10:00') in Africa/Tunis time (the notifications are read in Tunisia)."""
    from app.dates import format_tunis
    return format_tunis(d, lang)


def representants(org: Organisme) -> list[Utilisateur]:
    return [r.utilisateur for r in org.representants]


def notifier_organisme(db: Session, org: Organisme, type_: T, message: Texte, lien: str) -> None:
    for u in representants(org):
        notifier(db, u, type_, message, lien)


class NonRecevable(Exception):
    def __init__(self, echecs: list[Echec]):
        self.echecs = echecs
        super().__init__(" ".join(e.message for e in echecs))


# --- CU13 Déposer une candidature ------------------------------------------------------------------
def deposer_candidature(db: Session, et: Etudiant, offre: OffreStage, cv: CV | None, lettre: str | None) -> Candidature:
    echecs = recevabilite(et, offre, cv)                       # CU33
    if echecs:
        raise NonRecevable(echecs)
    c = et.deposerCandidature(offre, cv, (lettre or "").strip() or None)
    db.add(c)
    db.flush()
    ai_service.score_candidature(db, c)                         # ScoreMatching.calculer(cv, offre)
    invitation = invitation_en_cours(db, et, offre)             # CU51: applying answers the invitation
    if invitation is not None:
        invitation.accepter()
    notifier_organisme(db, offre.organisme, T.CANDIDATURE,      # CU35
                       (f"Nouvelle candidature de {et.prenom} {et.nom} pour « {offre.titre} »"
                        + (" (suite à votre invitation)" if invitation else ""),
                        f"New application from {et.prenom} {et.nom} for “{offre.titre}”"
                        + (" (after your invitation)" if invitation else "")),
                       f"/organisme/candidatures/{c.id}")
    return c


# --- CU15 Retirer une candidature -----------------------------------------------------------------------
def retirer_candidature(db: Session, et: Etudiant, c: Candidature) -> None:
    et.retirerCandidature(c)
    for e in c.entretiens:
        if e.statut in ("PLANIFIE", "CONFIRME"):
            e.annuler("etudiant")
    notifier_organisme(db, c.offre.organisme, T.CANDIDATURE,
                       (f"{et.prenom} {et.nom} a retiré sa candidature pour « {c.offre.titre} »",
                        f"{et.prenom} {et.nom} withdrew their application for “{c.offre.titre}”"),
                       f"/organisme/candidatures/{c.id}")


# --- CU49 / CU50 / CU52 Décider ---------------------------------------------------------------------------
TEXTE_DECISION = {"PRESELECTIONNEE": "présélectionnée", "ACCEPTEE": "acceptée", "REFUSEE": "refusée"}
TEXT_DECISION = {"PRESELECTIONNEE": "shortlisted", "ACCEPTEE": "accepted", "REFUSEE": "declined"}


def decider(db: Session, rep: RepresentantOrganisme, c: Candidature, decision: str, commentaire: str | None) -> None:
    rep.decider(c, decision)
    type_ = T.PRESELECTION if decision == StatutCandidature.PRESELECTIONNEE else T.DECISION
    msg = (f"Votre candidature pour « {c.offre.titre} » chez {c.offre.organisme.raison_sociale} "
           f"a été {TEXTE_DECISION[decision]}")
    msg_en = f"Your application for “{c.offre.titre}” at {c.offre.organisme.raison_sociale} was {TEXT_DECISION[decision]}"
    if commentaire and commentaire.strip():
        msg += f" : {commentaire.strip()}"
        msg_en += f": {commentaire.strip()}"
    notifier(db, c.etudiant.utilisateur, type_, (msg, msg_en), f"/etudiant/candidatures/{c.id}")


# --- CU44 Publier, suspendre, CU47 clôturer -----------------------------------------------------------------
def publier_offre(db: Session, rep: RepresentantOrganisme, o: OffreStage) -> None:
    rep.publierOffre(o)  # checks VERIFIE and the mandatory fields; CU34 runs after the commit


def suspendre_offre(db: Session, o: OffreStage, par_admin: bool = False) -> None:
    o.suspendre()
    qui = "par l'administrateur" if par_admin else "par l'organisme"
    who = "the administrator" if par_admin else "the organisation"
    for c in candidatures_en_cours(o):
        notifier(db, c.etudiant.utilisateur, T.CANDIDATURE,
                 (f"L'offre « {o.titre} » est suspendue {qui} : votre candidature est conservée",
                  f"The offer “{o.titre}” was suspended by {who}: your application is kept"),
                 f"/etudiant/candidatures/{c.id}")
    if par_admin:
        notifier_organisme(db, o.organisme, T.CANDIDATURE,
                           (f"Votre offre « {o.titre} » a été suspendue par l'administrateur",
                            f"Your offer “{o.titre}” was suspended by the administrator"), f"/organisme/offres/{o.id}")


def cloturer_offre(db: Session, o: OffreStage) -> int:
    """Close the offer; pending applications are refused (AUTO_REFUSE_ON_CLOSE). Returns how many."""
    o.cloturer()
    refusees = 0
    for c in candidatures_en_cours(o):
        if AUTO_REFUSE_ON_CLOSE and c.statut == StatutCandidature.EN_ATTENTE:
            c.refuserSurCloture()
            refusees += 1
            notifier(db, c.etudiant.utilisateur, T.DECISION,
                     (f"L'offre « {o.titre} » est clôturée : votre candidature n'a pas été retenue",
                      f"The offer “{o.titre}” is closed: your application was not selected"),
                     f"/etudiant/candidatures/{c.id}")
        else:
            notifier(db, c.etudiant.utilisateur, T.CANDIDATURE,
                     (f"L'offre « {o.titre} » est clôturée : votre candidature reste examinée",
                      f"The offer “{o.titre}” is closed: your application is still being reviewed"),
                     f"/etudiant/candidatures/{c.id}")
    return refusees


# --- CU24 Demander et planifier un entretien, CU39 / CU40 côté étudiant --------------------------------------
def planifier_entretien(db: Session, rep: RepresentantOrganisme, c: Candidature, creneaux: list[datetime],
                        lieu: str | None, lien: str | None, commentaire: str | None) -> Entretien:
    e = rep.planifierEntretien(c, creneaux, (lieu or "").strip() or None, (lien or "").strip() or None,
                               (commentaire or "").strip() or None)
    ou, n = e.lieu or e.lien, len(e.liste_creneaux)
    notifier(db, c.etudiant.utilisateur, T.ENTRETIEN,
             (f"{rep.organisme.raison_sociale} vous propose un entretien pour « {c.offre.titre} » ({ou}) : "
              f"{n} créneaux, à partir du {_date(e.date_heure)}. Choisissez-en un.",
              f"{rep.organisme.raison_sociale} invites you to an interview for “{c.offre.titre}” ({ou}): "
              f"{n} slots, from {_date(e.date_heure, 'en')}. Please choose one."), "/etudiant/entretiens")
    return e


def confirmer_entretien(db: Session, et: Etudiant, e: Entretien, creneau: datetime) -> None:
    """CU40: the student chooses one of the slots, the organisme is notified."""
    et.confirmerEntretien(e, creneau)
    c = e.candidature
    notifier_organisme(db, c.offre.organisme, T.ENTRETIEN,
                       (f"{et.prenom} {et.nom} a choisi le créneau du {_date(e.date_heure)} pour l'entretien "
                        f"« {c.offre.titre} »",
                        f"{et.prenom} {et.nom} chose the slot of {_date(e.date_heure, 'en')} for the interview "
                        f"“{c.offre.titre}”"),
                       f"/organisme/candidatures/{c.id}")


def decliner_creneaux(db: Session, et: Etudiant, e: Entretien) -> None:
    """CU40: none of the slots suits the student; the interview is cancelled and the organisme notified."""
    e.declinerCreneaux()
    c = e.candidature
    notifier_organisme(db, c.offre.organisme, T.ENTRETIEN,
                       (f"{et.prenom} {et.nom} a décliné les créneaux proposés pour « {c.offre.titre} » : "
                        f"l'entretien est annulé, proposez d'autres créneaux",
                        f"{et.prenom} {et.nom} declined the proposed slots for “{c.offre.titre}”: "
                        f"the interview is cancelled, propose other slots"),
                       f"/organisme/candidatures/{c.id}")


def annuler_entretien(db: Session, e: Entretien, par: str) -> None:
    e.annuler(par)
    c = e.candidature
    if par == "etudiant":
        notifier_organisme(db, c.offre.organisme, T.ENTRETIEN,
                           (f"{c.etudiant.prenom} {c.etudiant.nom} a annulé l'entretien du {_date(e.date_heure)} "
                            f"pour « {c.offre.titre} »",
                            f"{c.etudiant.prenom} {c.etudiant.nom} cancelled the interview of "
                            f"{_date(e.date_heure, 'en')} for “{c.offre.titre}”"), f"/organisme/candidatures/{c.id}")
    else:
        notifier(db, c.etudiant.utilisateur, T.ENTRETIEN,
                 (f"{c.offre.organisme.raison_sociale} a annulé l'entretien du {_date(e.date_heure)} "
                  f"pour « {c.offre.titre} »",
                  f"{c.offre.organisme.raison_sociale} cancelled the interview of {_date(e.date_heure, 'en')} "
                  f"for “{c.offre.titre}”"), "/etudiant/entretiens")


def terminer_entretien(db: Session, e: Entretien) -> None:
    e.terminer()
    c = e.candidature
    notifier(db, c.etudiant.utilisateur, T.ENTRETIEN,
             (f"L'entretien du {_date(e.date_heure)} pour « {c.offre.titre} » est terminé : la décision suit",
              f"The interview of {_date(e.date_heure, 'en')} for “{c.offre.titre}” is over: the decision will follow"),
             f"/etudiant/candidatures/{c.id}")


# --- CU52 (suite) / CU41 / CU16 Proposition de PFE ------------------------------------------------------------------------
def envoyer_proposition(db: Session, rep: RepresentantOrganisme, c: Candidature, sujet: str) -> PropositionPFE:
    p = rep.envoyerProposition(c, sujet)
    notifier(db, c.etudiant.utilisateur, T.PROPOSITION,
             (f"{rep.organisme.raison_sociale} vous propose un sujet de PFE pour « {c.offre.titre} ». "
              f"Répondez avant le {_date(p.date_expiration)}.",
              f"{rep.organisme.raison_sociale} offers you a PFE topic for “{c.offre.titre}”. "
              f"Please answer before {_date(p.date_expiration, 'en')}."), "/etudiant/propositions")
    return p


def repondre_proposition(db: Session, et: Etudiant, p: PropositionPFE, accepte: bool) -> None:
    et.repondreProposition(p, accepte)
    c = p.candidature
    mot = "accepté" if accepte else "refusé"
    word = "accepted" if accepte else "declined"
    notifier_organisme(db, c.offre.organisme, T.PROPOSITION,
                       (f"{et.prenom} {et.nom} a {mot} la proposition de PFE pour « {c.offre.titre} »",
                        f"{et.prenom} {et.nom} {word} the PFE proposal for “{c.offre.titre}”"),
                       f"/organisme/candidatures/{c.id}")


def expirer_propositions(db: Session, propositions: list[PropositionPFE]) -> None:
    """Lazy expiry: an ENVOYEE proposition past its date becomes EXPIREE when it is read."""
    for p in propositions:
        if p.estExpiree() and p.type == "INVITATION":
            p.expirer()
            notifier_organisme(db, p.offre.organisme, T.PROPOSITION,
                               (f"L'invitation à postuler de {p.etudiant.prenom} {p.etudiant.nom} pour "
                                f"« {p.offre.titre} » a expiré sans réponse",
                                f"The invitation to apply sent to {p.etudiant.prenom} {p.etudiant.nom} for "
                                f"“{p.offre.titre}” expired without an answer"),
                               f"/organisme/offres/{p.offre_id}/recommandes")
        elif p.estExpiree():
            p.expirer()
            c = p.candidature
            notifier_organisme(db, c.offre.organisme, T.PROPOSITION,
                               (f"La proposition de PFE à {c.etudiant.prenom} {c.etudiant.nom} a expiré sans réponse",
                                f"The PFE proposal to {c.etudiant.prenom} {c.etudiant.nom} expired without an answer"),
                               f"/organisme/candidatures/{c.id}")


# --- CU51 Inviter à postuler, CU41 / CU16 côté étudiant -----------------------------------------------------
def invitations_de(db: Session, et: Etudiant, offre: OffreStage) -> list[PropositionPFE]:
    return list(db.scalars(select(PropositionPFE).where(
        PropositionPFE.type == "INVITATION", PropositionPFE.etudiant_id == et.id, PropositionPFE.offre_id == offre.id)))


def invitation_en_cours(db: Session, et: Etudiant, offre: OffreStage) -> PropositionPFE | None:
    return next((p for p in invitations_de(db, et, offre)
                 if p.statut == StatutProposition.ENVOYEE and not p.estExpiree()), None)


def inviter(db: Session, rep: RepresentantOrganisme, et: Etudiant, offre: OffreStage, message: str | None) -> PropositionPFE:
    p = PropositionPFE.inviter(et, offre, message, invitations_de(db, et, offre))
    db.add(p)
    db.flush()
    org = rep.organisme.raison_sociale
    notifier(db, et.utilisateur, T.PROPOSITION,
             (f"{org} vous invite à postuler à « {offre.titre} ». Répondez avant le {_date(p.date_expiration)}.",
              f"{org} invites you to apply to “{offre.titre}”. Please answer before {_date(p.date_expiration, 'en')}."),
             "/etudiant/propositions")
    return p


def decliner_invitation(db: Session, et: Etudiant, p: PropositionPFE) -> None:
    et.repondreProposition(p, False)
    notifier_organisme(db, p.offre.organisme, T.PROPOSITION,
                       (f"{et.prenom} {et.nom} a décliné votre invitation à postuler à « {p.offre.titre} »",
                        f"{et.prenom} {et.nom} declined your invitation to apply to “{p.offre.titre}”"),
                       f"/organisme/offres/{p.offre_id}/recommandes")


# --- CU26 Messages -----------------------------------------------------------------------------------------
def envoyer_message(db: Session, auteur: Utilisateur, c: Candidature, contenu: str) -> Message:
    m = Message.envoyer(c, auteur, contenu)
    extrait = m.contenu if len(m.contenu) <= 80 else m.contenu[:77] + "…"
    if auteur.role == "etudiant":
        notifier_organisme(db, c.offre.organisme, T.MESSAGE,
                           (f"Message de {auteur.nom_affiche} sur « {c.offre.titre} » : {extrait}",
                            f"Message from {auteur.nom_affiche} about “{c.offre.titre}”: {extrait}"),
                           f"/organisme/candidatures/{c.id}")
    else:
        notifier(db, c.etudiant.utilisateur, T.MESSAGE,
                 (f"Message de {c.offre.organisme.raison_sociale} sur « {c.offre.titre} » : {extrait}",
                  f"Message from {c.offre.organisme.raison_sociale} about “{c.offre.titre}”: {extrait}"),
                 f"/etudiant/candidatures/{c.id}")
    return m


# --- CU29 Vérifier les organismes --------------------------------------------------------------------------
def verifier_organisme(db: Session, admin: Administrateur, org: Organisme, valide: bool, motif: str | None) -> None:
    admin.verifierOrganisme(org, valide, motif)
    if valide:
        msg = (f"Votre organisme {org.raison_sociale} est vérifié : vous pouvez publier vos offres",
               f"Your organisation {org.raison_sociale} is verified: you can publish your offers")
    else:
        msg = (f"La vérification de votre organisme {org.raison_sociale} est refusée : {org.motif_refus}",
               f"The verification of your organisation {org.raison_sociale} was refused: {org.motif_refus}")
    notifier_organisme(db, org, T.VALIDATION_ORGANISME, msg, "/organisme/profil")


def organisme_inscrit(db: Session, org: Organisme) -> None:
    notifier_admins(db, T.VALIDATION_ORGANISME, (f"Nouvel organisme à vérifier : {org.raison_sociale}",
                                                 f"New organisation to verify: {org.raison_sociale}"),
                    "/admin/organismes")


# --- CU28 / CU30 Signalements et comptes -------------------------------------------------------------------
def signaler(db: Session, auteur: Utilisateur, cible_type: str, cible_id: int, motif: str, libelle: str) -> Signalement:
    from app.traduction import cible_en
    s = Signalement(auteur=auteur, cible_type=cible_type, cible_id=cible_id, motif=motif.strip())
    db.add(s)
    notifier_admins(db, T.MODERATION, (f"Nouveau signalement ({libelle}) : {motif.strip()[:80]}",
                                       f"New report ({cible_en(libelle)}): {motif.strip()[:80]}"), "/admin/signalements")
    return s


def traiter_signalement(db: Session, admin: Administrateur, s: Signalement, fonde: bool, decision: str) -> None:
    admin.modererSignalement(s, decision, fonde)
    if s.auteur is not None:
        mot = "traité" if fonde else "rejeté"
        word = "handled" if fonde else "dismissed"
        notifier(db, s.auteur, T.MODERATION, (f"Votre signalement a été {mot} : {decision}",
                                              f"Your report was {word}: {decision}"), None)


def suspendre_compte(db: Session, u: Utilisateur, motif: str | None = None) -> None:
    u.suspendre()
    u.seDeconnecter()


def reactiver_compte(db: Session, u: Utilisateur) -> None:
    u.reactiver()
    notifier(db, u, T.MODERATION, ("Votre compte a été réactivé par l'administrateur",
                                   "Your account was reactivated by the administrator"), None)


def offre_modifiable_message(o: OffreStage) -> str | None:
    if o.statut == StatutOffre.PUBLIEE:
        return "Suspendez l'offre avant de la modifier"
    return None


def date_maintenant() -> datetime:
    return now()
