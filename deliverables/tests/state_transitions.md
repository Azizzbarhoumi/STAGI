# State transitions

The state machines of `backend/app/etats.py` (document sections 5.1 and 5.3). Every route changes a status
through this table; anything not listed answers 409 with a French message. The result column is the
result of `backend/tests/test_etats.py` in `pytest-junit.xml` (one test per allowed transition, at least
four forbidden transitions per object, and no event from a final state).

**77 of 77** state tests pass.

## Candidature

Final states: ACCEPTEE, REFUSEE, RETIREE.

| From | Event | To | Test |
|---|---|---|---|
| (initial) | `deposerCandidature` | EN_ATTENTE | passed |
| EN_ATTENTE | `preselectionner` | PRESELECTIONNEE | passed |
| EN_ATTENTE | `refuser` | REFUSEE | passed |
| PRESELECTIONNEE | `accepter` | ACCEPTEE | passed |
| PRESELECTIONNEE | `refuser` | REFUSEE | passed |
| EN_ATTENTE | `retirer` | RETIREE | passed |
| PRESELECTIONNEE | `retirer` | RETIREE | passed |
| EN_ATTENTE | `cloturerOffre` | REFUSEE | passed |

Forbidden (answer 409):

| From | Event | Test |
|---|---|---|
| EN_ATTENTE | `accepter` | passed |
| PRESELECTIONNEE | `preselectionner` | passed |
| REFUSEE | `accepter` | passed |
| ACCEPTEE | `refuser` | passed |
| ACCEPTEE | `retirer` | passed |
| RETIREE | `preselectionner` | passed |
| REFUSEE | `retirer` | passed |
| PRESELECTIONNEE | `cloturerOffre` | passed |
| (initial) | `accepter` | passed |

## OffreStage

Final states: CLOTUREE.

| From | Event | To | Test |
|---|---|---|---|
| BROUILLON | `publier` | PUBLIEE | passed |
| PUBLIEE | `suspendre` | SUSPENDUE | passed |
| PUBLIEE | `cloturer` | CLOTUREE | passed |
| SUSPENDUE | `publier` | PUBLIEE | passed |
| SUSPENDUE | `cloturer` | CLOTUREE | passed |

Forbidden (answer 409):

| From | Event | Test |
|---|---|---|
| BROUILLON | `suspendre` | passed |
| BROUILLON | `cloturer` | passed |
| CLOTUREE | `publier` | passed |
| CLOTUREE | `suspendre` | passed |
| PUBLIEE | `publier` | passed |
| SUSPENDUE | `suspendre` | passed |

## Organisme

Final states: REFUSE, VERIFIE.

| From | Event | To | Test |
|---|---|---|---|
| EN_ATTENTE_VERIFICATION | `valider` | VERIFIE | passed |
| EN_ATTENTE_VERIFICATION | `refuser` | REFUSE | passed |

Forbidden (answer 409):

| From | Event | Test |
|---|---|---|
| VERIFIE | `refuser` | passed |
| REFUSE | `valider` | passed |
| VERIFIE | `valider` | passed |
| REFUSE | `refuser` | passed |

## Entretien

Final states: ANNULE, TERMINE.

| From | Event | To | Test |
|---|---|---|---|
| (initial) | `planifier` | PLANIFIE | passed |
| PLANIFIE | `confirmer` | CONFIRME | passed |
| PLANIFIE | `annuler` | ANNULE | passed |
| CONFIRME | `annuler` | ANNULE | passed |
| CONFIRME | `terminer` | TERMINE | passed |

Forbidden (answer 409):

| From | Event | Test |
|---|---|---|
| ANNULE | `confirmer` | passed |
| TERMINE | `annuler` | passed |
| PLANIFIE | `terminer` | passed |
| CONFIRME | `confirmer` | passed |
| ANNULE | `terminer` | passed |

## PropositionPFE

Final states: ACCEPTEE, EXPIREE, REFUSEE.

| From | Event | To | Test |
|---|---|---|---|
| (initial) | `envoyer` | ENVOYEE | passed |
| ENVOYEE | `accepter` | ACCEPTEE | passed |
| ENVOYEE | `refuser` | REFUSEE | passed |
| ENVOYEE | `expirer` | EXPIREE | passed |

Forbidden (answer 409):

| From | Event | Test |
|---|---|---|
| ACCEPTEE | `refuser` | passed |
| REFUSEE | `accepter` | passed |
| EXPIREE | `accepter` | passed |
| ACCEPTEE | `expirer` | passed |

## Signalement

Final states: REJETE, TRAITE.

| From | Event | To | Test |
|---|---|---|---|
| (initial) | `signaler` | OUVERT | passed |
| OUVERT | `traiter` | TRAITE | passed |
| OUVERT | `rejeter` | REJETE | passed |

Forbidden (answer 409):

| From | Event | Test |
|---|---|---|
| TRAITE | `rejeter` | passed |
| REJETE | `traiter` | passed |
| TRAITE | `traiter` | passed |
| REJETE | `rejeter` | passed |

## Compte

Final states: none.

| From | Event | To | Test |
|---|---|---|---|
| (initial) | `sInscrire` | EN_ATTENTE | passed |
| EN_ATTENTE | `verifierEmail` | ACTIF | passed |
| ACTIF | `suspendre` | SUSPENDU | passed |
| EN_ATTENTE | `suspendre` | SUSPENDU | passed |
| SUSPENDU | `reactiver` | ACTIF | passed |

Forbidden (answer 409):

| From | Event | Test |
|---|---|---|
| ACTIF | `verifierEmail` | passed |
| SUSPENDU | `suspendre` | passed |
| ACTIF | `reactiver` | passed |
| EN_ATTENTE | `reactiver` | passed |
