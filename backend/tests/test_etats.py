"""Every allowed transition of every state machine, and forbidden ones (at least four per object).

The parametrised ids name the transition: ``Candidature: EN_ATTENTE --preselectionner--> PRESELECTIONNEE``.
They are listed in deliverables/tests/state_transitions.md with their result.
"""
from __future__ import annotations

import pytest

from app.etats import FINAUX, TRANSITIONS, TransitionInterdite, autorisee, evenements_possibles, suivant

ALLOWED = [(obj, st, ev, to) for obj, table in TRANSITIONS.items() for (st, ev), to in table.items()]

FORBIDDEN = [
    # Candidature (section 5.3): finals stay final, no skipping PRESELECTIONNEE, no going back
    ("Candidature", "EN_ATTENTE", "accepter"),
    ("Candidature", "PRESELECTIONNEE", "preselectionner"),
    ("Candidature", "REFUSEE", "accepter"),
    ("Candidature", "ACCEPTEE", "refuser"),
    ("Candidature", "ACCEPTEE", "retirer"),
    ("Candidature", "RETIREE", "preselectionner"),
    ("Candidature", "REFUSEE", "retirer"),
    ("Candidature", "PRESELECTIONNEE", "cloturerOffre"),
    ("Candidature", None, "accepter"),
    # OffreStage
    ("OffreStage", "BROUILLON", "suspendre"),
    ("OffreStage", "BROUILLON", "cloturer"),
    ("OffreStage", "CLOTUREE", "publier"),
    ("OffreStage", "CLOTUREE", "suspendre"),
    ("OffreStage", "PUBLIEE", "publier"),
    ("OffreStage", "SUSPENDUE", "suspendre"),
    # Organisme
    ("Organisme", "VERIFIE", "refuser"),
    ("Organisme", "REFUSE", "valider"),
    ("Organisme", "VERIFIE", "valider"),
    ("Organisme", "REFUSE", "refuser"),
    # Entretien
    ("Entretien", "ANNULE", "confirmer"),
    ("Entretien", "TERMINE", "annuler"),
    ("Entretien", "PLANIFIE", "terminer"),
    ("Entretien", "CONFIRME", "confirmer"),
    ("Entretien", "ANNULE", "terminer"),
    # PropositionPFE
    ("PropositionPFE", "ACCEPTEE", "refuser"),
    ("PropositionPFE", "REFUSEE", "accepter"),
    ("PropositionPFE", "EXPIREE", "accepter"),
    ("PropositionPFE", "ACCEPTEE", "expirer"),
    # Signalement
    ("Signalement", "TRAITE", "rejeter"),
    ("Signalement", "REJETE", "traiter"),
    ("Signalement", "TRAITE", "traiter"),
    ("Signalement", "REJETE", "rejeter"),
    # Compte
    ("Compte", "ACTIF", "verifierEmail"),
    ("Compte", "SUSPENDU", "suspendre"),
    ("Compte", "ACTIF", "reactiver"),
    ("Compte", "EN_ATTENTE", "reactiver"),
]


def _id(t):
    obj, st, ev = t[:3]
    return f"{obj}: {st or '(initial)'} --{ev}--> " + (str(t[3]) if len(t) == 4 else "INTERDIT")


@pytest.mark.parametrize("obj,st,ev,to", ALLOWED, ids=[_id(t) for t in ALLOWED])
def test_transition_autorisee(obj, st, ev, to):
    assert suivant(obj, st, ev) == to
    assert autorisee(obj, st, ev)
    assert ev in evenements_possibles(obj, st)


@pytest.mark.parametrize("obj,st,ev", FORBIDDEN, ids=[_id(t) for t in FORBIDDEN])
def test_transition_interdite(obj, st, ev):
    with pytest.raises(TransitionInterdite) as e:
        suivant(obj, st, ev)
    assert "n'est pas autorisée" in str(e.value)


@pytest.mark.parametrize("obj", list(FINAUX))
def test_aucun_evenement_depuis_un_etat_final(obj):
    for st in FINAUX[obj]:
        assert evenements_possibles(obj, st) == [], f"{obj} {st} must be final"


def test_au_moins_quatre_interdites_par_objet():
    for obj in TRANSITIONS:
        assert sum(1 for t in FORBIDDEN if t[0] == obj) >= 4, obj


def test_etats_candidature_egaux_au_document():
    """The 5 states of the state diagram are the 5 values of StatutCandidature (consistency checklist)."""
    from app.etats import StatutCandidature
    states = {to for (_, _), to in TRANSITIONS["Candidature"].items()} | {
        st for (st, _) in TRANSITIONS["Candidature"] if st}
    assert states == set(StatutCandidature) == {"EN_ATTENTE", "PRESELECTIONNEE", "ACCEPTEE", "REFUSEE", "RETIREE"}
