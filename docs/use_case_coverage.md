# Use case coverage (front end)

Source: `docs/diagrams/` (use case, class and object diagrams). Status: **done**, **planned**
(endpoint exists, screen to build), **added** (small backend route added for this), **not
implemented**. This table is updated as the work goes.

| # | Use case (diagram) | Role | Backend endpoint | Screen | Status |
|---|---|---|---|---|---|
| 1 | S'authentifier | all | `POST /auth/login`, `GET /auth/me` | Login (+ quick login) | planned |
| 2 | Gérer son profil | student | `GET/PATCH /etudiant/profil` | Student › Profile | planned |
| 3 | Importer / mettre à jour son CV PDF | student | `POST /etudiant/cv`, `GET /etudiant/cv`, `GET /etudiant/cvs` | Student › My CV | planned |
| 4 | Analyser son CV avec l'IA (ATS) | student | stored analysis in `GET /etudiant/cv`; `POST /etudiant/cv/{id}/analyser` | Student › My CV | planned |
| 5 | Consulter les recommandations | student | `GET /etudiant/recommandations`, `GET /etudiant/competences-a-travailler` | Student › Recommended offers + Skills to work on | planned |
| 6 | Filtrer les offres | student | `GET /offres?q=&ville=&competence=` (no domain or duration filter: duration filtered in the page) | Student › All offers | planned |
| 7 | Consulter toutes les offres | student | `GET /offres` | Student › All offers | planned |
| 8 | Consulter les détails d'une offre | student | `GET /etudiant/offres/{id}` | Student › Offer detail | planned |
| 9 | Déposer candidature | student | `POST /etudiant/candidatures` | Offer detail › Apply | planned |
| 10 | Gérer ses candidatures: consulter | student | `GET /etudiant/candidatures` | Student › My applications | planned |
| 11 | Gérer ses candidatures: modifier | student | `PATCH /etudiant/candidatures/{id}` (motivation message, while Pending) | My applications | added |
| 12 | Gérer ses candidatures: supprimer | student | `POST /etudiant/candidatures/{id}/retirer` (withdraw, kept as "Withdrawn") | My applications | planned |
| 13 | Notifications (offre présélectionnée, acceptée, refusée) | student | `GET /notifications`, `POST /notifications/{id}/lue`, `POST /notifications/tout-lu` | Bell + Notifications page | planned |
| 14 | Consulter l'entretien planifié | student | `GET /etudiant/entretiens` | My applications (interview block) | planned |
| 15 | Confirmer / annuler l'entretien | student | `POST /etudiant/entretiens/{id}/confirmer`, `.../annuler` | My applications | planned |
| 16 | Gérer les offres de stage: créer | company | `POST /entreprise/offres`, `GET /offres/competences` (skill picker) | Company › My offers form | added |
| 17 | Gérer les offres: modifier | company | `PATCH /entreprise/offres/{id}` | My offers form | planned |
| 18 | Gérer les offres: voir | company | `GET /entreprise/offres`, `GET /entreprise/offres/{id}` | My offers | planned |
| 19 | Gérer les offres: supprimer | company | `DELETE /entreprise/offres/{id}` (409 once it has applications: close it instead) | My offers | added |
| 20 | Publier / clôturer / rouvrir (class diagram) | company | `POST /entreprise/offres/{id}/publier`, `.../fermer` (publish again = reopen) | My offers | planned |
| 21 | Consulter les candidatures (filtre par score, barre de recherche) | company | `GET /entreprise/offres/{id}/candidatures` (filters in the page) | Company › Applications | planned |
| 22 | Consulter les candidats présélectionnés | company | same list, Shortlisted filter | Applications | planned |
| 23 | Consulter le profil et le CV | company | `GET /entreprise/candidatures/{id}`, `.../cv` | Candidate detail | planned |
| 24 | Présélectionner / Accepter / Refuser | company | `POST /entreprise/candidatures/{id}/statut` | Candidate detail | planned |
| 25 | Planifier l'entretien | company | `POST /entreprise/candidatures/{id}/entretiens`, `GET /entreprise/entretiens`, `.../annuler`, `.../terminer`, `PATCH /entreprise/entretiens/{id}` (edit, back to Planned) | Candidate detail, Company › Interviews | added (edit) |
| 26 | Notifications | company | `/notifications` | Bell + Interviews page | planned |
| 27 | Gérer son profil | company | `GET/PATCH /entreprise/profil` | Company › Profile | added |
| 28 | Gérer les utilisateurs | admin | `GET /admin/utilisateurs?role=`, `POST .../suspendre`, `.../reactiver` | Admin › Users | added |
| 29 | Valider les comptes entreprise | admin | `GET /admin/entreprises?statut=en_attente`, `.../valider`, `.../rejeter` | Admin › Pending companies | planned |
| 30 | Consulter les statistiques globales | admin | `GET /admin/statistiques` | Admin › Statistics | planned |
| 31 | Modérer les offres | admin | `GET /admin/offres?statut=`, `POST /admin/offres/{id}/signaler` (reason), `.../retablir`; migration `b7c1d2e3f4a5` adds `signalee` and `motif_signalement` | Admin › Offer moderation | added |
| – | Favori (class diagram) | student | none | none | not in the use case diagram: not built |
| – | Affectation (object diagram) | – | none | none | not built (no backend support, as asked) |

## Names: diagrams vs backend

| Diagram | Backend / UI |
|---|---|
| OffreStage (OffrePFE in the object diagram) | `offre_stage`, UI "Internship offer" |
| Recommandation | `GET /etudiant/recommandations` list (match score) |
| RapportCompatibilite | score breakdown (`s_sem`, `c_comp`, matched/missing skills) + advice |
| Decision | accept / refuse on a Candidature (`POST .../statut`) |
| StatistiquesGlobales | `GET /admin/statistiques` |
| Etudiant.filiere | not stored; the backend has `universite` |
| Entreprise.raisonSociale / adresse | `nom` / `ville` |
| Utilisateur.statut (StatutCompte) | users: `actif`, `suspendu`; companies: `en_attente`, `validee`, `rejetee` |

## Statuses: diagram enums vs backend values (mapped in `frontend/src/lib/status.ts`)

| Diagram enum | Diagram value | Backend value | UI label |
|---|---|---|---|
| StatutCompte | EN_ATTENTE | entreprise `en_attente` | Pending |
| | ACTIF | user `actif`, entreprise `validee` | Active |
| | SUSPENDU | user `suspendu` | Suspended |
| | REFUSE | entreprise `rejetee` | Refused |
| StatutOffre | BROUILLON | `brouillon` | Draft |
| | PUBLIEE | `publiee` | Published |
| | CLOTUREE | `fermee` | Closed |
| | SIGNALEE | `signalee` | Flagged |
| StatutCandidature | EN_ATTENTE | `soumise` | Pending |
| | PRESELECTIONNEE | `preselectionnee` | Shortlisted |
| | (not in diagram) | `entretien` | Interview |
| | ACCEPTEE | `acceptee` | Accepted |
| | REFUSEE | `refusee` | Refused |
| | (not in diagram) | `retiree` | Withdrawn |
| StatutEntretien | PLANIFIE | `propose` | Planned |
| | CONFIRME | `confirme` | Confirmed |
| | ANNULE | `annule` | Cancelled |
| | TERMINE | `termine` | Completed |
