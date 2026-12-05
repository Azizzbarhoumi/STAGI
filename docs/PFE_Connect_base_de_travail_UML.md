# **PFE Connect : base de travail UML**

Dec 5, 2026 · @Taha

## **Objectif et répartition**

Les tâches sont regroupées par sujet : ce qui est lié va à la même personne. Chaque personne fait sa partie de A à Z : diagrammes, section du rapport, slides, et elle présente ses slides lundi. Tout ce qu'il faut (noms, scénarios, classes, méthodes, statuts) est dans ce document : personne n'attend personne.

### **Personne 1 : le problème et les besoins**

* Description globale : contexte, problématique, existant, solutions existantes, but (section 1\)  
* Acteurs et leurs rôles (2.1)  
* Besoins fonctionnels par acteur (2.2)  
* Besoins non fonctionnels (2.3)  
* Rapport : sections 1 et 2  
* Slides : 1 à 5

### **Personne 2 : les cas d'utilisation**

* Diagramme de cas d'utilisation : vue globale \+ vue parcours étudiant (section 3\)  
* Les 5 descriptions textuelles de ces CU : CU13, CU20, CU23, CU24, CU29 (4.1)  
* Rapport : sections 3 et 4.1  
* Slides : 6 à 8

### **Personne 3 : les flux d'analyse**

* 3 DSS : CU13, CU20, CU23 (4.2)  
* Diagramme d'activités : du dépôt à la décision  
* Rapport : section 4.2 \+ diagramme d'activités  
* Slides : 9 et 10

### **Personne 4 : la structure et les séquences de conception**

* Diagramme de classes corrigé (5.1)  
* 2 diagrammes de séquence de conception : CU13, CU23 (5.2)  
* Rapport : sections 5.1 et 5.2  
* Slides : 11 et 12

### **Personne 5 : le cycle de vie et le prototype**

* Diagramme d'états-transitions de Candidature (5.3)  
* Prototype : 3 écrans (offres recommandées, détail \+ postuler, candidatures reçues)  
* Rapport : section 5.3 \+ annexe prototype  
* Slides : 13 et 14

### **Support et rapport partagés (pas d'assemblage final)**

* Avant de commencer : un seul support partagé (Google Slides ou Canva) et un seul rapport partagé (Google Docs), avec le thème fixé et les slides réservées à chacun  
* Chacun écrit directement à sa place : quand tout le monde a fini, le support et le rapport sont déjà complets  
* Relecture finale : le premier qui termine passe la checklist de cohérence

Dans le rapport, chaque diagramme est accompagné de 3 à 5 lignes d'explication et des choix de conception (pourquoi telle relation, tel statut).

## **Conventions communes**

* **Outil** : draw.io (app.diagrams.net) ou PlantUML. Tout le groupe utilise le même outil pour un rendu homogène.  
* **Noms** : classes en PascalCase (`OffreStage`), méthodes en camelCase (`deposerCandidature()`), statuts en MAJUSCULES (`PRESELECTIONNEE`), sans accents dans le code UML.  
* **Acteurs** : exactement les noms de la section Acteurs. On dit « Organisme » et « Représentant d'organisme », jamais « Entreprise ».  
* **CU** : toujours avec leur numéro (CU13 Déposer une candidature).  
* **Export** : PNG fond blanc \+ le fichier source, dans le dossier Drive partagé.  
* **Nom des fichiers** : `<section>_<type>_<CU>.png`, par exemple `4.2_DSS_CU13.png`, `5.1_classes.png`, `5.3_etats_candidature.png`.  
* **don't**un message dans un diagramme de séquence de conception \= une méthode qui existe dans le diagramme de classes.

## **1\. Description globale (P1)**

PFE Connect est une plateforme web qui met en relation les étudiants en fin de cycle et les organismes qui proposent des sujets de PFE, avec un matching automatique entre CV et offres.

**Contexte** : chaque année, les étudiants ingénieurs doivent trouver un stage de PFE de 4 à 6 mois. Les organismes (entreprises, laboratoires, startups) publient leurs sujets de façon dispersée.

**Existant (état des lieux)** :

* Offres diffusées par email, groupes Facebook/LinkedIn, affichage à l'école  
* Candidatures envoyées par email, suivies dans des fichiers Excel  
* Aucun historique, aucune visibilité sur l'avancement d'une candidature

**Problématique** :

* L'étudiant ne voit pas toutes les offres et postule à l'aveugle  
* L'organisme reçoit beaucoup de CV non adaptés et les trie à la main  
* L'administration n'a aucun indicateur (nombre d'étudiants placés, offres actives)

**Solutions existantes** :

| Solution | Point fort | Limite pour le PFE |
| ----- | ----- | ----- |
| LinkedIn | Grand réseau | Pas spécifique au PFE, pas de suivi |
| Indeed / Tanitjobs | Beaucoup d'offres | Orienté emploi, pas de matching par compétences |
| Plateformes internes d'écoles | Liées à l'école | Peu d'organismes, pas de recommandation |

**But** : une plateforme unique qui centralise les offres PFE, recommande les offres adaptées au CV de l'étudiant (score de matching), permet de suivre chaque candidature jusqu'à la décision et donne à l'administration des indicateurs de suivi.

## **2\. Capture des besoins**

### **2.1 Acteurs**

| Acteur | Type | Rôle |
| ----- | ----- | ----- |
| Visiteur | Principal | Non connecté : consulte les offres publiques, crée un compte |
| Utilisateur authentifié {abstrait} | Principal (généralisation) | Parent commun : compte, notifications, signalements |
| Étudiant | Principal | Gère son profil et ses CV, consulte les recommandations, postule, suit ses candidatures |
| Représentant d'organisme | Principal | Agit pour son organisme : publie les offres, examine les candidatures, planifie les entretiens |
| Administrateur | Principal | Vérifie les organismes, modère, gère les référentiels, consulte les indicateurs |
| Prestataire email | Secondaire (système externe) | Envoie les emails (vérification, mot de passe, notifications) |

Étudiant, Représentant d'organisme et Administrateur héritent de Utilisateur authentifié. Le moteur de matching et l'horloge sont internes au système : ce ne sont pas des acteurs.

### **2.2 Besoins fonctionnels par acteur**

**Visiteur** : consulter les offres et organismes publics (CU05), créer un compte et vérifier son email (CU01), s'authentifier (CU02), réinitialiser son mot de passe (CU03).

**Tout utilisateur authentifié** : gérer son compte et sa confidentialité (CU04), consulter ses notifications et préférences (CU27), signaler un contenu ou un compte (CU28).

**Étudiant** :

* Gérer son profil (CU06), ses CV versionnés (CU07), sa recherche et ses disponibilités (CU08)  
* Rechercher et filtrer les offres (CU09), gérer ses favoris (CU10)  
* Consulter les offres recommandées (CU11) et l'explication du matching (CU12)  
* Déposer (CU13), suivre (CU14) et retirer (CU15) une candidature  
* Répondre à une proposition de PFE (CU16)  
* Participer aux entretiens (CU24) et échanger des messages (CU26)

**Représentant d'organisme** :

* Créer et mettre à jour l'organisme (CU17), gérer ses membres (CU18)  
* Rédiger (CU19) puis publier, suspendre ou clôturer une offre (CU20)  
* Rechercher des profils (CU21), consulter les candidats recommandés (CU22) et leur explication (CU36)  
* Examiner et décider sur une candidature (CU23), planifier un entretien (CU24), envoyer une proposition (CU25), échanger des messages (CU26)  
* Consulter les indicateurs de son organisme (CU32)

**Administrateur** : vérifier les organismes (CU29), modérer les signalements et comptes (CU30), gérer les référentiels et la politique de matching (CU31), consulter les indicateurs globaux (CU32).

### **2.3 Besoins non fonctionnels (P1)**

* **Sécurité** : mots de passe hachés (bcrypt), HTTPS, accès par rôle, une candidature n'est visible que par l'étudiant et l'organisme concerné  
* **Confidentialité** : conformité aux principes RGPD / loi tunisienne 2004-63 (consentement, suppression du compte)  
* **Performance** : page de recommandations en moins de 2 s, recalcul du matching en arrière-plan  
* **Disponibilité** : 99 % pendant la période de recherche de PFE  
* **Ergonomie** : interface responsive (mobile et ordinateur), en français  
* **Maintenabilité** : architecture en couches, politique de matching paramétrable sans changer le code  
* **Fiabilité** : chaque événement métier produit une notification interne garantie, l'email reste optionnel

## **3\. Diagramme de cas d'utilisation (P2)**

Le diagramme officiel est le PDF corrigé (DCU\_PFE\_CONNECT\_corrige.pdf, CU01 à CU36). L'ancien diagramme dessiné à la main est abandonné. Sur les slides : la vue globale \+ une ou deux vues partielles (parcours étudiant, parcours organisme).

| Paquetage | CU |
| ----- | ----- |
| Accès et compte | CU01 Créer un compte et vérifier son email · CU02 S'authentifier et terminer sa session · CU03 Réinitialiser son mot de passe · CU04 Gérer son compte et sa confidentialité · CU05 Consulter les offres et organismes publics · CU27 Consulter ses notifications et préférences · CU28 Signaler un contenu ou un compte |
| Parcours étudiant | CU06 Gérer son profil étudiant · CU07 Gérer ses CV versionnés · CU08 Définir sa recherche et ses disponibilités · CU09 Rechercher et filtrer les offres · CU10 Gérer ses offres favorites · CU11 Consulter les offres recommandées · CU12 Consulter l'explication d'un matching · CU13 Déposer une candidature · CU14 Suivre ses candidatures et leur historique · CU15 Retirer une candidature · CU16 Répondre à une proposition de PFE |
| Parcours organisme | CU17 Créer et mettre à jour un organisme · CU18 Gérer les membres d'un organisme · CU19 Rédiger et modifier une offre PFE · CU20 Publier, suspendre ou clôturer une offre · CU21 Rechercher des profils étudiants visibles · CU22 Consulter les candidats recommandés · CU23 Examiner et décider sur une candidature · CU24 Planifier et gérer un entretien · CU25 Envoyer une proposition de PFE · CU26 Échanger des messages sur une candidature · CU36 Consulter l'explication d'un candidat recommandé |
| Administration | CU29 Vérifier les organismes · CU30 Modérer les signalements et comptes · CU31 Gérer les référentiels et la politique de matching · CU32 Consulter les indicateurs de suivi |
| Comportements inclus | CU33 Contrôler la recevabilité d'une candidature · CU34 Calculer ou actualiser les recommandations · CU35 Notifier un événement métier |

**Relations à connaître par cœur** (questions probables) :

* CU13 «include» CU33 et CU35 : déposer une candidature contrôle toujours sa recevabilité et notifie l'organisme  
* CU11 et CU22 «include» CU34 : afficher des recommandations les calcule  
* CU12 «extend» CU11 et CU36 «extend» CU22, condition \[raisons demandées\]  
* S'authentifier n'est pas inclus partout : c'est une précondition des CU protégés (note en bas du diagramme)

## **4.1 Descriptions textuelles (P2)**

P2 met chaque fiche au propre dans le format du cours (tableau : titre, acteurs, pré/postconditions, scénario nominal, alternatifs, exceptions). P3 et P4 dessinent leurs diagrammes à partir de ces mêmes scénarios.

### **CU13 Déposer une candidature**

* **Acteur principal** : Étudiant. **Secondaire** : Prestataire email  
* **Préconditions** : étudiant authentifié, au moins un CV importé, offre au statut PUBLIEE  
* **Postconditions** : candidature créée au statut EN\_ATTENTE, score de matching calculé, organisme notifié  
* **Scénario nominal** :  
  1. L'étudiant consulte le détail d'une offre et clique sur « Postuler ».  
  2. Le système affiche le formulaire (choix du CV, lettre de motivation).  
  3. L'étudiant choisit un CV, saisit sa lettre et valide.  
  4. Le système contrôle la recevabilité (CU33) : offre ouverte, date limite non dépassée, pas de candidature déjà déposée.  
  5. Le système crée la candidature et calcule le score de matching.  
  6. Le système notifie le représentant de l'organisme (CU35).  
  7. Le système confirme le dépôt à l'étudiant.  
* **Alternatif** : 3a. Aucun CV : le système propose d'en importer un (CU07), puis reprend en 2\.  
* **Exceptions** : 4a. Offre clôturée ou date dépassée : message d'erreur, fin. 4b. Candidature déjà déposée : message, redirection vers CU14.

### **CU20 Publier, suspendre ou clôturer une offre**

* **Acteur** : Représentant d'organisme  
* **Préconditions** : représentant authentifié, organisme au statut VERIFIE, offre rédigée (CU19)  
* **Postconditions** : offre au statut PUBLIEE (ou SUSPENDUE / CLOTUREE), recommandations recalculées  
* **Scénario nominal (publier)** :  
  1. Le représentant ouvre la liste de ses offres et choisit une offre en BROUILLON.  
  2. Il clique sur « Publier ».  
  3. Le système vérifie que les champs obligatoires sont remplis (titre, description, compétences, durée, date limite).  
  4. Le système passe l'offre à PUBLIEE et enregistre la date de publication.  
  5. Le système recalcule les recommandations des étudiants (CU34).  
  6. Le système confirme la publication.  
* **Alternatifs** : 1a. Offre PUBLIEE : le représentant choisit « Suspendre » ou « Clôturer » ; les candidats en cours sont notifiés (CU35).  
* **Exceptions** : 3a. Champ manquant : le système indique les champs à compléter. Organisme non vérifié : publication refusée.

### **CU23 Examiner et décider sur une candidature**

* **Acteur** : Représentant d'organisme  
* **Préconditions** : représentant authentifié, candidature EN\_ATTENTE ou PRESELECTIONNEE sur une offre de son organisme  
* **Postconditions** : statut mis à jour (PRESELECTIONNEE, ACCEPTEE ou REFUSEE), étudiant notifié  
* **Scénario nominal** :  
  1. Le représentant ouvre les candidatures d'une offre, triées par score de matching.  
  2. Il ouvre une candidature : profil, CV, lettre, score.  
  3. Il choisit une décision : présélectionner, accepter ou refuser.  
  4. Le système vérifie que la transition est autorisée et met à jour le statut.  
  5. Le système notifie l'étudiant (CU35).  
* **Alternatif** : 3a. Présélection : le représentant peut enchaîner sur la planification d'un entretien (CU24).  
* **Exceptions** : 4a. Candidature retirée entre-temps : message, aucune décision enregistrée.

### **CU24 Planifier et gérer un entretien**

* **Acteurs** : Représentant d'organisme (principal), Étudiant  
* **Préconditions** : candidature au statut PRESELECTIONNEE  
* **Postconditions** : entretien créé au statut PLANIFIE puis CONFIRME par l'étudiant  
* **Scénario nominal** :  
  1. Le représentant choisit « Planifier un entretien » sur une candidature présélectionnée.  
  2. Il saisit la date, l'heure et le lieu ou le lien de visioconférence.  
  3. Le système vérifie que la date est future et crée l'entretien (PLANIFIE).  
  4. Le système notifie l'étudiant (CU35).  
  5. L'étudiant confirme ; le système passe l'entretien à CONFIRME et notifie le représentant.  
* **Alternatif** : 5a. L'étudiant ou le représentant annule : statut ANNULE, l'autre partie est notifiée.  
* **Exception** : 3a. Date passée : message d'erreur.

### **CU29 Vérifier les organismes**

* **Acteur** : Administrateur. **Secondaire** : Prestataire email  
* **Préconditions** : administrateur authentifié, organisme au statut EN\_ATTENTE\_VERIFICATION  
* **Postconditions** : organisme VERIFIE (peut publier) ou REFUSE, représentant notifié  
* **Scénario nominal** :  
  1. L'administrateur ouvre la liste des organismes en attente.  
  2. Il consulte la fiche (raison sociale, secteur, site web, justificatifs).  
  3. Il valide l'organisme.  
  4. Le système passe l'organisme à VERIFIE.  
  5. Le système notifie le représentant par notification interne et par email.  
* **Alternatif** : 3a. Il refuse avec un motif : statut REFUSE, notification avec le motif.

## **4.2 Diagrammes de séquence système (P3)**

Un DSS montre l'acteur et le système comme une seule boîte noire « :Système ». Pas de classes internes. Les messages suivent exactement les scénarios de la section 4.1. Utiliser `alt` pour les exceptions et `ref` pour les CU inclus.

### **DSS CU13 Déposer une candidature**

Lignes de vie : Étudiant, :Système.

1. Étudiant → Système : consulterOffre(idOffre) ; retour : détail de l'offre  
2. Étudiant → Système : postuler(idOffre) ; retour : formulaire avec la liste des CV  
3. Étudiant → Système : soumettreCandidature(idCV, lettre)  
4. Système → Système : verifierRecevabilite()  
5. Fragment **alt** :  
   * \[recevable\] : creerCandidature(), calculerScore(), **ref** CU35 Notifier ; retour : confirmation du dépôt  
   * \[sinon\] : retour : message d'erreur (offre clôturée ou déjà postulé)

### **DSS CU20 Publier une offre**

Lignes de vie : Représentant d'organisme, :Système.

1. Représentant → Système : consulterMesOffres() ; retour : liste des offres  
2. Représentant → Système : publierOffre(idOffre)  
3. Système → Système : verifierChampsObligatoires()  
4. Fragment **alt** :  
   * \[offre complète et organisme vérifié\] : changerStatut(PUBLIEE), **ref** CU34 Calculer les recommandations ; retour : offre publiée  
   * \[sinon\] : retour : liste des champs à compléter

### **DSS CU23 Examiner et décider sur une candidature**

Lignes de vie : Représentant d'organisme, :Système.

1. Représentant → Système : consulterCandidatures(idOffre) ; retour : candidatures triées par score  
2. Représentant → Système : ouvrirCandidature(idCandidature) ; retour : profil, CV, lettre, score  
3. Représentant → Système : decider(idCandidature, decision)  
4. Fragment **alt** :  
   * \[transition autorisée\] : mettreAJourStatut(decision), **ref** CU35 Notifier ; retour : décision enregistrée  
   * \[candidature retirée\] : retour : action impossible

## **Diagramme d'activités : du dépôt à la décision (P3)**

Trois couloirs (swimlanes) : Étudiant, Système, Représentant d'organisme. À placer dans la partie Analyse sur les slides.

1. **Étudiant** : début ; consulter les offres recommandées ; choisir une offre ; remplir la candidature (CV, lettre)  
2. **Système** : contrôler la recevabilité ; décision \[recevable ?\]  
   * non : afficher l'erreur ; fin  
   * oui : barre de fourche (fork) en parallèle : calculer le score de matching / notifier l'organisme ; barre de jonction  
3. **Représentant d'organisme** : examiner la candidature ; décision \[intéressant ?\]  
   * non : refuser  
   * oui : présélectionner ; planifier un entretien  
4. **Étudiant** : confirmer l'entretien  
5. **Représentant d'organisme** : mener l'entretien ; décision \[retenu ?\] : accepter ou refuser ; nœud de fusion  
6. **Système** : notifier l'étudiant de la décision ; fin

## **5.1 Diagramme de classes corrigé (P4) et glossaire**

Ce diagramme remplace l'ancien. Changements : Entreprise devient Organisme \+ RepresentantOrganisme ; ajout de PropositionPFE, Message, Signalement ; Favori devient une classe d'association ; ajout des statuts RETIREE et SUSPENDUE ; disponibilités dans PreferenceEtudiant. Le diagramme d'objets est abandonné.

### **Classes principales**

| Classe | Attributs | Méthodes |
| ----- | ----- | ----- |
| Utilisateur {abstrait} | id, email, motDePasse, dateInscription, statut : StatutCompte | sInscrire(), sAuthentifier() : boolean, seDeconnecter(), reinitialiserMotDePasse(), consulterNotifications() |
| Etudiant | nom, prenom, telephone, ville, filiere, niveau | gererProfil(), importerCV(fichier) : CV, consulterRecommandations(), rechercherOffres(criteres), ajouterFavori(offre), deposerCandidature(offre, cv) : Candidature, retirerCandidature(c), repondreProposition(p, reponse), confirmerEntretien(e) |
| RepresentantOrganisme | nom, prenom, fonction | creerOffre() : OffreStage, publierOffre(o), consulterCandidatures(o), decider(c, decision), planifierEntretien(c, dateHeure) : Entretien, envoyerProposition(c) : PropositionPFE |
| Administrateur | niveauAcces | verifierOrganisme(org, decision), modererSignalement(s), gererReferentiel(), parametrerMatching(), consulterIndicateurs() |
| Organisme | id, raisonSociale, secteur, adresse, siteWeb, description, statut : StatutOrganisme | valider(), refuser() |
| OffreStage | id, titre, description, duree, remuneration, datePublication, dateLimite, statut : StatutOffre | publier(), suspendre(), cloturer(), modifier(), estOuverte() : boolean |
| CV | id, fichierPDF, texteExtrait, version, dateImport, estActif | verifierFormat() : boolean, extraireTexte() |
| Candidature | id, dateDepot, lettreMotivation, statut : StatutCandidature | verifierRecevabilite() : boolean, preselectionner(), accepter(), refuser(), retirer() |
| ScoreMatching | id, valeur, detail, dateCalcul | calculer(cv, offre) : float |
| Entretien | id, dateHeure, lieu, lien, statut : StatutEntretien | planifier(), confirmer(), annuler(), terminer() |
| PropositionPFE | id, sujet, dateEnvoi, statut : StatutProposition | accepter(), refuser() |
| Message | id, contenu, dateEnvoi, lu | envoyer() |
| Notification | id, type : TypeNotification, message, dateEnvoi, lue | marquerCommeLue() |
| Signalement | id, motif, dateSignalement, statut : StatutSignalement | traiter(decision) |
| Favori (classe d'association) | dateAjout |  |
| PreferenceEtudiant | modeStage, dureeSouhaitee, dateDebutDispo, dateFinDispo | definir() |
| AnalyseCV | scoreATS, pointsForts, competencesManquantes, suggestions, dateAnalyse | genererRapport() |
| CritereMatching | poids, niveauRequis | modifierPoids(p) |
| Competence, Domaine, Ville | id, libelle / nom |  |

### **Énumérations**

| Énumération | Valeurs |
| ----- | ----- |
| StatutCompte | EN\_ATTENTE, ACTIF, SUSPENDU |
| StatutOrganisme | EN\_ATTENTE\_VERIFICATION, VERIFIE, REFUSE |
| StatutOffre | BROUILLON, PUBLIEE, SUSPENDUE, CLOTUREE |
| StatutCandidature | EN\_ATTENTE, PRESELECTIONNEE, ACCEPTEE, REFUSEE, RETIREE |
| StatutEntretien | PLANIFIE, CONFIRME, ANNULE, TERMINE |
| StatutProposition | ENVOYEE, ACCEPTEE, REFUSEE, EXPIREE |
| StatutSignalement | OUVERT, TRAITE, REJETE |
| TypeNotification | CANDIDATURE, PRESELECTION, DECISION, ENTRETIEN, PROPOSITION, MESSAGE, VALIDATION\_ORGANISME |

### **Associations**

* Utilisateur 1 → 0..\* Notification (reçoit)  
* Organisme 1 ◆ 1..\* RepresentantOrganisme (emploie) ; Organisme 1 ◆ 0..\* OffreStage (publie)  
* Administrateur 1 → 0..\* Organisme (vérifie)  
* Etudiant 1 ◆ 0..\* CV (possède) ; Etudiant 1 ◆ 0..1 PreferenceEtudiant ; CV 1 ◆ 0..\* AnalyseCV  
* Etudiant 0..\* — 0..\* OffreStage via Favori  
* Etudiant 1 — 0..\* Candidature (dépose) ; Candidature 0..\* — 1 OffreStage (concerne) ; Candidature 0..\* — 1 CV (utilise)  
* Candidature 1 — 0..1 ScoreMatching ; Candidature 1 ◆ 0..\* Entretien ; Candidature 1 ◆ 0..\* Message ; Candidature 1 — 0..1 PropositionPFE  
* OffreStage 0..\* — 1..\* Competence (requiert) ; OffreStage 1 ◆ 0..\* CritereMatching ; OffreStage 0..\* → 1 Ville ; OffreStage 0..\* → 1 Domaine  
* CV 0..\* — 0..\* Competence (contient)  
* Utilisateur 1 — 0..\* Signalement (émet)

## **5.2 Diagrammes de séquence de conception (P4)**

Ici on ouvre la boîte noire : interface (boundary), contrôleur (control) et objets métier (entity) du diagramme de classes. Chaque message vers une entité doit être une méthode de la section 5.1. Les contrôleurs ne sont pas dans le diagramme de classes : c'est normal, ce sont des classes de conception (préciser à l'oral).

### **Séquence CU13 Déposer une candidature**

Lignes de vie : Étudiant, :PageOffre (interface), :CandidatureController (contrôleur), e:Etudiant, o:OffreStage, c:Candidature, :ScoreMatching, :Notification.

1. Étudiant → PageOffre : postuler(cv, lettre)  
2. PageOffre → CandidatureController : deposerCandidature(idEtudiant, idOffre, idCV, lettre)  
3. CandidatureController → o:OffreStage : estOuverte() ; retour : true  
4. CandidatureController → e:Etudiant : deposerCandidature(o, cv)  
5. e:Etudiant crée c:Candidature (message de création)  
6. c:Candidature → elle-même : verifierRecevabilite()  
7. Fragment **alt** :  
   * \[recevable\] : c retourne au contrôleur (statut EN\_ATTENTE) ; contrôleur crée ScoreMatching puis appelle calculer(cv, o) ; contrôleur crée une Notification (type CANDIDATURE) pour le représentant ; retour à l'interface : confirmation  
   * \[non recevable\] : erreur remontée jusqu'à l'interface, message d'erreur

### **Séquence CU23 Décider sur une candidature**

Lignes de vie : Représentant d'organisme, :PageCandidature (interface), :CandidatureController (contrôleur), r:RepresentantOrganisme, c:Candidature, :Notification.

1. Représentant → PageCandidature : choisirDecision(decision)  
2. PageCandidature → CandidatureController : decider(idCandidature, decision)  
3. CandidatureController → r:RepresentantOrganisme : decider(c, decision)  
4. Fragment **alt** sur la décision :  
   * \[PRESELECTIONNEE\] : r → c : preselectionner()  
   * \[ACCEPTEE\] : r → c : accepter()  
   * \[REFUSEE\] : r → c : refuser()  
5. c retourne le statut mis à jour ; r retourne ok au contrôleur  
6. Le contrôleur crée une Notification (type DECISION) pour l'étudiant  
7. Retour à l'interface : décision enregistrée

Contrôle à faire par P4 : `estOuverte()`, `deposerCandidature()`, `verifierRecevabilite()`, `calculer()`, `decider()`, `preselectionner()`, `accepter()`, `refuser()` existent bien dans la section 5.1.

## **5.3 Diagramme d'états-transitions : Candidature (P5)**

Les états sont exactement les valeurs de StatutCandidature. Chaque événement est une méthode de Candidature.

| État de départ | Événement \[garde\] / action | État d'arrivée |
| ----- | ----- | ----- |
| (initial) | deposerCandidature() \[recevable\] / calculer score, notifier organisme | EN\_ATTENTE |
| EN\_ATTENTE | preselectionner() / notifier étudiant | PRESELECTIONNEE |
| EN\_ATTENTE | refuser() / notifier étudiant | REFUSEE |
| PRESELECTIONNEE | accepter() / notifier étudiant | ACCEPTEE |
| PRESELECTIONNEE | refuser() / notifier étudiant | REFUSEE |
| EN\_ATTENTE, PRESELECTIONNEE | retirer() / notifier organisme | RETIREE |
| EN\_ATTENTE | \[offre clôturée\] / notifier étudiant | REFUSEE |
| ACCEPTEE, REFUSEE, RETIREE |  | (final) |

L'état composite PRESELECTIONNEE (avec l'entretien) est un bonus qui montre la maîtrise du cours. S'il charge trop le slide, P5 peut le retirer.

## **Prototype, plan des slides et checklist**

### **Prototype (P5, 3 écrans)**

| Écran | CU | Contenu |
| ----- | ----- | ----- |
| Offres recommandées | CU11, CU12 | Cartes d'offres avec score (ex. 87 %), bouton « Pourquoi ? » |
| Détail \+ Postuler | CU13 | Détail de l'offre, choix du CV, lettre, bouton Postuler |
| Candidatures reçues | CU23 | Liste triée par score, boutons Présélectionner / Accepter / Refuser |

Règle : aucun écran ni bouton qui n'existe pas dans les CU. Une capture ou 60 s de démo à la fin, pas plus.

### **Plan des slides (10 min, environ 14 slides)**

1. Titre, noms du groupe  
2. Contexte et problématique  
3. Existant et solutions existantes, but  
4. Acteurs  
5. Besoins fonctionnels et non fonctionnels  
6. Diagramme de CU global  
7. Une vue partielle (parcours étudiant)  
8. Descriptions textuelles (CU13 en détail, les 4 autres en annexe ou résumées)  
9. DSS (CU13 en grand, les 2 autres en petit)  
10. Diagramme d'activités  
11. Diagramme de classes  
12. Séquences de conception  
13. Diagramme d'états-transitions  
14. Prototype et conclusion

Chaque slide de diagramme : le diagramme \+ une phrase sur le choix de conception (ex. « Favori est une classe d'association car il porte une date »).

### **Checklist de cohérence (chacun pour sa partie, puis P1 à l'assemblage)**

* Aucun « Entreprise » nulle part : uniquement Organisme / Représentant d'organisme  
* Les 5 états du diagramme d'états \= les 5 valeurs de StatutCandidature  
* Chaque message vers une entité dans les séquences de conception \= une méthode de la section 5.1  
* Les DSS suivent les scénarios nominaux des descriptions textuelles, étape par étape  
* Les CU des descriptions, des DSS et des séquences portent leur numéro du DCU  
* Pas de fautes d'orthographe sur les diagrammes  
* Répétition chronométrée : 10 min maximum

### **Questions probables du jury**

* Pourquoi Utilisateur authentifié est abstrait ?  
* Quelle différence entre include et extend dans votre DCU ?  
* Pourquoi composition entre Organisme et OffreStage ?  
* Comment est calculé le score de matching ?  
* Pourquoi le moteur de matching n'est pas un acteur ?