"""Controllers of the design sequences (section 5.2): call the entity methods, then notify (CU35).

Each function changes the state through the entities (which check the transitions), adds the
notifications to the same transaction and leaves the commit to the route.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app import ai_service
from app.etats import StatutCandidature, StatutOffre, TypeNotification as T
from app.models import (
    CV, Administrateur, Candidature, Entretien, Etudiant, Message, OffreStage, Organisme, PropositionPFE,
    RepresentantOrganisme, Signalement, Utilisateur, now,
)
from app.notify import notifier, notifier_admins
from app.regles import AUTO_REFUSE_ON_CLOSE, Echec, candidatures_en_cours, recevabilite


def _date(d: datetime) -> str:
    """'10 déc. 2026, 10:00' in Africa/Tunis time (the notifications are read in Tunisia)."""
    from app.dates import format_tunis
    return format_tunis(d)


def representants(org: Organisme) -> list[Utilisateur]:
    return [r.utilisateur for r in org.representants]


def notifier_organisme(db: Session, org: Organisme, type_: T, message: str, lien: str) -> None:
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
    notifier_organisme(db, offre.organisme, T.CANDIDATURE,      # CU35
                       f"Nouvelle candidature de {et.prenom} {et.nom} pour « {offre.titre} »",
                       f"/organisme/candidatures/{c.id}")
    return c


# --- CU15 Retirer une candidature -----------------------------------------------------------------------
def retirer_candidature(db: Session, et: Etudiant, c: Candidature) -> None:
    et.retirerCandidature(c)
    for e in c.entretiens:
        if e.statut in ("PLANIFIE", "CONFIRME"):
            e.annuler("etudiant")
    notifier_organisme(db, c.offre.organisme, T.CANDIDATURE,
                       f"{et.prenom} {et.nom} a retiré sa candidature pour « {c.offre.titre} »",
                       f"/organisme/candidatures/{c.id}")


# --- CU23 Examiner et décider ---------------------------------------------------------------------------
TEXTE_DECISION = {"PRESELECTIONNEE": "présélectionnée", "ACCEPTEE": "acceptée", "REFUSEE": "refusée"}


def decider(db: Session, rep: RepresentantOrganisme, c: Candidature, decision: str, commentaire: str | None) -> None:
    rep.decider(c, decision)
    type_ = T.PRESELECTION if decision == StatutCandidature.PRESELECTIONNEE else T.DECISION
    msg = (f"Votre candidature pour « {c.offre.titre} » chez {c.offre.organisme.raison_sociale} "
           f"a été {TEXTE_DECISION[decision]}")
    if commentaire and commentaire.strip():
        msg += f" : {commentaire.strip()}"
    notifier(db, c.etudiant.utilisateur, type_, msg, f"/etudiant/candidatures/{c.id}")


# --- CU20 Publier, suspendre, clôturer -----------------------------------------------------------------
def publier_offre(db: Session, rep: RepresentantOrganisme, o: OffreStage) -> None:
    rep.publierOffre(o)  # checks VERIFIE and the mandatory fields; CU34 runs after the commit


def suspendre_offre(db: Session, o: OffreStage, par_admin: bool = False) -> None:
    o.suspendre()
    qui = "par l'administrateur" if par_admin else "par l'organisme"
    for c in candidatures_en_cours(o):
        notifier(db, c.etudiant.utilisateur, T.CANDIDATURE,
                 f"L'offre « {o.titre} » est suspendue {qui} : votre candidature est conservée",
                 f"/etudiant/candidatures/{c.id}")
    if par_admin:
        notifier_organisme(db, o.organisme, T.CANDIDATURE,
                           f"Votre offre « {o.titre} » a été suspendue par l'administrateur", f"/organisme/offres/{o.id}")


def cloturer_offre(db: Session, o: OffreStage) -> int:
    """Close the offer; pending applications are refused (AUTO_REFUSE_ON_CLOSE). Returns how many."""
    o.cloturer()
    refusees = 0
    for c in candidatures_en_cours(o):
        if AUTO_REFUSE_ON_CLOSE and c.statut == StatutCandidature.EN_ATTENTE:
            c.refuserSurCloture()
            refusees += 1
            notifier(db, c.etudiant.utilisateur, T.DECISION,
                     f"L'offre « {o.titre} » est clôturée : votre candidature n'a pas été retenue",
                     f"/etudiant/candidatures/{c.id}")
        else:
            notifier(db, c.etudiant.utilisateur, T.CANDIDATURE,
                     f"L'offre « {o.titre} » est clôturée : votre candidature reste examinée",
                     f"/etudiant/candidatures/{c.id}")
    return refusees


# --- CU24 Entretiens ----------------------------------------------------------------------------------------
def planifier_entretien(db: Session, rep: RepresentantOrganisme, c: Candidature, date_heure: datetime,
                        lieu: str | None, lien: str | None, commentaire: str | None) -> Entretien:
    e = rep.planifierEntretien(c, date_heure, (lieu or "").strip() or None, (lien or "").strip() or None,
                               (commentaire or "").strip() or None)
    ou = e.lieu or e.lien
    notifier(db, c.etudiant.utilisateur, T.ENTRETIEN,
             f"{rep.organisme.raison_sociale} vous propose un entretien pour « {c.offre.titre} » le "
             f"{_date(e.date_heure)} ({ou}). Merci de le confirmer.", "/etudiant/entretiens")
    return e


def confirmer_entretien(db: Session, et: Etudiant, e: Entretien) -> None:
    et.confirmerEntretien(e)
    c = e.candidature
    notifier_organisme(db, c.offre.organisme, T.ENTRETIEN,
                       f"{et.prenom} {et.nom} a confirmé l'entretien du {_date(e.date_heure)} pour « {c.offre.titre} »",
                       f"/organisme/candidatures/{c.id}")


def annuler_entretien(db: Session, e: Entretien, par: str) -> None:
    e.annuler(par)
    c = e.candidature
    if par == "etudiant":
        notifier_organisme(db, c.offre.organisme, T.ENTRETIEN,
                           f"{c.etudiant.prenom} {c.etudiant.nom} a annulé l'entretien du {_date(e.date_heure)} "
                           f"pour « {c.offre.titre} »", f"/organisme/candidatures/{c.id}")
    else:
        notifier(db, c.etudiant.utilisateur, T.ENTRETIEN,
                 f"{c.offre.organisme.raison_sociale} a annulé l'entretien du {_date(e.date_heure)} "
                 f"pour « {c.offre.titre} »", "/etudiant/entretiens")


def terminer_entretien(db: Session, e: Entretien) -> None:
    e.terminer()
    c = e.candidature
    notifier(db, c.etudiant.utilisateur, T.ENTRETIEN,
             f"L'entretien du {_date(e.date_heure)} pour « {c.offre.titre} » est terminé : la décision suit",
             f"/etudiant/candidatures/{c.id}")


# --- CU25 / CU16 Proposition de PFE ------------------------------------------------------------------------
def envoyer_proposition(db: Session, rep: RepresentantOrganisme, c: Candidature, sujet: str) -> PropositionPFE:
    p = rep.envoyerProposition(c, sujet)
    notifier(db, c.etudiant.utilisateur, T.PROPOSITION,
             f"{rep.organisme.raison_sociale} vous propose un sujet de PFE pour « {c.offre.titre} ». "
             f"Répondez avant le {_date(p.date_expiration)}.", "/etudiant/propositions")
    return p


def repondre_proposition(db: Session, et: Etudiant, p: PropositionPFE, accepte: bool) -> None:
    et.repondreProposition(p, accepte)
    c = p.candidature
    mot = "accepté" if accepte else "refusé"
    notifier_organisme(db, c.offre.organisme, T.PROPOSITION,
                       f"{et.prenom} {et.nom} a {mot} la proposition de PFE pour « {c.offre.titre} »",
                       f"/organisme/candidatures/{c.id}")


def expirer_propositions(db: Session, propositions: list[PropositionPFE]) -> None:
    """Lazy expiry: an ENVOYEE proposition past its date becomes EXPIREE when it is read."""
    for p in propositions:
        if p.estExpiree():
            p.expirer()
            c = p.candidature
            notifier_organisme(db, c.offre.organisme, T.PROPOSITION,
                               f"La proposition de PFE à {c.etudiant.prenom} {c.etudiant.nom} a expiré sans réponse",
                               f"/organisme/candidatures/{c.id}")


# --- CU26 Messages -----------------------------------------------------------------------------------------
def envoyer_message(db: Session, auteur: Utilisateur, c: Candidature, contenu: str) -> Message:
    m = Message.envoyer(c, auteur, contenu)
    extrait = m.contenu if len(m.contenu) <= 80 else m.contenu[:77] + "…"
    if auteur.role == "etudiant":
        notifier_organisme(db, c.offre.organisme, T.MESSAGE,
                           f"Message de {auteur.nom_affiche} sur « {c.offre.titre} » : {extrait}",
                           f"/organisme/candidatures/{c.id}")
    else:
        notifier(db, c.etudiant.utilisateur, T.MESSAGE,
                 f"Message de {c.offre.organisme.raison_sociale} sur « {c.offre.titre} » : {extrait}",
                 f"/etudiant/candidatures/{c.id}")
    return m


# --- CU29 Vérifier les organismes --------------------------------------------------------------------------
def verifier_organisme(db: Session, admin: Administrateur, org: Organisme, valide: bool, motif: str | None) -> None:
    admin.verifierOrganisme(org, valide, motif)
    if valide:
        msg = f"Votre organisme {org.raison_sociale} est vérifié : vous pouvez publier vos offres"
    else:
        msg = f"La vérification de votre organisme {org.raison_sociale} est refusée : {org.motif_refus}"
    notifier_organisme(db, org, T.VALIDATION_ORGANISME, msg, "/organisme/profil")


def organisme_inscrit(db: Session, org: Organisme) -> None:
    notifier_admins(db, T.VALIDATION_ORGANISME, f"Nouvel organisme à vérifier : {org.raison_sociale}",
                    "/admin/organismes")


# --- CU28 / CU30 Signalements et comptes -------------------------------------------------------------------
def signaler(db: Session, auteur: Utilisateur, cible_type: str, cible_id: int, motif: str, libelle: str) -> Signalement:
    s = Signalement(auteur=auteur, cible_type=cible_type, cible_id=cible_id, motif=motif.strip())
    db.add(s)
    notifier_admins(db, T.MODERATION, f"Nouveau signalement ({libelle}) : {motif.strip()[:80]}", "/admin/signalements")
    return s


def traiter_signalement(db: Session, admin: Administrateur, s: Signalement, fonde: bool, decision: str) -> None:
    admin.modererSignalement(s, decision, fonde)
    if s.auteur is not None:
        mot = "traité" if fonde else "rejeté"
        notifier(db, s.auteur, T.MODERATION, f"Votre signalement a été {mot} : {decision}", None)


def suspendre_compte(db: Session, u: Utilisateur, motif: str | None = None) -> None:
    u.suspendre()
    u.seDeconnecter()


def reactiver_compte(db: Session, u: Utilisateur) -> None:
    u.reactiver()
    notifier(db, u, T.MODERATION, "Votre compte a été réactivé par l'administrateur", None)


def offre_modifiable_message(o: OffreStage) -> str | None:
    if o.statut == StatutOffre.PUBLIEE:
        return "Suspendez l'offre avant de la modifier"
    return None


def date_maintenant() -> datetime:
    return now()
