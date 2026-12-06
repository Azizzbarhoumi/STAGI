# STAGI: gap analysis against the UML document

> Written before the work with the first numbering of the use cases (CU01–CU36 of the group document) and the
> vocabulary of the code of that time. The final numbering (CU01–CU52) and its mapping are in
> `docs/use_case_renumbering.md`.

Reference: `docs/PFE_Connect_base_de_travail_UML.md` (5 Dec 2026). Compared with the STAGI code on `main` at 9d60117
(backend FastAPI + SQLAlchemy, front end React 19 + Astryx, AI module in replay mode).
The corrected use case PDF (`DCU_PFE_CONNECT_corrige.pdf`) is not in the repository; `docs/diagrams/` holds three
images without names. The use case list, the class table and the state table of the document are used as the
reference.

Sections 1 to 5 are the state **before** the work (step 0). Section 6 is the state **after** it; the status of every
use case, with its endpoints, screens and tests, is in `use_case_coverage.csv`.

## 1. Use cases

| CU | Titre | Acteur | Endpoint(s) aujourd'hui | Écran aujourd'hui | Statut | Écarts |
|---|---|---|---|---|---|---|
| CU01 | Créer un compte et vérifier son email | Visiteur | POST /auth/register/etudiant, /auth/register/entreprise | aucun | Partial | pas d'écran d'inscription, pas de vérification d'email, pas de consentement, "entreprise" |
| CU02 | S'authentifier et terminer sa session | Visiteur | POST /auth/login, /auth/token | Login, Se déconnecter | Done | textes en anglais |
| CU03 | Réinitialiser son mot de passe | Visiteur | aucun | aucun | Missing | jeton + email |
| CU04 | Gérer son compte et sa confidentialité | Utilisateur | aucun | aucun | Missing | export, suppression, consentement |
| CU05 | Consulter les offres et organismes publics | Visiteur | GET /offres (public) | aucun écran public | Partial | pas d'espace visiteur, pas de liste d'organismes |
| CU06 | Gérer son profil étudiant | Étudiant | GET/PATCH /etudiant/profil | Profile | Partial | filière absente, `niveau_etude` au lieu de `niveau` |
| CU07 | Gérer ses CV versionnés | Étudiant | POST /etudiant/cv, GET /etudiant/cvs | My CV | Partial | pas de `version` ni `estActif`, pas de choix du CV actif |
| CU08 | Définir sa recherche et ses disponibilités | Étudiant | aucun | aucun | Missing | PreferenceEtudiant absente |
| CU09 | Rechercher et filtrer les offres | Étudiant | GET /offres?q&ville&competence | All offers | Partial | pas de filtre domaine/durée, Domaine et Ville absents |
| CU10 | Gérer ses offres favorites | Étudiant | aucun | aucun | Missing | Favori absent |
| CU11 | Consulter les offres recommandées | Étudiant | GET /etudiant/recommandations | Recommended offers | Done | anglais, CU34 non déclenché à la publication |
| CU12 | Consulter l'explication d'un matching | Étudiant | GET /etudiant/offres/{id} (conseil) | Offer detail | Partial | pas de bouton « Pourquoi ? » sur la carte |
| CU13 | Déposer une candidature | Étudiant | POST /etudiant/candidatures | Offer detail | Partial | pas de choix du CV, pas d'écran de confirmation, recevabilité dispersée, statut `soumise` |
| CU14 | Suivre ses candidatures et leur historique | Étudiant | GET /etudiant/candidatures | My applications | Partial | pas d'historique des statuts |
| CU15 | Retirer une candidature | Étudiant | POST /etudiant/candidatures/{id}/retirer | My applications | Done | anglais, transitions non centralisées |
| CU16 | Répondre à une proposition de PFE | Étudiant | aucun | aucun | Missing | PropositionPFE absente |
| CU17 | Créer et mettre à jour un organisme | Représentant | POST /auth/register/entreprise, PATCH /entreprise/profil | Company profile | Partial | Entreprise = compte, pas d'Organisme séparé |
| CU18 | Gérer les membres d'un organisme | Représentant | aucun | aucun | Missing | un seul compte par entreprise |
| CU19 | Rédiger et modifier une offre PFE | Représentant | POST/PATCH /entreprise/offres | Offer form dialog | Partial | pas de rémunération, domaine, critères |
| CU20 | Publier, suspendre ou clôturer une offre | Représentant | /publier, /fermer | My offers | Partial | pas de SUSPENDUE, pas de contrôle des champs, pas de CU34 |
| CU21 | Rechercher des profils étudiants visibles | Représentant | aucun | aucun | Missing | pas de visibilité de profil |
| CU22 | Consulter les candidats recommandés | Représentant | aucun | aucun | Missing | |
| CU23 | Examiner et décider sur une candidature | Représentant | GET /entreprise/offres/{id}/candidatures, POST …/statut | Applications, Candidate detail | Partial | tri par score OK; transitions non contrôlées (ex. REFUSEE → ACCEPTEE possible) |
| CU24 | Planifier et gérer un entretien | Représentant, Étudiant | POST …/entretiens, confirmer, annuler, terminer | Interviews | Partial | statut `propose`, pas de contrôle « date future » ni « PRESELECTIONNEE », candidature passée à `entretien` |
| CU25 | Envoyer une proposition de PFE | Représentant | aucun | aucun | Missing | |
| CU26 | Échanger des messages sur une candidature | Étudiant, Représentant | aucun | aucun | Missing | Message absent |
| CU27 | Consulter ses notifications et préférences | Utilisateur | GET /notifications, /lue, /tout-lu | Notifications | Partial | pas de préférences, types non conformes |
| CU28 | Signaler un contenu ou un compte | Utilisateur | aucun (seul l'admin « signale » une offre) | aucun | Missing | Signalement absent |
| CU29 | Vérifier les organismes | Administrateur | /admin/entreprises/{id}/valider, /rejeter | Companies | Partial | statuts `validee/rejetee`, pas d'email |
| CU30 | Modérer les signalements et comptes | Administrateur | /admin/utilisateurs/{id}/suspendre, /reactiver, /admin/offres/{id}/signaler | Users, Moderation | Partial | pas de file de signalements |
| CU31 | Gérer les référentiels et la politique de matching | Administrateur | aucun | aucun | Missing | Domaine, Ville, CritereMatching absents |
| CU32 | Consulter les indicateurs de suivi | Admin, Représentant | GET /admin/statistiques | Statistics | Partial | pas d'indicateurs pour l'organisme |
| CU33 | Contrôler la recevabilité | (inclus) | dans POST /etudiant/candidatures | | Partial | contrôles dispersés, pas de date limite, pas de liste des échecs |
| CU34 | Calculer ou actualiser les recommandations | (inclus) | à la demande dans GET /recommandations | | Partial | pas de recalcul en arrière-plan à la publication |
| CU35 | Notifier un événement métier | (inclus) | app/notify.py | | Partial | pas d'email, types libres |
| CU36 | Consulter l'explication d'un candidat recommandé | Représentant | explication stockée dans la candidature | Candidate detail | Partial | seulement pour les candidats qui ont postulé (CU22 absent) |

Résumé avant travaux : Done 3, Partial 20, Missing 13.

## 2. Diagramme de classes (section 5.1)

| Classe du document | Aujourd'hui | État | Correspondance / manque |
|---|---|---|---|
| Utilisateur {abstrait} | `utilisateur` (id, email, mot_de_passe_hash, role, statut, date_creation) | Renamed | motDePasse → mot_de_passe_hash, dateInscription → date_creation; méthodes absentes (sInscrire, sAuthentifier, seDeconnecter, reinitialiserMotDePasse, consulterNotifications) |
| Etudiant | `etudiant` (nom, prenom, telephone, universite, niveau_etude, ville) | Partial | filiere absente, niveau = niveau_etude; méthodes absentes |
| RepresentantOrganisme | — | Missing | aujourd'hui l'Entreprise est le compte |
| Administrateur | rôle `admin` sans table | Missing | niveauAcces absent |
| Organisme | `entreprise` (nom, secteur, ville, description, site_web, statut, date_validation) | Renamed | raisonSociale = nom, adresse absente; valider(), refuser() absents |
| OffreStage | `offre_stage` | Partial | remuneration absente, ville en texte, domaine absent; publier(), suspendre(), cloturer(), modifier(), estOuverte() absents |
| CV | `cv` | Partial | version, estActif absents |
| Candidature | `candidature` | Partial | lettreMotivation = message; méthodes absentes |
| ScoreMatching | colonnes `score_matching`, `detail_matching` de candidature | Partial | pas de classe séparée |
| Entretien | `entretien` (mode, lieu, commentaire) | Partial | lien absent (dans lieu) |
| PropositionPFE | — | Missing | |
| Message | — | Missing | |
| Notification | `notification` (type libre, message, lien, lue, date_creation) | Partial | type non énuméré, dateEnvoi = date_creation |
| Signalement | — (motif_signalement sur l'offre) | Missing | |
| Favori | — | Missing | classe d'association |
| PreferenceEtudiant | — | Missing | |
| AnalyseCV | `analyse_cv` (score_ats, label, rapport JSON, plan JSON) | Renamed | pointsForts, competencesManquantes, suggestions dans le JSON `rapport` |
| CritereMatching | — | Missing | poids fixes dans le module IA (0,6 / 0,4) |
| Competence | `competence` | Present | |
| Domaine | — | Missing | |
| Ville | — (texte) | Missing | |

Associations : Organisme ◆ RepresentantOrganisme absente (1 compte = 1 entreprise); Organisme ◆ OffreStage présente (entreprise_id, cascade);
Administrateur → Organisme absente; Etudiant ◆ CV présente; Etudiant ◆ PreferenceEtudiant absente; CV ◆ AnalyseCV présente (0..1);
Favori absente; Candidature — OffreStage, — CV, — Etudiant présentes; Candidature — ScoreMatching fusionnée; Candidature ◆ Entretien présente;
Candidature ◆ Message et — PropositionPFE absentes; OffreStage — Competence présente (offre_competence, ordonnée); OffreStage ◆ CritereMatching,
→ Ville, → Domaine absentes; CV — Competence en JSON (pas de table); Utilisateur — Signalement absente; Utilisateur → Notification présente.

## 3. Énumérations

| Énumération | Document | Code | Écart |
|---|---|---|---|
| StatutCompte | EN_ATTENTE, ACTIF, SUSPENDU | actif, suspendu | EN_ATTENTE absent, minuscules |
| StatutOrganisme | EN_ATTENTE_VERIFICATION, VERIFIE, REFUSE | en_attente, validee, rejetee | noms différents |
| StatutOffre | BROUILLON, PUBLIEE, SUSPENDUE, CLOTUREE | brouillon, publiee, fermee, signalee | SUSPENDUE absent, fermee ≠ CLOTUREE, signalee en trop |
| StatutCandidature | EN_ATTENTE, PRESELECTIONNEE, ACCEPTEE, REFUSEE, RETIREE | soumise, preselectionnee, entretien, acceptee, refusee, retiree | soumise ≠ EN_ATTENTE, `entretien` en trop |
| StatutEntretien | PLANIFIE, CONFIRME, ANNULE, TERMINE | propose, confirme, annule, termine | propose ≠ PLANIFIE |
| StatutProposition | ENVOYEE, ACCEPTEE, REFUSEE, EXPIREE | — | absent |
| StatutSignalement | OUVERT, TRAITE, REJETE | — | absent |
| TypeNotification | CANDIDATURE, PRESELECTION, DECISION, ENTRETIEN, PROPOSITION, MESSAGE, VALIDATION_ORGANISME | chaînes libres (nouvelle_candidature, entretien_propose, …) | non énuméré |

## 4. Règles d'état

| Objet | Contrôle aujourd'hui |
|---|---|
| Candidature | `retirer` refuse seulement les statuts finaux; `statut` (entreprise) accepte n'importe quel statut sauf `retiree` (REFUSEE → ACCEPTEE possible); entretien met le statut à `entretien`. Pas de table de transitions. |
| Offre | publier si entreprise validée; fermer depuis n'importe quel statut; rouvrir une offre fermée possible; pas de contrôle des champs obligatoires. |
| Organisme | valider/rejeter depuis n'importe quel statut (rejetee → validee possible). |
| Entretien | contrôles locaux (`propose` → confirme/annule, confirme → annule, confirme → termine); création possible pour une candidature `soumise` et à une date passée. |
| Proposition, Signalement | inexistants. |
| Compte | suspendre/réactiver (pas d'EN_ATTENTE). |

## 5. Besoins non fonctionnels (2.3)

| Exigence | Aujourd'hui |
|---|---|
| bcrypt | Oui (`app/security.py`, 12 tours) |
| Accès par rôle | Oui (`require_role`) |
| Candidature visible seulement par l'étudiant et l'organisme | Oui dans les routes (404 sinon), pas de test dédié inter-organismes |
| Confidentialité (consentement, suppression) | Non |
| Recommandations < 2 s | Non mesuré; résultat mis en cache par CV et jeu d'offres |
| Recalcul du matching en arrière-plan | Non |
| Disponibilité 99 % (health + restart) | `/health` oui; pas de `restart:` dans Docker Compose, pas de healthcheck backend |
| Interface responsive | Non vérifié à 390 px (menu latéral fixe) |
| Interface en français | Non (anglais) |
| Politique de matching paramétrable sans code | Non (poids dans le module IA, variables d'environnement) |
| Notification interne garantie, email optionnel | Notification interne oui (même transaction), pas d'email |

## Plan

Le modèle est réécrit d'abord (A) : Organisme + RepresentantOrganisme, Administrateur, PreferenceEtudiant, Favori, PropositionPFE,
Message, Signalement, CritereMatching, Domaine, Ville, historique des statuts, statuts en MAJUSCULES, avec une migration Alembic et
le seed demo-v1 inchangé côté IA (mêmes offres, mêmes textes, mêmes compétences dans le même ordre, pour que le cache replay réponde).
Ensuite un module unique de transitions (B) avec les méthodes du diagramme de classes en camelCase sur les entités, la recevabilité
(CU33) en une fonction et les notifications (CU35) avec un prestataire email qui écrit dans la console et ne peut jamais annuler
l'événement. Puis les CU par niveau (C), l'interface en français et responsive avec les espaces Visiteur, Étudiant, Représentant et
Administrateur (D), les tests pytest et Playwright (E) et le dossier `deliverables/`. Aucun changement dans `ai_module` : la
politique de matching configurable est appliquée par le backend sur les deux composantes que le module renvoie déjà
(`s_sem`, `c_comp`), sans nouvel appel IA.


## 6. After the work (final)

Branch `feat/pfe-connect`, 5 Dec 2026. Checked with the backend suite (163 pytest tests, `tests/pytest-junit.xml`) and
the browser suite (golden path, one smoke test per use case, sign-in and dictionaries: `tests/junit.xml` and
`tests/playwright-report/`).

### Use cases

**36 of 36 Done** (before: Done 3, Partial 20, Missing 13). Each one has its routes (`api/endpoints_by_use_case.md`),
its screen for the right role, and a passing browser test; 14 of them are also played end to end by the golden path.
The included use cases are checked through the screens that trigger them: CU33 (admissibility, before "Postuler"),
CU34 (recommendations, recomputed in the background when an offer is published), CU35 (notifications, plus an email
provider that writes to the console and can never cancel the event).

### Class diagram, enumerations, states

| Item | After |
|---|---|
| Classes (5.1) | All 21, with the attributes and the methods of the document (`class_mapping.md`). Entreprise is gone: Organisme + RepresentantOrganisme. Three tables added: `offre_competence`, `cv_competence`, `historique_candidature` |
| Enumerations | The 8 enumerations with exactly the document's values, UPPERCASE. One value added: `TypeNotification.MODERATION` |
| State machines | One table per object in `backend/app/etats.py`; every route goes through it; anything else answers 409 with a French message. 77 state tests pass (`tests/state_transitions.md`). The 5 states of the Candidature diagram are the 5 values of StatutCandidature |
| Vocabulary | No "Entreprise" in the UI, the API or the data; "Organisation" in English, never "Company" (checked by `e2e/i18n-keys.spec.ts`) |

### Non-functional needs (2.3)

| Need | After |
|---|---|
| Interface in French | French by default from one dictionary, with an English switch (same keys, checked) |
| Responsive | Checked at 390 px and 1366 px; tables become lists on phones. Screenshots of the 3 prototype screens in `screenshots/` |
| Confidentiality | Consent date, data export and account deletion (CU04); applications visible only to the student and the organisme (tested) |
| Matching policy without code | CU31: weights and required levels edited by the administrator, scores recomputed |
| Background recomputation | CU34 runs after publication |
| Availability | `/health`, health checks and `restart: unless-stopped` on every Compose service |
| Notifications | Internal notification in the same transaction; email through a console provider that never fails the event |
| Dates | Stored in UTC, shown and typed in Tunis time |

### Differences from the document, on purpose

- **Prototype screen 1.** As in the document, each recommended offer has a « Pourquoi ? » button that opens the
  explanation (fetched on demand when it was not computed with the list). The card also shows the score breakdown,
  the skills present and missing, and the skills to work on, from the mockup Aziz sent.
- **Brand.** The product is called STAGI. The document's name, PFE Connect, is kept only for the Compose project and
  the database name, which the user never sees.
- **AI texts** (ATS report, advice, explanations) come from the frozen AI module and are not translated by the switch.
- **Backend error messages** other than the sign-in codes are in French only.
- **The corrected use case PDF** (`DCU_PFE_CONNECT_corrige.pdf`) is not in the repository; the use case list of the
  document was the reference.
