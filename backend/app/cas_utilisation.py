"""The use cases of STAGI, numbered as in the final use case diagram (CU01 to CU52).

The numbers are the contract shared by the API summaries, the screens, the tests and the deliverables:
``docs/use_case_renumbering.md`` maps the numbers of the first list (CU01 to CU36) to these ones, and a test
fails when a document or a route names a number that is not here.

``dessine`` is False for the numbers that are not ellipses of the final diagram: CU33 to CU35 are the
behaviours that other use cases include (group document, section 3.2), CU44 is the publish / suspend use case
that the diagram leaves out (see ``docs/diagram_changes_needed.md``). Kept dependency free so that the
scripts and the documentation test can read it without the backend's packages.
"""
from __future__ import annotations

# number -> (French title, English title, drawn in the final diagram)
CAS: dict[str, tuple[str, str, bool]] = {
    # Accès et compte
    "CU01": ("Créer un compte et vérifier son email", "Create an account and verify the email", True),
    "CU02": ("S'authentifier et terminer sa session", "Sign in and sign out", True),
    "CU03": ("Réinitialiser son mot de passe", "Reset the password", True),
    "CU04": ("Gérer son compte et sa confidentialité", "Manage the account and privacy", True),
    "CU05": ("Consulter les offres et organismes publics", "Browse the public offers and organisations", True),
    # Parcours étudiant
    "CU06": ("Gérer son profil", "Manage the profile", True),
    "CU07": ("Déposer un CV", "Upload a CV", True),
    "CU08": ("Définir sa recherche", "Define the search", True),
    "CU09": ("Consulter les offres", "Browse the offers", True),
    "CU10": ("Consulter ses offres favorites", "See the favourite offers", True),
    "CU11": ("Consulter les offres recommandées", "See the recommended offers", True),
    "CU12": ("Consulter le rapport de compatibilité", "See the compatibility report", True),
    "CU13": ("Déposer une candidature", "Apply to an offer", True),
    "CU14": ("Gérer ses candidatures", "Manage the applications", True),
    "CU15": ("Retirer une candidature", "Withdraw an application", True),
    "CU16": ("Répondre à une proposition", "Answer a proposal", True),
    # Parcours organisme
    "CU17": ("Créer et mettre à jour un organisme", "Create and update an organisation", True),
    "CU21": ("Rechercher des profils", "Search the student profiles", True),
    "CU22": ("Consulter les candidats recommandés", "See the recommended candidates", True),
    "CU23": ("Consulter les candidatures", "See the applications", True),
    "CU24": ("Demander et planifier un entretien", "Request and plan an interview", True),
    "CU25": ("Consulter les candidats ayant passé un entretien", "See the interviewed candidates", True),
    "CU26": ("Échanger des messages dans une candidature", "Exchange messages in an application", True),
    # Accès et compte (suite)
    "CU27": ("Consulter ses notifications et préférences", "See the notifications and preferences", True),
    "CU28": ("Signaler un contenu ou un compte", "Report a content or an account", True),
    # Administration
    "CU29": ("Vérifier les organismes", "Verify the organisations", True),
    "CU30": ("Modérer les signalements et comptes", "Moderate the reports and accounts", True),
    "CU31": ("Gérer les référentiels et le matching", "Manage the referentials and the matching", True),
    "CU32": ("Consulter les indicateurs et statistiques de réussite", "See the indicators and success statistics",
             True),
    # Comportements inclus (document de groupe, section 3.2), not drawn in the final diagram
    "CU33": ("Contrôler la recevabilité d'une candidature", "Check that an application is admissible", False),
    "CU34": ("Calculer ou actualiser les recommandations", "Compute or refresh the recommendations", False),
    "CU35": ("Notifier un événement métier", "Notify a business event", False),
    "CU36": ("Consulter l'explication d'un candidat", "See the explanation of a candidate", True),
    "CU37": ("Consulter une offre", "See an offer", True),
    "CU38": ("Rechercher et filtrer les offres", "Search and filter the offers", True),
    "CU39": ("Consulter une demande d'entretien", "See an interview request", True),
    "CU40": ("Choisir un créneau d'entretien", "Choose an interview slot", True),
    "CU41": ("Consulter une proposition", "See a proposal", True),
    "CU42": ("Consulter ses offres", "See the own offers", True),
    "CU43": ("Ajouter une offre", "Add an offer", True),
    "CU44": ("Publier ou suspendre une offre", "Publish or suspend an offer", False),
    "CU45": ("Modifier une offre", "Edit an offer", True),
    "CU46": ("Supprimer une offre", "Delete an offer", True),
    "CU47": ("Clôturer une offre", "Close an offer", True),
    "CU48": ("Rechercher et filtrer les candidatures", "Search and filter the applications", True),
    "CU49": ("Présélectionner pour un entretien", "Shortlist for an interview", True),
    "CU50": ("Refuser une candidature", "Decline an application", True),
    "CU51": ("Inviter à postuler à une offre", "Invite to apply to an offer", True),
    "CU52": ("Accepter le candidat", "Accept the candidate", True),
}

NUMEROS: frozenset[str] = frozenset(CAS)


def titre(numero: str, lang: str = "fr") -> str:
    fr, en, _ = CAS[numero]
    return en if lang == "en" else fr
