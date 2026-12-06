# Prototype aligned with the final UML diagrams: report

Branch `feat/uml-alignment`, 6 Dec 2026. The prototype now follows the final diagrams of `docs/diagrams/final/`
(use cases CU01 to CU52). Every screen and every API route belongs to a use case of that list, in French and in
English, with Astryx components only. `ai_module` was not changed.

## A. Use cases renumbered to CU01–CU52

- The mapping from the first list (CU01–CU36) to the final one is in `docs/use_case_renumbering.md`. The list
  itself lives in one module, `backend/app/cas_utilisation.py` (number, title, drawn or included).
- The new numbers are used everywhere: API route summaries (`frontend/openapi.json`), screen comments, the e2e
  tests, the guided tour captions, `scripts/demo_scenario.py`, the README, `docs/login_flow.md`,
  `docs/use_case_coverage.md`, `deliverables/README_demo.md`, `use_case_coverage.csv` and
  `endpoints_by_use_case.md`.
- `tests/test_use_case_numbers.py` (run with `python -m pytest tests -q`) fails if a document, the CSV, the
  OpenAPI file, a screen, a test, a script or a backend file names a CU number outside the list, if a route has no
  CU number, or if the mapping doc or the CSV leaves a number out. `backend/tests/test_cas_utilisation.py` checks
  the same for the live routes, and that every drawn use case has at least one route.
- `deliverables/gap_analysis.md` keeps the first numbering (it is the audit of 5 Dec) and now says so at the top.

## B. Use cases added or completed

### B1. CU40 Choisir un créneau

- CU24: the organisme proposes 2 to 5 slots (future, distinct) plus a place or a video link. The interview is
  PLANIFIE until the student answers.
- CU40: the student picks one slot (PLANIFIE → CONFIRME, the slot becomes the interview date) or declines them all
  (PLANIFIE → ANNULE, the organisme is notified and can propose others). A slot already past cannot be chosen.
- An interview can be marked TERMINE only after the chosen slot's date.
- Screens: `SlotChoice` (radio list, « Choisir ce créneau », « Aucun créneau ne me convient » with a confirmation)
  on the student's Entretiens page and application page; the organisme's card shows « En attente du choix de
  l'étudiant » and, after the date, the « Marquer comme terminé » button.
- Mockups: `cu24-creneaux-proposes-{fr,en}`, `cu40-choix-creneau-{fr,en}`.

### B2. CU51 Inviter à postuler, CU41 / CU16 the student's answer

- From the recommended candidates of a published offer, the organisme invites a student (a PropositionPFE of type
  INVITATION) with an optional message. Rules: the offer must be PUBLIEE, the student must not have applied, and
  only one invitation can be pending per student and offer.
- The student sees the invitation in Propositions, tab « Invitations » (offer, organisme, matching score, message,
  expiry). « Accepter et postuler » opens the offer, which shows a banner « Atlas AI Labs vous a invité à
  postuler à cette offre »; applying (CU13, with its admissibility checks) marks the invitation ACCEPTEE. « Décliner » marks it
  REFUSEE. An invitation not answered within 7 days becomes EXPIREE (the same rule as PFE proposals).
- Mockups: `cu51-inviter-*`, `cu51-invitation-envoyee-*`, `cu41-invitation-etudiant-*`, `cu51-offre-invitation-*`.

### B3. CU48 Rechercher et filtrer les candidatures

- On an offer's applications: a text search (name or skills), a status, a minimum score (50 to 90) and a sort
  (score, the default, or date). All four live in the URL (`?q=&statut=&score_min=&tri=`), so a filtered list can
  be reloaded or shared. The page shows « n of N applications ».
- When nothing matches: an empty state with « Effacer les filtres ».
- Backend tests for each filter and the sort (`backend/tests/test_cu48_cu51.py`), e2e for the status in the URL,
  the empty state, the reset and the text search (`frontend/e2e/alignment.spec.ts`).
- Mockups: `cu48-filtre-statut-*`, `cu48-aucun-resultat-*`.

### B4. CU25 Consulter les candidats entretenus

- A second tab « Candidats entretenus » on the organisme's Entretiens page (`?onglet=entretenus`): the candidates
  with a TERMINE interview, latest first, with the offer, the date, the score, the status, the decision buttons and
  a link to the application.
- Mockup: `cu25-candidats-entretenus-*`.

### B5. CU52 Accepter, only after a finished interview

- The state machine guard: PRESELECTIONNEE → ACCEPTEE only when one of the application's interviews is TERMINE.
  Otherwise the API answers 409 with the code `ENTRETIEN_NON_TERMINE`.
- Each application sent to the organisme carries `acceptation_bloquee` (the reason, or null). The Accepter button
  is disabled with that reason as tooltip and as text under the buttons.
- The seed gives Karim Mansour (offer « NLP chatbot for customer support ») a confirmed interview dated yesterday,
  so the demo marks it as finished and accepts him; `scripts/demo_scenario.py` checks the 409 first, then plays the
  same steps and ends with an ACCEPTEE application.
- Mockups: `cu52-accepter-desactive-*`, `cu52-accepter-active-*`.

## C. Diagram corrections

`docs/diagram_changes_needed.md` lists the edits the PlantUML sources need (no diagram file was changed): the CU44
publish ellipse, the includes CU33–CU35, the members page under CU17, the `[entretien terminé]` guard, the class
diagram multiplicities and the new attributes and classes, the CU13 sequence (admissibility before creation, the five
reasons) and the CU23 sequence (PRESELECTION notification, split into CU49 / CU52 / CU50).

## Assumptions

- **CU44 Publier ou suspendre une offre** is a proposed number: the final diagram has no publish ellipse and leaves
  CU44 free, while its DSS and the group document both have the use case.
- The members page has no ellipse in the final diagram; it is kept under CU17.
- CU33 Contrôler la recevabilité, CU34 Calculer les recommandations and CU35 Notifier are not drawn but are kept as
  the included behaviours of the group document (section 3.2).
- An invitation's message may be empty: the screens then show a default sentence in the interface language.
- An invitation is accepted by applying (the CU13 checks still apply); it has no separate « accept » route.
- The guided tour script (`frontend/tour/tour.spec.ts`) follows the new flow but was not filmed again, as asked.

## API changes

| Route | Change |
|---|---|
| `POST /organisme/candidatures/{id}/entretiens` | body `creneaux` (2 to 5 datetimes) instead of `date_heure`; codes `CRENEAUX_NOMBRE`, `CRENEAU_PASSE`, `CRENEAUX_DOUBLONS`, `LIEU_MANQUANT` (422) |
| `POST /etudiant/entretiens/{id}/choisir` | **new** (CU40), body `{creneau}`; codes `CRENEAU_INCONNU`, `CRENEAU_EXPIRE` (422) |
| `POST /etudiant/entretiens/{id}/decliner` | **new** (CU40), PLANIFIE → ANNULE |
| `POST /etudiant/entretiens/{id}/confirmer` | **removed** (replaced by `/choisir`) |
| `POST /organisme/entretiens/{id}/terminer` | only after the chosen date; code `ENTRETIEN_A_VENIR` (422) |
| `POST /organisme/candidatures/{id}/decision` | ACCEPTEE needs a TERMINE interview; code `ENTRETIEN_NON_TERMINE` (409) |
| `GET /organisme/offres/{id}/candidatures` | query `q`, `statut`, `score_min`, `tri` (CU48); each item has `acceptation_bloquee` |
| `GET /organisme/candidats-entretenus` | **new** (CU25) |
| `POST /organisme/offres/{id}/invitations` | **new** (CU51), body `{etudiant_id, message?}`; codes `OFFRE_NON_PUBLIEE`, `DEJA_POSTULE`, `INVITATION_EXISTANTE` (422) |
| `GET /organisme/offres/{id}/candidats-recommandes` | each candidate has its `invitation` (id, status, expiry) |
| `GET /etudiant/invitations` | **new** (CU41) |
| `POST /etudiant/invitations/{id}/decliner` | **new** (CU16) |
| `GET /etudiant/competences-a-travailler`, `POST /organisme/candidatures/{id}/recalculer` | summary now names CU11 / CU23 |
| every route | summary starts with its CU number of the final list |

Errors keep the shape `{"detail": {"message", "code"}}`; the message follows the interface language. The
migration `f6a7b8c9d0e1_slots_and_invitations` adds `entretien.creneaux` and the invitation columns of
`proposition_pfe` (type, student, offer).

## Tests and checks

All run on 6 Dec 2026 against the docker compose stack, the AI module in replay mode (no keys).

| Suite | Result |
|---|---|
| Backend pytest (`backend/tests`, junit in `deliverables/tests/pytest-junit.xml`) | **184 passed** |
| Number checks (`python -m pytest tests -q`) | **156 passed** |
| Playwright, all projects (junit in `deliverables/tests/junit.xml`) | **71 passed** (golden 2, smoke 55, alignment 2, ui 12) |
| Golden path, French | **19.7 s** (under 60 s) |
| Golden path, English | **16.5 s** (under 60 s) |
| `scripts/demo_scenario.py` | **DEMO SCENARIO OK** (the 409 guard, slot choice, finished interview, ACCEPTEE) |
| `npm run build` | OK |
| `npx astryx doctor --built .` | **pass 23, warn 4, fail 0**. No violation in the new screens. The 4 warnings predate this work: the STAGI theme names the Figtree font without importing a stylesheet (2 warnings, one check), the global `astryx` command on the PATH is another version, and one raw `<a>` in `src/components/RouterLink.tsx` (the router link wrapper). |

The smoke project has one test per use case screen, CU01 to CU52 (55 cases, some use cases have two screens).
The FR/EN screenshots of the new screens are in `docs/mockups/` (11 screens, each in both languages).

## Conflicts with the group document

| Topic | Final diagram | Group document | The prototype follows |
|---|---|---|---|
| CU13 sequence | creates the Candidature, then checks admissibility | checks first (section 3, CU13 step 4) | the document |
| CU23 sequence | DECISION notification for a shortlist | TypeNotification has PRESELECTION (section 5.2) | the document |
| Publish an offer | no ellipse | CU20 « Publier, suspendre ou clôturer » | the document (CU44 and CU47) |
| Included behaviours | CU33–CU35 not drawn | defined in section 3.2 | the document (numbers kept) |
| Members of an organisme | no ellipse | CU18 « Gérer les membres » | the document (page kept, under CU17) |
| Class multiplicities (AnalyseCV, CritereMatching, Ville, Domaine) | 0..\* / 1 | the same as the diagram (section 5.1) | neither: the code needs 0..1, both need the correction in `diagram_changes_needed.md` §3 |
