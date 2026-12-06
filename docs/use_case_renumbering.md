# Use case renumbering: first list (CU01–CU36) → final diagram (CU01–CU52)

The first list is the one of `docs/PFE_Connect_base_de_travail_UML.md` (section 3, CU01 to CU36). The final use
case diagram (`docs/diagrams/final/`) splits several of those use cases and numbers the new ellipses CU37 to
CU52. The prototype now uses the final numbers everywhere: API summaries, screens, tests, deliverables and
`scripts/demo_scenario.py`. The list itself lives in `backend/app/cas_utilisation.py`;
`tests/test_use_case_numbers.py` fails when a document, a route or a screen names a number that is not in it.

## Old number → new number

| Old | Old title (group document) | New | New title (final diagram) | What changed |
|---|---|---|---|---|
| CU01 | Créer un compte et vérifier son email | CU01 | Créer un compte et vérifier son email | – |
| CU02 | S'authentifier et terminer sa session | CU02 | S'authentifier et terminer sa session | – |
| CU03 | Réinitialiser son mot de passe | CU03 | Réinitialiser son mot de passe | – |
| CU04 | Gérer son compte et sa confidentialité | CU04 | Gérer son compte et sa confidentialité | – |
| CU05 | Consulter les offres et organismes publics | CU05 | Consulter les offres et organismes publics | – |
| CU06 | Gérer son profil étudiant | CU06 | Gérer son profil | title only |
| CU07 | Gérer ses CV versionnés | CU07 | Déposer un CV | title only (versions kept) |
| CU08 | Définir sa recherche et ses disponibilités | CU08 | Définir sa recherche | title only |
| CU09 | Rechercher et filtrer les offres | CU09 | Consulter les offres | the list of offers |
| CU09 | (same) | CU38 | Rechercher et filtrer les offres | the filters of the list (extends CU09 and CU10) |
| – | (offer detail, part of CU09 / CU13) | CU37 | Consulter une offre | the offer page (extends CU09 and CU11) |
| CU10 | Gérer ses offres favorites | CU10 | Consulter ses offres favorites | title only |
| CU11 | Consulter les offres recommandées | CU11 | Consulter les offres recommandées | – |
| CU12 | Consulter l'explication d'un matching | CU12 | Consulter le rapport de compatibilité | title only (« Pourquoi ? ») |
| CU13 | Déposer une candidature | CU13 | Déposer une candidature | – |
| CU14 | Suivre ses candidatures et leur historique | CU14 | Gérer ses candidatures | title only |
| CU15 | Retirer une candidature | CU15 | Retirer une candidature | – |
| CU16 | Répondre à une proposition de PFE | CU16 | Répondre à une proposition | accepts or declines a PFE proposal or an invitation |
| – | (proposal page, part of CU16) | CU41 | Consulter une proposition | proposals and invitations to apply |
| CU17 | Créer et mettre à jour un organisme | CU17 | Créer et mettre à jour un organisme | – |
| CU18 | Gérer les membres d'un organisme | CU17 | Créer et mettre à jour un organisme | no ellipse in the final diagram: the members page is kept under CU17 (see diagram_changes_needed.md) |
| CU19 | Rédiger et modifier une offre PFE | CU43 | Ajouter une offre | new draft |
| CU19 | (same) | CU45 | Modifier une offre | draft or suspended offer |
| CU19 | (same, « Supprimer un brouillon ») | CU46 | Supprimer une offre | drafts only |
| CU20 | Publier, suspendre ou clôturer une offre | CU44 | Publier ou suspendre une offre | **proposed number**: the final diagram has no publish ellipse and leaves CU44 free |
| CU20 | (same) | CU47 | Clôturer une offre | – |
| – | (offer list, part of CU19 / CU20) | CU42 | Consulter ses offres | the « Mes offres » page |
| CU21 | Rechercher des profils étudiants visibles | CU21 | Rechercher des profils | title only |
| CU22 | Consulter les candidats recommandés | CU22 | Consulter les candidats recommandés | – |
| CU23 | Examiner et décider sur une candidature | CU23 | Consulter les candidatures | list and detail of an application |
| CU23 | (same) | CU48 | Rechercher et filtrer les candidatures | new: text, status and minimum score filters |
| CU23 | (same, decision PRESELECTIONNEE) | CU49 | Présélectionner pour un entretien | – |
| CU23 | (same, decision REFUSEE) | CU50 | Refuser une candidature | – |
| CU23 | (same, decision ACCEPTEE) | CU52 | Accepter le candidat | now only after a finished interview |
| CU24 | Planifier et gérer un entretien (représentant) | CU24 | Demander et planifier un entretien | the organisme proposes 2 to 5 slots, cancels, marks as finished |
| CU24 | (same, étudiant) | CU39 | Consulter une demande d'entretien | the student's interviews |
| CU24 | (same, « confirmer ») | CU40 | Choisir un créneau d'entretien | new: choose one slot or decline them all |
| CU25 | Envoyer une proposition de PFE | CU52 | Accepter le candidat | no ellipse in the final diagram: sending the PFE subject is the step after the acceptance |
| – | – | CU25 | Consulter les candidats ayant passé un entretien | new: « Candidats entretenus » tab of the Entretiens page |
| CU26 | Échanger des messages sur une candidature | CU26 | Échanger des messages dans une candidature | title only |
| CU27 | Consulter ses notifications et préférences | CU27 | Consulter ses notifications et préférences | – |
| CU28 | Signaler un contenu ou un compte | CU28 | Signaler un contenu ou un compte | – |
| CU29 | Vérifier les organismes | CU29 | Vérifier les organismes | – |
| CU30 | Modérer les signalements et comptes | CU30 | Modérer les signalements et comptes | – |
| CU31 | Gérer les référentiels et la politique de matching | CU31 | Gérer les référentiels et le matching | title only |
| CU32 | Consulter les indicateurs de suivi | CU32 | Consulter les indicateurs et statistiques de réussite | title only |
| CU33 | Contrôler la recevabilité d'une candidature | CU33 | (included behaviour) | not drawn in the final diagram, kept as in the group document |
| CU34 | Calculer ou actualiser les recommandations | CU34 | (included behaviour) | same |
| CU35 | Notifier un événement métier | CU35 | (included behaviour) | same |
| CU36 | Consulter l'explication d'un candidat recommandé | CU36 | Consulter l'explication d'un candidat | title only |
| – | – | CU51 | Inviter à postuler à une offre | new: from the recommended candidates |

Numbers CU18, CU19 and CU20 no longer exist.

## The final list (CU01–CU52)

| Number | Title | Drawn |
|---|---|---|
| CU01 | Créer un compte et vérifier son email | yes |
| CU02 | S'authentifier et terminer sa session | yes |
| CU03 | Réinitialiser son mot de passe | yes |
| CU04 | Gérer son compte et sa confidentialité | yes |
| CU05 | Consulter les offres et organismes publics | yes |
| CU06 | Gérer son profil | yes |
| CU07 | Déposer un CV | yes |
| CU08 | Définir sa recherche | yes |
| CU09 | Consulter les offres | yes |
| CU10 | Consulter ses offres favorites | yes |
| CU11 | Consulter les offres recommandées | yes |
| CU12 | Consulter le rapport de compatibilité | yes |
| CU13 | Déposer une candidature | yes |
| CU14 | Gérer ses candidatures | yes |
| CU15 | Retirer une candidature | yes |
| CU16 | Répondre à une proposition | yes |
| CU17 | Créer et mettre à jour un organisme | yes |
| CU21 | Rechercher des profils | yes |
| CU22 | Consulter les candidats recommandés | yes |
| CU23 | Consulter les candidatures | yes |
| CU24 | Demander et planifier un entretien | yes |
| CU25 | Consulter les candidats ayant passé un entretien | yes |
| CU26 | Échanger des messages dans une candidature | yes |
| CU27 | Consulter ses notifications et préférences | yes |
| CU28 | Signaler un contenu ou un compte | yes |
| CU29 | Vérifier les organismes | yes |
| CU30 | Modérer les signalements et comptes | yes |
| CU31 | Gérer les référentiels et le matching | yes |
| CU32 | Consulter les indicateurs et statistiques de réussite | yes |
| CU33 | Contrôler la recevabilité d'une candidature | no (included by CU13) |
| CU34 | Calculer ou actualiser les recommandations | no (included by CU11 and CU22) |
| CU35 | Notifier un événement métier | no (included by every decision) |
| CU36 | Consulter l'explication d'un candidat | yes |
| CU37 | Consulter une offre | yes |
| CU38 | Rechercher et filtrer les offres | yes |
| CU39 | Consulter une demande d'entretien | yes |
| CU40 | Choisir un créneau d'entretien | yes |
| CU41 | Consulter une proposition | yes |
| CU42 | Consulter ses offres | yes |
| CU43 | Ajouter une offre | yes |
| CU44 | Publier ou suspendre une offre | no (proposed, see diagram_changes_needed.md) |
| CU45 | Modifier une offre | yes |
| CU46 | Supprimer une offre | yes |
| CU47 | Clôturer une offre | yes |
| CU48 | Rechercher et filtrer les candidatures | yes |
| CU49 | Présélectionner pour un entretien | yes |
| CU50 | Refuser une candidature | yes |
| CU51 | Inviter à postuler à une offre | yes |
| CU52 | Accepter le candidat | yes |

## Assumptions

- **CU44.** The diagram has no ellipse for publishing or suspending an offer, and number CU44 is the only gap
  in CU37–CU52, between « Ajouter » (CU43) and « Modifier » (CU45). Publishing and suspending use CU44 until
  the diagram is fixed.
- **Members (old CU18).** There is no ellipse for the members of an organisme. The page stays and is labelled
  CU17, since the members belong to the organisme.
- **PFE proposal (old CU25).** The organisme side has no ellipse for sending a PFE subject. It is the step
  that follows CU52 on the same screen, so it is labelled CU52. The student side is CU41 and CU16.
- **CU33 to CU35** are not drawn in the final diagram. They are still the included behaviours of the group
  document and keep their numbers.
