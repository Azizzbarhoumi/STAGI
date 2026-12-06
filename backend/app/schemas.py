"""Request and response models of the API (French snake_case names, mapped to the class diagram in
``deliverables/class_mapping.md``).

AI results are passed through as the AI module returned them (typed ``dict``/``list``).
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, EmailStr, Field, field_validator


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Ok(BaseModel):
    message: str

    @field_validator("message")
    @classmethod
    def _langue(cls, v: str) -> str:
        from app.traduction import traduire
        return traduire(v)  # in English when the request asks for it (X-Lang: en)


# --- auth and account (CU01 to CU04) -----------------------------------------------------------------
class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    utilisateur_id: int


class InscriptionOut(BaseModel):
    message: str
    lien_verification: str | None = None  # demo only (DEMO_LIENS_EMAIL): the link the email carries


class InscriptionEtudiantIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    prenom: str = Field(min_length=1)
    nom: str = Field(min_length=1)
    telephone: str | None = None
    ville: str | None = None
    filiere: str | None = None
    niveau: str | None = None
    etablissement: str | None = None
    consentement: bool = Field(description="acceptation de la politique de confidentialité (obligatoire)")


class InscriptionRepresentantIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    prenom: str = Field(min_length=1)
    nom: str = Field(min_length=1)
    fonction: str | None = None
    raison_sociale: str = Field(min_length=1)
    secteur: str | None = None
    adresse: str | None = None
    site_web: str | None = None
    description: str | None = None
    justificatif: str | None = None
    consentement: bool


class EmailIn(BaseModel):
    email: EmailStr


class JetonIn(BaseModel):
    jeton: str


class NouveauMotDePasseIn(BaseModel):
    jeton: str
    password: str = Field(min_length=8)


class DemandeReinitialisationOut(BaseModel):
    message: str
    lien_reinitialisation: str | None = None  # demo only


class SuppressionCompteIn(BaseModel):
    password: str
    confirmation: bool = Field(description="l'utilisateur confirme la suppression définitive")


class PreferencesNotificationIn(BaseModel):
    recevoir_emails: bool


class EtudiantOut(ORM):
    id: int
    prenom: str
    nom: str
    telephone: str | None
    ville: str | None
    filiere: str | None
    niveau: str | None
    etablissement: str | None
    profil_visible: bool


class EtudiantUpdate(BaseModel):
    prenom: str | None = Field(None, min_length=1)
    nom: str | None = Field(None, min_length=1)
    telephone: str | None = None
    ville: str | None = None
    filiere: str | None = None
    niveau: str | None = None
    etablissement: str | None = None
    profil_visible: bool | None = None


class OrganismeMini(BaseModel):
    id: int
    raison_sociale: str
    secteur: str | None = None
    adresse: str | None = None


class OrganismeOut(ORM):
    id: int
    raison_sociale: str
    secteur: str | None
    adresse: str | None
    site_web: str | None
    description: str | None
    justificatif: str | None
    statut: str
    motif_refus: str | None
    date_creation: datetime
    date_verification: datetime | None


class OrganismePublicOut(BaseModel):
    id: int
    raison_sociale: str
    secteur: str | None
    adresse: str | None
    site_web: str | None
    description: str | None
    nb_offres: int


class OrganismeUpdate(BaseModel):
    raison_sociale: str | None = Field(None, min_length=1)
    secteur: str | None = None
    adresse: str | None = None
    site_web: str | None = None
    description: str | None = None
    justificatif: str | None = None


class RepresentantOut(BaseModel):
    id: int
    utilisateur_id: int
    prenom: str
    nom: str
    fonction: str | None
    email: str
    statut_compte: str


class MembreIn(BaseModel):
    email: EmailStr
    prenom: str = Field(min_length=1)
    nom: str = Field(min_length=1)
    fonction: str | None = None


class MembreAjouteOut(BaseModel):
    membre: RepresentantOut
    lien_activation: str | None = None  # demo only


class MeOut(BaseModel):
    id: int
    email: str
    role: str
    statut: str
    recevoir_emails: bool
    date_consentement: datetime | None
    etudiant: EtudiantOut | None = None
    representant: RepresentantOut | None = None
    organisme: OrganismeOut | None = None


# --- referentials (CU31) --------------------------------------------------------------------------------
class ReferentielOut(BaseModel):
    id: int
    libelle: str
    nb_utilisations: int = 0


class ReferentielIn(BaseModel):
    libelle: str = Field(min_length=1, max_length=100)


class ReferentielsOut(BaseModel):
    competences: list[ReferentielOut]
    domaines: list[ReferentielOut]
    villes: list[ReferentielOut]


class CritereOut(BaseModel):
    critere: Literal["SEMANTIQUE", "COMPETENCES"]
    poids: float
    niveau_requis: float


class PolitiqueIn(BaseModel):
    poids_semantique: float = Field(ge=0, le=1)
    poids_competences: float = Field(ge=0, le=1)
    niveau_requis_semantique: float = Field(0, ge=0, le=1)
    niveau_requis_competences: float = Field(0, ge=0, le=1)


class PolitiqueOut(BaseModel):
    criteres: list[CritereOut]
    poids_module_ia: dict[str, float]
    formule: str


# --- offers ----------------------------------------------------------------------------------------------
class OffreIn(BaseModel):
    titre: str = Field(min_length=1, max_length=200)
    description: str = ""
    duree: int | None = Field(None, ge=1, le=12)
    remuneration: int | None = Field(None, ge=0)
    date_limite: date | None = None
    ville: str | None = None
    domaine: str | None = None
    competences: list[str] = []


class OffreUpdate(BaseModel):
    titre: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = None
    duree: int | None = Field(None, ge=1, le=12)
    remuneration: int | None = Field(None, ge=0)
    date_limite: date | None = None
    ville: str | None = None
    domaine: str | None = None
    competences: list[str] | None = None


class OffreOut(BaseModel):
    id: int
    titre: str
    description: str
    duree: int | None
    remuneration: int | None
    ville: str | None
    domaine: str | None
    statut: str
    date_limite: date | None
    date_publication: datetime | None
    est_ouverte: bool
    competences: list[str]
    organisme: OrganismeMini
    nb_candidatures: int | None = None
    est_favori: bool | None = None
    actions_possibles: list[str] = []  # events of the state machine allowed now (UI buttons)


class IAStatut(BaseModel):
    disponible: bool
    message: str | None = None  # "Analyse IA indisponible : <raison>" when disponible is false


class AnalyseOut(BaseModel):
    score_ats: int | None
    label: str | None
    blocs: dict | None
    points_perdus: list[dict]
    rapport: dict | None
    plan: dict | None
    date_analyse: datetime


class CVOut(BaseModel):
    id: int
    nom_fichier: str
    version: int
    est_actif: bool
    date_import: datetime
    pdf_url: str
    competences: list[str]
    texte_extrait: str | None
    nb_candidatures: int = 0
    ia: IAStatut
    analyse: AnalyseOut | None = None


class RecommandationOut(BaseModel):
    offre: OffreOut
    score: float | None
    s_sem: float | None = None
    c_comp: float | None = None
    competences_communes: list[str] = []
    competences_manquantes: list[str] = []
    conseil: str | None = None  # "Pourquoi ?" (CU12)
    deja_postule: bool = False


class OffreEtudiantOut(RecommandationOut):
    ia: IAStatut
    candidature_id: int | None = None
    recevabilite: list[dict] = []  # CU33 checks that fail now (empty = the student can apply)


class RecommandationsOut(BaseModel):
    cv_id: int | None
    ia: IAStatut
    recommandations: list[RecommandationOut]


class LacunesOut(BaseModel):
    cv_id: int | None
    ia: IAStatut
    lacunes: dict | None


class PreferenceIn(BaseModel):
    mode_stage: Literal["PRESENTIEL", "HYBRIDE", "DISTANCIEL"] | None = None
    duree_souhaitee: int | None = Field(None, ge=1, le=12)
    date_debut_dispo: date | None = None
    date_fin_dispo: date | None = None
    domaine: str | None = None
    ville: str | None = None


class PreferenceOut(BaseModel):
    mode_stage: str | None = None
    duree_souhaitee: int | None = None
    date_debut_dispo: date | None = None
    date_fin_dispo: date | None = None
    domaine: str | None = None
    ville: str | None = None


class FavoriOut(BaseModel):
    offre: OffreOut
    date_ajout: datetime


# --- applications ------------------------------------------------------------------------------------------
class CandidatureIn(BaseModel):
    offre_id: int
    cv_id: int | None = None  # default: the active CV
    lettre_motivation: str | None = Field(None, max_length=5000)


class DecisionIn(BaseModel):
    decision: Literal["PRESELECTIONNEE", "ACCEPTEE", "REFUSEE"]
    commentaire: str | None = None


class EntretienIn(BaseModel):
    """CU24: 2 to 5 slots (checked by Entretien.verifierCreneaux, with error codes)."""
    creneaux: list[datetime] = Field(max_length=20)
    lieu: str | None = None
    lien: str | None = None
    commentaire: str | None = None


class ChoixCreneauIn(BaseModel):
    """CU40: one of the slots of the interview."""
    creneau: datetime


class EntretienOut(BaseModel):
    id: int
    candidature_id: int
    date_heure: datetime  # the chosen slot, or the earliest one while none is chosen
    creneaux: list[datetime] = []
    lieu: str | None
    lien: str | None
    statut: str
    commentaire: str | None
    annule_par: str | None
    offre_id: int
    offre_titre: str
    etudiant_nom: str
    organisme_nom: str
    actions_possibles: list[str] = []


class PropositionIn(BaseModel):
    sujet: str = Field(min_length=1, max_length=5000)


class ReponsePropositionIn(BaseModel):
    accepte: bool


class PropositionOut(BaseModel):
    id: int
    candidature_id: int
    sujet: str
    statut: str
    date_envoi: datetime
    date_expiration: datetime
    date_reponse: datetime | None
    offre_titre: str
    organisme_nom: str
    etudiant_nom: str


class MessageIn(BaseModel):
    contenu: str = Field(min_length=1, max_length=5000)


class MessageOut(BaseModel):
    id: int
    contenu: str
    date_envoi: datetime
    lu: bool
    auteur_nom: str
    auteur_role: str | None
    est_moi: bool


class HistoriqueOut(ORM):
    ancien_statut: str | None
    nouveau_statut: str
    acteur: str
    date: datetime


class EtudiantMini(BaseModel):
    id: int
    prenom: str
    nom: str
    email: str
    filiere: str | None
    niveau: str | None
    etablissement: str | None
    ville: str | None


class CandidatureEtudiantOut(BaseModel):
    id: int
    statut: str
    date_depot: datetime
    date_maj: datetime
    offre: OffreOut
    cv_id: int
    cv_nom: str
    cv_version: int
    lettre_motivation: str | None
    score_matching: float | None
    entretiens: list[EntretienOut]
    historique: list[HistoriqueOut]
    proposition: PropositionOut | None
    nb_messages: int
    actions_possibles: list[str]


class CandidatureOrganismeOut(BaseModel):
    id: int
    rang: int | None
    statut: str
    date_depot: datetime
    lettre_motivation: str | None
    offre_id: int
    offre_titre: str
    etudiant: EtudiantMini
    cv_id: int
    cv_pdf_url: str
    score_matching: float | None
    detail_matching: dict | None
    score_ats: int | None
    ia: IAStatut
    entretiens: list[EntretienOut]
    historique: list[HistoriqueOut]
    proposition: PropositionOut | None
    nb_messages: int
    texte_cv: str | None = None
    actions_possibles: list[str]
    # CU52 guard: why « Accepter » is disabled (a PRESELECTIONNEE application without a finished interview)
    acceptation_bloquee: str | None = None


class CandidatEntretenuOut(BaseModel):
    """CU25: a candidate with a finished interview."""
    candidature_id: int
    etudiant: EtudiantMini
    offre_id: int
    offre_titre: str
    date_entretien: datetime
    score_matching: float | None
    statut: str
    actions_possibles: list[str]


class InvitationIn(BaseModel):
    """CU51: the recommended student to invite, and an optional message."""
    etudiant_id: int
    message: str | None = Field(None, max_length=2000)


class InvitationOut(BaseModel):
    """CU51 (organisme) and CU41 (student): an invitation to apply to an offer."""
    id: int
    statut: str
    message: str
    date_envoi: datetime
    date_expiration: datetime
    date_reponse: datetime | None
    offre: OffreOut
    etudiant_id: int
    etudiant_nom: str
    score: float | None = None  # the student's matching score for the offer (CU11), when known
    candidature_id: int | None = None  # the application made after it, if any


class InvitationStatutOut(BaseModel):
    id: int
    statut: str
    date_expiration: datetime


class CandidatRecommandeOut(BaseModel):
    etudiant: EtudiantMini
    competences: list[str]
    score: float
    s_sem: float
    c_comp: float
    competences_communes: list[str]
    competences_manquantes: list[str]
    candidature_id: int | None
    disponibilite: PreferenceOut | None
    invitation: InvitationStatutOut | None = None  # CU51: the latest invitation to this offer


class ExplicationOut(BaseModel):
    ia: IAStatut
    texte: str | None


class ProfilEtudiantOut(BaseModel):
    etudiant: EtudiantMini
    competences: list[str]
    disponibilite: PreferenceOut | None


# --- notifications, reports, admin ----------------------------------------------------------------------------
class NotificationOut(ORM):
    id: int
    type: str
    message: str = Field(validation_alias=AliasChoices("texte", "message"))  # in the request's language
    lien: str | None
    lue: bool
    date_envoi: datetime


class SignalementIn(BaseModel):
    cible_type: Literal["OFFRE", "ORGANISME", "UTILISATEUR"]
    cible_id: int
    motif: str = Field(min_length=3, max_length=2000)


class SignalementOut(BaseModel):
    id: int
    cible_type: str
    cible_id: int
    cible_libelle: str
    motif: str
    statut: str
    decision: str | None
    date_signalement: datetime
    date_traitement: datetime | None
    auteur_nom: str | None


class TraitementSignalementIn(BaseModel):
    fonde: bool
    decision: str = Field(min_length=1, max_length=2000)
    sanction: Literal["AUCUNE", "SUSPENDRE_OFFRE", "SUSPENDRE_COMPTE"] = "AUCUNE"


class MotifIn(BaseModel):
    motif: str = Field(min_length=1, max_length=2000)


class UtilisateurOut(BaseModel):
    id: int
    email: str
    role: str
    statut: str
    nom: str
    organisme: str | None
    date_inscription: datetime


class IndicateursOut(BaseModel):
    perimetre: str  # "global" or the organisation's name
    utilisateurs: dict[str, int] | None = None
    organismes: dict[str, int] | None = None
    offres: dict[str, int]
    candidatures: dict[str, int]
    entretiens: dict[str, int]
    propositions: dict[str, int]
    etudiants_places: int
    taux_acceptation: float | None
    score_matching_moyen: float | None
    delai_moyen_decision_jours: float | None
    top_competences_demandees: list[dict[str, Any]]
    offres_les_plus_demandees: list[dict[str, Any]]
