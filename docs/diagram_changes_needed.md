# Changes the final UML diagrams still need

The prototype follows the final diagrams of `docs/diagrams/final/` (numbers CU01–CU52, see
`use_case_renumbering.md`). Where a diagram and the code disagree, this page says what to change in the diagram so
that both tell the same story. Where a diagram contradicts the group document
(`docs/PFE_Connect_base_de_travail_UML.md`), the code follows the document and the conflict is noted. No diagram
file was changed: these are the edits to make in the PlantUML sources.

## 1. Use case diagram (`3_cas_utilisation_global`, `3_cas_utilisation_etudiant`)

| Change | Why |
|---|---|
| Add the ellipse **CU44 Publier ou suspendre une offre** for the Représentant, next to CU43 Ajouter, CU45 Modifier, CU46 Supprimer and CU47 Clôturer | The diagram has no ellipse for publishing, yet a draft becomes visible only when it is published, and the DSS `4.2_DSS_publier_offre` draws exactly that use case. The number CU44 is the one the diagram leaves free; the prototype uses it in the API, the screens and the tests. |
| Either add **Suspendre** to that ellipse's name (as above) or draw a separate « Suspendre une offre » ellipse that extends CU44 | A published offer can be suspended and published again (state machine OffreStage: PUBLIEE ⇄ SUSPENDUE). |
| Add «include» arrows to the included behaviours if they are kept: CU13 → CU33 Contrôler la recevabilité, CU11 and CU22 → CU34 Calculer les recommandations, CU13 / CU24 / CU40 / CU49 / CU50 / CU51 / CU52 → CU35 Notifier | The group document (section 3.2) defines them; the final diagram leaves them out. The prototype keeps the numbers CU33–CU35 for them. |
| Put the members page under CU17 Créer et mettre à jour un organisme (a note, or an extension « Gérer les membres ») | The first list had CU18 Gérer les membres; the final diagram has no ellipse for it. |

## 2. State diagram of Candidature (`5.3_etats_candidature`)

| Change | Why |
|---|---|
| Label the transition PRESELECTIONNEE → ACCEPTEE `accepter() [entretien terminé] / notifier l'étudiant` | The prototype accepts a candidate only after at least one of the application's interviews is TERMINE (CU52). Without the guard the diagram allows accepting a candidate who was never interviewed. The API answers 409 with the code `ENTRETIEN_NON_TERMINE`; the screen disables Accepter and says why. |
| Optionally, the Entretien states in the same style: PLANIFIE → CONFIRME `choisirCreneau(creneau) [créneau proposé et futur]`, PLANIFIE → ANNULE `declinerCreneaux()`, CONFIRME → TERMINE `terminer() [date passée]` | CU40 and the « terminé after the slot » rule (no Entretien state diagram is in the final set). |

## 3. Class diagram (`5.1_classes`)

| Change | Why |
|---|---|
| CV 1 ◆ **0..1** AnalyseCV (instead of 0..\*) | One analysis per CV version: a new CV is a new version with its own analysis (table `analyse_cv`, `cv_id` unique). |
| CritereMatching: OffreStage **0..1** ◆ 0..\* CritereMatching (instead of 1) | A criterion is either the global matching policy set by the administrator (CU31, no offer) or the criteria of one offer (`offre_id` nullable). |
| OffreStage 0..\* → **0..1** Ville and 0..\* → **0..1** Domaine (instead of 1) | A draft is saved before its city and domain are known (CU43); publishing then checks the required fields. |
| Add **HistoriqueCandidature** (ancienStatut, nouveauStatut, acteur, date), Candidature 1 ◆ 0..\* HistoriqueCandidature | CU14 Gérer ses candidatures shows the history of each application; every status change writes a row. |
| PreferenceEtudiant: add **domaine** (→ 0..1 Domaine) and **ville** (→ 0..1 Ville) | CU08 Définir sa recherche keeps the wished domain and city; the recommendations use them. |
| Entretien: add **creneaux : List\<DateTime\>** (2 to 5, future, distinct); `dateHeure` becomes the chosen slot; methods `choisirCreneau(creneau)`, `declinerCreneaux()`, `estPasse()` | CU24 proposes slots, CU40 chooses one or declines them all. |
| RepresentantOrganisme: `planifierEntretien(c, creneaux, lieu, lien)` instead of `planifierEntretien(c, dateHeure)`; add `inviter(etudiant, offre, message) : PropositionPFE` | CU24 and CU51. |
| Etudiant: `choisirCreneau(e, creneau)` and `declinerCreneaux(e)` instead of `confirmerEntretien(e)`; `repondreProposition(p, reponse)` also answers an invitation (accept = apply through CU13) | CU40, CU41, CU16. |
| PropositionPFE: add **type : {PFE, INVITATION}**, links → 0..1 Etudiant and → 0..1 OffreStage; Candidature 1 — 0..1 PropositionPFE stays for the PFE subject, an invitation has no Candidature | An invitation to apply (CU51) names a student and a published offer before any application exists. Same states (ENVOYEE, ACCEPTEE, REFUSEE, EXPIREE) and the same 7 days to answer. |
| Candidature: `accepter()` with the note « seulement après un entretien terminé » | Section 2 above. |

The group document's association list (section 5.1) says the same as the class diagram for the first four rows
(CV 1 ◆ 0..\* AnalyseCV, OffreStage 1 ◆ 0..\* CritereMatching, OffreStage → 1 Ville, → 1 Domaine): the document needs
the same correction.

## 4. Design sequence CU13 Déposer une candidature (`5.2_sequence_CU13`)

| Change | Why |
|---|---|
| Check the admissibility **before** creating the Candidature: `verifierRecevabilite(e, o, cv)` on the controller (or on Etudiant), then `<<create>> c:Candidature` only in the `[recevable]` branch | The diagram creates `c:Candidature` (message 6) and only then calls `verifierRecevabilite()` (message 7): a refused application would exist. The group document (section 3, CU13 step 4) checks first, and so does the prototype: nothing is created when a check fails. |
| In `[non recevable]`, return the list of reasons, not one `erreur` | The prototype answers 409 with every failed check (`echecs`: code and message of each). |
| Name the reasons in a note | The five checks a student can meet: **compte inactif**, **offre non publiée** (or closed), **date limite dépassée**, **déjà postulé** to this offer, **aucun CV**. A sixth technical guard, `cv_invalide`, refuses a CV id that belongs to another student (never reached from the screens). |
| Replace `estOuverte()` at message 3 by the same admissibility call | `estOuverte()` is one of the checks above, not a separate step. |

## 5. Design sequence CU23 (`5.2_sequence_CU23`)

| Change | Why |
|---|---|
| Message 11: the notification type depends on the branch: **PRESELECTION** for `[decision = PRESELECTIONNEE]`, **DECISION** for ACCEPTEE and REFUSEE | The diagram creates a DECISION notification for every decision. The group document's TypeNotification (section 5.2) has a separate PRESELECTION value, and the prototype uses it for the shortlist. |
| Title: « CU23 Consulter les candidatures » and split the alt into CU49 Présélectionner, CU52 Accepter (with the guard `[entretien terminé]`), CU50 Refuser | The final use case diagram splits « Examiner et décider » into these use cases. |

## Conflicts between a diagram and the group document

| Diagram | Group document | The prototype follows |
|---|---|---|
| Sequence CU13 creates the Candidature before checking admissibility | CU13 checks admissibility first (section 3) | the document |
| Sequence CU23 sends DECISION for a shortlist | TypeNotification has PRESELECTION (section 5.2) | the document |
| Use case diagram has no « Publier » ellipse | Use case CU20 « Publier, suspendre ou clôturer une offre » | the document (as CU44 and CU47) |
| Use case diagram does not draw CU33–CU35 | Included behaviours CU33–CU35 (section 3.2) | the document |
| Use case diagram has no members ellipse | CU18 « Gérer les membres d'un organisme » | the document (the page is kept, under CU17) |
