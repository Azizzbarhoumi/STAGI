"""Business rules that are not a single state change: CU33 admissibility, offer closure, matching policy."""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.etats import StatutCandidature, StatutCompte, StatutOffre, StatutOrganisme
from app.models import CV, Candidature, CritereMatching, Etudiant, OffreStage, aujourd_hui_tunis

# Offer closure: pending applications (EN_ATTENTE) are refused and their students notified.
# Still to be confirmed by the group (document section 5.3, row "[offre clôturée]"): one-line change.
AUTO_REFUSE_ON_CLOSE = True


@dataclass
class Echec:
    """One failed admissibility check: a code for the tests and the UI, a French message."""
    code: str
    message: str


def recevabilite(etudiant: Etudiant, offre: OffreStage, cv: CV | None) -> list[Echec]:
    """CU33 Contrôler la recevabilité d'une candidature: the list of failed checks (empty = admissible)."""
    echecs: list[Echec] = []
    if etudiant.utilisateur.statut != StatutCompte.ACTIF:
        echecs.append(Echec("compte_inactif", "Votre compte n'est pas actif."))
    if offre.statut != StatutOffre.PUBLIEE or offre.organisme.statut != StatutOrganisme.VERIFIE:
        echecs.append(Echec("offre_non_publiee", "Cette offre n'est pas publiée : elle ne reçoit pas de candidature."))
    if offre.date_limite is not None and offre.date_limite < aujourd_hui_tunis():
        echecs.append(Echec("date_limite_depassee",
                            f"La date limite de candidature ({offre.date_limite:%d/%m/%Y}) est dépassée."))
    if any(c.offre_id == offre.id and c.id is not None for c in etudiant.candidatures):
        echecs.append(Echec("deja_postule", "Vous avez déjà déposé une candidature pour cette offre."))
    if cv is None:
        echecs.append(Echec("aucun_cv", "Importez un CV avant de postuler."))
    elif cv.etudiant_id != etudiant.id:
        echecs.append(Echec("cv_invalide", "Ce CV ne vous appartient pas."))
    return echecs


def candidatures_en_cours(offre: OffreStage) -> list[Candidature]:
    return [c for c in offre.candidatures
            if c.statut in (StatutCandidature.EN_ATTENTE, StatutCandidature.PRESELECTIONNEE)]


# --- matching policy (CU31) -------------------------------------------------------------------------
# The AI module computes score = 100 * (0.6 * s_sem + 0.4 * c_comp) (its configured weights) and returns
# s_sem and c_comp too. The backend applies the administrator's weights to those two parts: no AI call.
POIDS_MODULE_IA = {"SEMANTIQUE": 0.6, "COMPETENCES": 0.4}
PART = {"SEMANTIQUE": "s_sem", "COMPETENCES": "c_comp"}


@dataclass
class Politique:
    poids: dict[str, float]
    niveaux: dict[str, float]

    def score(self, match: dict) -> float:
        """The module's score plus the effect of the weight changes; equal to it with the default weights."""
        base = float(match["score"])
        delta = sum((self.poids[k] - POIDS_MODULE_IA[k]) * float(match[PART[k]]) for k in POIDS_MODULE_IA)
        return round(min(100.0, max(0.0, base + 100 * delta)), 1)

    def recommandable(self, match: dict) -> bool:
        return all(float(match[PART[k]]) >= self.niveaux.get(k, 0.0) for k in PART)


def politique(db: Session, offre: OffreStage | None = None) -> Politique:
    """The global policy, overridden by the offer's own criteria if it has any."""
    rows = list(db.scalars(select(CritereMatching).where(CritereMatching.offre_id.is_(None))))
    poids = dict(POIDS_MODULE_IA)
    niveaux = {k: 0.0 for k in POIDS_MODULE_IA}
    for r in rows + (list(offre.criteres) if offre is not None else []):
        poids[r.critere], niveaux[r.critere] = r.poids, r.niveau_requis
    return Politique(poids, niveaux)
