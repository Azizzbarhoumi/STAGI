"""Request and response models of the API.

AI results are passed through as the AI module returned them (typed ``dict``/``list``): see the
AI module README for their exact fields. The keys added by the backend are documented here.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- auth ------------------------------------------------------------------
class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    utilisateur_id: int


class RegisterEtudiantIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    prenom: str
    nom: str
    telephone: str | None = None
    universite: str | None = None
    niveau_etude: str | None = None
    ville: str | None = None


class RegisterEntrepriseIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    nom: str
    secteur: str | None = None
    ville: str | None = None
    description: str | None = None
    site_web: str | None = None


class EtudiantOut(ORM):
    id: int
    prenom: str
    nom: str
    telephone: str | None
    universite: str | None
    niveau_etude: str | None
    ville: str | None


class EtudiantUpdate(BaseModel):
    prenom: str | None = None
    nom: str | None = None
    telephone: str | None = None
    universite: str | None = None
    niveau_etude: str | None = None
    ville: str | None = None


class EntrepriseUpdate(BaseModel):
    nom: str | None = None
    secteur: str | None = None
    ville: str | None = None
    description: str | None = None
    site_web: str | None = None


class EntrepriseOut(ORM):
    id: int
    nom: str
    secteur: str | None
    ville: str | None
    description: str | None
    site_web: str | None
    statut: str
    date_validation: datetime | None


class MeOut(BaseModel):
    id: int
    email: str
    role: str
    statut: str
    etudiant: EtudiantOut | None = None
    entreprise: EntrepriseOut | None = None


# --- offers ----------------------------------------------------------------
class OffreIn(BaseModel):
    titre: str = Field(min_length=3)
    description: str = Field(min_length=20)
    duree: int = Field(ge=1, le=12, description="months")
    ville: str
    date_limite: date | None = None
    competences: list[str] = Field(default_factory=list, description="required skills, in order")


class OffreUpdate(BaseModel):
    titre: str | None = None
    description: str | None = None
    duree: int | None = Field(default=None, ge=1, le=12)
    ville: str | None = None
    date_limite: date | None = None
    competences: list[str] | None = None


class EntrepriseMini(BaseModel):
    id: int
    nom: str
    ville: str | None


class OffreOut(BaseModel):
    id: int
    titre: str
    description: str
    duree: int
    ville: str
    statut: str
    date_limite: date | None
    date_publication: datetime | None
    competences: list[str]
    entreprise: EntrepriseMini
    nb_candidatures: int | None = None  # only in the company's own list
    motif_signalement: str | None = None  # reason given by the administrator for a flagged offer


# --- AI status -------------------------------------------------------------
class IAStatut(BaseModel):
    """Present on every response that carries AI results."""
    disponible: bool
    message: str | None = None  # "AI analysis unavailable" + reason when not available


# --- CV --------------------------------------------------------------------
class AnalyseOut(BaseModel):
    score_ats: int | None
    label: str | None
    blocs: dict[str, Any] | None = Field(None, description="report.blocks: parsing/content/skills earned and max")
    points_perdus: list[dict] = Field(default_factory=list, description="checklist items with earned < max, with their fix")
    rapport: dict | None = Field(None, description="full ATS report (items, issues, ats_view = what the ATS sees, ...)")
    plan: dict | None = Field(None, description="improvement plan (steps, potential_label 'up to N', disclaimer)")
    date_analyse: datetime | None


class CVOut(BaseModel):
    id: int
    nom_fichier: str
    date_import: datetime
    pdf_url: str
    competences: list[str]
    texte_extrait: str | None
    ia: IAStatut
    analyse: AnalyseOut | None


# --- recommendations, skill gaps ---------------------------------------------
class RecommandationOut(BaseModel):
    offre: OffreOut
    score: float | None
    s_sem: float | None = None
    c_comp: float | None = None
    competences_communes: list[str] = Field(default_factory=list)
    competences_manquantes: list[str] = Field(default_factory=list)
    conseil: str | None = Field(None, description="student-facing advice (/ai/explain audience=student)")
    deja_postule: bool = False


class OffreEtudiantOut(RecommandationOut):
    """Offer detail for a student: the offer, its match with the latest CV and the advice."""
    ia: IAStatut
    candidature_id: int | None = None


class RecommandationsOut(BaseModel):
    cv_id: int | None
    ia: IAStatut
    recommandations: list[RecommandationOut]


class LacunesOut(BaseModel):
    cv_id: int | None
    ia: IAStatut
    lacunes: dict | None = Field(None, description="SkillGapReport: offers_considered, gaps[skill, priority, offers_affected, offer_ids, score_gain, how_to_learn], notes")


# --- applications ----------------------------------------------------------
class CandidatureIn(BaseModel):
    offre_id: int
    message: str | None = None


class StatutCandidatureIn(BaseModel):
    statut: Literal["preselectionnee", "acceptee", "refusee"]
    commentaire: str | None = None


class EntretienIn(BaseModel):
    date_heure: datetime
    mode: Literal["presentiel", "visio", "telephone"] = "visio"
    lieu: str | None = None
    commentaire: str | None = None


class EntretienOut(ORM):
    id: int
    candidature_id: int
    date_heure: datetime
    mode: str
    lieu: str | None
    statut: str
    commentaire: str | None
    # context for the interview lists (filled by views.entretien_out)
    offre_id: int | None = None
    offre_titre: str | None = None
    etudiant_nom: str | None = None
    entreprise_nom: str | None = None


class EntretienUpdate(BaseModel):
    date_heure: datetime | None = None
    mode: Literal["presentiel", "visio", "telephone"] | None = None
    lieu: str | None = None
    commentaire: str | None = None


class CandidatureUpdate(BaseModel):
    message: str | None = None


class UtilisateurOut(BaseModel):
    id: int
    email: str
    role: str
    statut: str
    date_inscription: datetime | None = None
    nom: str  # student full name, company name or "Administrator"


class EtudiantMini(BaseModel):
    id: int
    prenom: str
    nom: str
    email: str
    universite: str | None
    niveau_etude: str | None


class CandidatureEtudiantOut(BaseModel):
    """An application as the student sees it."""
    id: int
    statut: str
    date_depot: datetime
    date_maj: datetime
    offre: OffreOut
    score_matching: float | None
    message: str | None = None
    entretiens: list[EntretienOut]


class CandidatureEntrepriseOut(BaseModel):
    """An application as the company sees it (ranked list and detail)."""
    id: int
    rang: int | None = None
    statut: str
    date_depot: datetime
    message: str | None
    etudiant: EtudiantMini
    cv_id: int
    cv_pdf_url: str
    score_matching: float | None
    detail_matching: dict | None = Field(None, description="{match: MatchResult, explication: company-facing text, ...}")
    score_ats: int | None = None
    ia: IAStatut
    entretiens: list[EntretienOut]
    texte_cv: str | None = None  # detail only


# --- notifications, admin ----------------------------------------------------
class NotificationOut(ORM):
    id: int
    type: str
    message: str
    lien: str | None
    lue: bool
    date_creation: datetime


class MotifIn(BaseModel):
    motif: str | None = None


class StatistiquesOut(BaseModel):
    utilisateurs: dict[str, int]
    entreprises: dict[str, int]
    offres: dict[str, int]
    candidatures: dict[str, int]
    entretiens: dict[str, int]
    cvs_analyses: int
    score_ats_moyen: float | None
    score_matching_moyen: float | None
    top_competences_demandees: list[dict]
    offres_les_plus_demandees: list[dict]
