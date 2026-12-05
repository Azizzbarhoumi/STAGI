# Class diagram to code

How each class of section 5.1 of `docs/PFE_Connect_base_de_travail_UML.md` is stored and where its methods live.
Tables and columns are in `backend/app/models.py` (SQLAlchemy, Alembic migration), statuses and transitions in
`backend/app/etats.py`. Columns are in snake_case; the methods keep the camelCase names of the diagram, so the
design sequences (5.2) can be read in the code.

## Classes

| Class (5.1) | Table | Attributes: document → column | Methods: document → code |
|---|---|---|---|
| Utilisateur {abstract} | `utilisateur` | id; email; motDePasse → `mot_de_passe_hash` (bcrypt); dateInscription → `date_inscription`; statut : StatutCompte. Extra: `role`, `date_consentement`, `recevoir_emails`, `version_jeton` (sign-out of every token) | sAuthentifier, seDeconnecter, reinitialiserMotDePasse, consulterNotifications on the entity; verifierEmail, suspendre, reactiver (account state machine); sInscrire is the `Compte` initial transition and `POST /auth/inscription/*` |
| Etudiant | `etudiant` | nom, prenom, telephone, ville, filiere, niveau. Extra: `etablissement`, `profil_visible` (CU21, visible by default, the student can hide it) | gererProfil, importerCV, ajouterFavori, deposerCandidature, retirerCandidature, repondreProposition, confirmerEntretien on the entity; consulterRecommandations → `GET /etudiant/recommandations` (`ai_service.recommandations`); rechercherOffres → `GET /offres` filters (`queries.py`) |
| RepresentantOrganisme | `representant_organisme` | nom, prenom, fonction; `organisme_id` | creerOffre, publierOffre, consulterCandidatures, decider, planifierEntretien, envoyerProposition on the entity |
| Administrateur | `administrateur` | niveauAcces → `niveau_acces` | verifierOrganisme, modererSignalement on the entity; gererReferentiel, parametrerMatching, consulterIndicateurs are the admin routes of the same names (`routers/admin.py`) |
| Organisme | `organisme` | id; raisonSociale → `raison_sociale`; secteur; adresse; siteWeb → `site_web`; description; statut : StatutOrganisme. Extra: `justificatif`, `motif_refus`, `date_verification`, `verifie_par_id` | valider, refuser |
| OffreStage | `offre_stage` | id, titre, description, duree, remuneration, datePublication → `date_publication`, dateLimite → `date_limite`, statut : StatutOffre; `ville_id`, `domaine_id` | publier, suspendre, cloturer, modifier, estOuverte; `champsManquants` (checked by publier) |
| CV | `cv` | id; fichierPDF → `fichier_pdf`; texteExtrait → `texte_extrait`; version; dateImport → `date_import`; estActif → `est_actif` | verifierFormat, extraireTexte |
| Candidature | `candidature` | id; dateDepot → `date_depot`; lettreMotivation → `lettre_motivation`; statut : StatutCandidature; `cv_id`. Extra: `date_maj` | verifierRecevabilite (CU33), preselectionner, accepter, refuser, retirer; `refuserSurCloture` for the "[offre clôturée]" row of 5.3 |
| ScoreMatching | `score_matching` | id, valeur, detail (JSON: `s_sem`, `c_comp`, skills present and missing), dateCalcul → `date_calcul` | calculer (policy of CritereMatching applied to the two components the AI module returns) |
| Entretien | `entretien` | id; dateHeure → `date_heure` (UTC, shown in Tunis time); lieu; lien; statut : StatutEntretien. Extra: `commentaire`, `annule_par` | planifier, confirmer, annuler, terminer |
| PropositionPFE | `proposition_pfe` | id; sujet; dateEnvoi → `date_envoi`; statut : StatutProposition. Extra: `date_expiration` (7 days), `date_reponse` | accepter, refuser; also envoyer, expirer, estExpiree (the EXPIREE value needs them) |
| Message | `message` | id; contenu; dateEnvoi → `date_envoi`; lu; `auteur_id` | envoyer |
| Notification | `notification` | id; type : TypeNotification; message; dateEnvoi → `date_envoi`; lue. Extra: `lien` | marquerCommeLue |
| Signalement | `signalement` | id; motif; dateSignalement → `date_signalement`; statut : StatutSignalement. Extra: `cible_type`, `cible_id`, `decision`, `traite_par_id`, `date_traitement` | traiter(decision) |
| Favori (association class) | `favori` | dateAjout → `date_ajout`; key (`etudiant_id`, `offre_id`) | none (as in the document) |
| PreferenceEtudiant | `preference_etudiant` | modeStage → `mode_stage`; dureeSouhaitee → `duree_souhaitee`; dateDebutDispo → `date_debut_dispo`; dateFinDispo → `date_fin_dispo`. Extra: `domaine_id`, `ville_id` | definir |
| AnalyseCV | `analyse_cv` | scoreATS → `score_ats`; dateAnalyse → `date_analyse`; pointsForts, competencesManquantes, suggestions are read from the stored AI report (`rapport`, `plan`) | pointsForts(), competencesManquantes(), suggestions(), genererRapport() |
| CritereMatching | `critere_matching` | poids; niveauRequis → `niveau_requis`; `critere`, `offre_id` (null = platform policy) | modifierPoids |
| Competence, Domaine, Ville | `competence`, `domaine`, `ville` | id, libelle / nom | none |

## Classes added by the code (not in the diagram)

| Table | Why |
|---|---|
| `offre_competence` | OffreStage 0..* — 1..* Competence, with the order of the skills (the AI replay cache needs it). |
| `cv_competence` | CV 0..* — 0..* Competence. |
| `historique_candidature` | CU14 "suivre ses candidatures et leur historique": one row per status change, with the actor. |

## Associations (5.1)

| Association | Code |
|---|---|
| Utilisateur 1 → 0..* Notification | `notification.utilisateur_id` |
| Organisme 1 ◆ 1..* RepresentantOrganisme | `representant_organisme.organisme_id`, cascade delete |
| Organisme 1 ◆ 0..* OffreStage | `offre_stage.organisme_id`, cascade delete |
| Administrateur 1 → 0..* Organisme (vérifie) | `organisme.verifie_par_id` |
| Etudiant 1 ◆ 0..* CV; Etudiant 1 ◆ 0..1 PreferenceEtudiant; CV 1 ◆ 0..* AnalyseCV | `cv.etudiant_id`; `preference_etudiant.etudiant_id` (unique); `analyse_cv.cv_id` is unique, so a CV keeps one analysis (0..1, the latest): a new analysis replaces it, and each CV version has its own |
| Etudiant 0..* — 0..* OffreStage via Favori | `favori` |
| Etudiant 1 — 0..* Candidature; Candidature 0..* — 1 OffreStage; Candidature 0..* — 1 CV | `candidature.etudiant_id`, `offre_id`, `cv_id` |
| Candidature 1 — 0..1 ScoreMatching | `score_matching.candidature_id` (unique) |
| Candidature 1 ◆ 0..* Entretien, 0..* Message; 1 — 0..1 PropositionPFE | `entretien`, `message`, `proposition_pfe` (unique) by `candidature_id` |
| OffreStage — Competence; ◆ CritereMatching; → Ville; → Domaine | `offre_competence`; `critere_matching.offre_id`; `offre_stage.ville_id`, `domaine_id` |
| CV 0..* — 0..* Competence | `cv_competence` |
| Utilisateur 1 — 0..* Signalement | `signalement.auteur_id` |

## Enumerations

The eight enumerations of 5.1 are `StrEnum` classes in `backend/app/etats.py`, with exactly the values of the document,
stored in UPPERCASE. One value was added: `TypeNotification.MODERATION`, for the outcome of a report or of an
account moderation (CU28, CU30), which no value of the document covers.
