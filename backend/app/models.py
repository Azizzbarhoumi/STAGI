"""The 11 tables of STAGI (French identifiers).

AI results are stored as JSONB: ``analyse_cv.rapport`` (full ATS report), ``analyse_cv.plan``,
``analyse_cv.recommandations`` / ``lacunes`` (cached per offer set), ``candidature.detail_matching``.
"""
from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import (
    Boolean, CheckConstraint, Date, DateTime, Float, ForeignKey, Integer, String, Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, JSONType

ROLES = ("etudiant", "entreprise", "admin")
STATUTS_UTILISATEUR = ("actif", "suspendu")
STATUTS_ENTREPRISE = ("en_attente", "validee", "rejetee")
STATUTS_OFFRE = ("brouillon", "publiee", "fermee", "signalee")  # signalee: flagged by the administrator
STATUTS_CANDIDATURE = ("soumise", "preselectionnee", "entretien", "acceptee", "refusee", "retiree")
STATUTS_ENTRETIEN = ("propose", "confirme", "annule", "termine")
MODES_ENTRETIEN = ("presentiel", "visio", "telephone")
STATUTS_IA = ("ok", "indisponible")


def now() -> datetime:
    return datetime.now(timezone.utc)


def _check(column: str, values: tuple[str, ...], name: str) -> CheckConstraint:
    allowed = ", ".join(f"'{v}'" for v in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=name)


class Utilisateur(Base):
    __tablename__ = "utilisateur"
    __table_args__ = (
        _check("role", ROLES, "ck_utilisateur_role"),
        _check("statut", STATUTS_UTILISATEUR, "ck_utilisateur_statut"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))
    statut: Mapped[str] = mapped_column(String(20), default="actif")
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    etudiant: Mapped[Etudiant | None] = relationship(back_populates="utilisateur", uselist=False)
    entreprise: Mapped[Entreprise | None] = relationship(back_populates="utilisateur", uselist=False)


class Etudiant(Base):
    __tablename__ = "etudiant"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    utilisateur_id: Mapped[int] = mapped_column(ForeignKey("utilisateur.id", ondelete="CASCADE"), unique=True)
    nom: Mapped[str] = mapped_column(String(100))
    prenom: Mapped[str] = mapped_column(String(100))
    telephone: Mapped[str | None] = mapped_column(String(30))
    universite: Mapped[str | None] = mapped_column(String(200))
    niveau_etude: Mapped[str | None] = mapped_column(String(50))
    ville: Mapped[str | None] = mapped_column(String(100))

    utilisateur: Mapped[Utilisateur] = relationship(back_populates="etudiant")


class Entreprise(Base):
    __tablename__ = "entreprise"
    __table_args__ = (_check("statut", STATUTS_ENTREPRISE, "ck_entreprise_statut"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    utilisateur_id: Mapped[int] = mapped_column(ForeignKey("utilisateur.id", ondelete="CASCADE"), unique=True)
    nom: Mapped[str] = mapped_column(String(200))
    secteur: Mapped[str | None] = mapped_column(String(100))
    ville: Mapped[str | None] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    site_web: Mapped[str | None] = mapped_column(String(255))
    statut: Mapped[str] = mapped_column(String(20), default="en_attente")
    date_validation: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    utilisateur: Mapped[Utilisateur] = relationship(back_populates="entreprise")
    offres: Mapped[list[OffreStage]] = relationship(back_populates="entreprise")


class OffreStage(Base):
    __tablename__ = "offre_stage"
    __table_args__ = (_check("statut", STATUTS_OFFRE, "ck_offre_statut"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entreprise_id: Mapped[int] = mapped_column(ForeignKey("entreprise.id", ondelete="CASCADE"), index=True)
    titre: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    duree: Mapped[int] = mapped_column(Integer)  # months
    ville: Mapped[str] = mapped_column(String(100))
    statut: Mapped[str] = mapped_column(String(20), default="brouillon")
    date_limite: Mapped[date | None] = mapped_column(Date)
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    date_publication: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    motif_signalement: Mapped[str | None] = mapped_column(Text)  # the administrator's reason when flagged

    entreprise: Mapped[Entreprise] = relationship(back_populates="offres")
    competences: Mapped[list[OffreCompetence]] = relationship(
        back_populates="offre", order_by="OffreCompetence.ordre", cascade="all, delete-orphan"
    )


class Competence(Base):
    __tablename__ = "competence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    libelle: Mapped[str] = mapped_column(String(100), unique=True)


class OffreCompetence(Base):
    """Required skills of an offer, in order (the order is part of what the AI module embeds)."""
    __tablename__ = "offre_competence"

    offre_id: Mapped[int] = mapped_column(ForeignKey("offre_stage.id", ondelete="CASCADE"), primary_key=True)
    competence_id: Mapped[int] = mapped_column(ForeignKey("competence.id"), primary_key=True)
    ordre: Mapped[int] = mapped_column(Integer, default=0)

    offre: Mapped[OffreStage] = relationship(back_populates="competences")
    competence: Mapped[Competence] = relationship()


class CV(Base):
    __tablename__ = "cv"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    etudiant_id: Mapped[int] = mapped_column(ForeignKey("etudiant.id", ondelete="CASCADE"), index=True)
    fichier_pdf: Mapped[str] = mapped_column(String(500))  # path relative to UPLOAD_DIR
    nom_fichier: Mapped[str] = mapped_column(String(255))
    texte_extrait: Mapped[str | None] = mapped_column(Text)  # exactly as /ai/cv/analyse returned it
    competences: Mapped[list | None] = mapped_column(JSONType)  # skills detected by the AI module
    date_import: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    analyse: Mapped[AnalyseCV | None] = relationship(back_populates="cv", uselist=False, cascade="all, delete-orphan")


class AnalyseCV(Base):
    """One generic ATS analysis per CV, plus AI results cached for that CV."""
    __tablename__ = "analyse_cv"
    __table_args__ = (_check("statut_ia", STATUTS_IA, "ck_analyse_statut_ia"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cv_id: Mapped[int] = mapped_column(ForeignKey("cv.id", ondelete="CASCADE"), unique=True)
    statut_ia: Mapped[str] = mapped_column(String(20), default="ok")
    erreur_ia: Mapped[str | None] = mapped_column(Text)
    score_ats: Mapped[int | None] = mapped_column(Integer)
    label: Mapped[str | None] = mapped_column(String(20))
    rapport: Mapped[dict | None] = mapped_column(JSONType)  # full ATS report (analysis)
    plan: Mapped[dict | None] = mapped_column(JSONType)  # improvement plan
    recommandations: Mapped[list | None] = mapped_column(JSONType)  # MatchResult[] + student advice
    recommandations_cle: Mapped[str | None] = mapped_column(String(64))  # hash of the offer set
    lacunes: Mapped[dict | None] = mapped_column(JSONType)  # SkillGapReport
    lacunes_cle: Mapped[str | None] = mapped_column(String(64))
    date_analyse: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    cv: Mapped[CV] = relationship(back_populates="analyse")


class Candidature(Base):
    __tablename__ = "candidature"
    __table_args__ = (
        UniqueConstraint("etudiant_id", "offre_id", name="uq_candidature_etudiant_offre"),
        _check("statut", STATUTS_CANDIDATURE, "ck_candidature_statut"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    etudiant_id: Mapped[int] = mapped_column(ForeignKey("etudiant.id", ondelete="CASCADE"), index=True)
    offre_id: Mapped[int] = mapped_column(ForeignKey("offre_stage.id", ondelete="CASCADE"), index=True)
    cv_id: Mapped[int] = mapped_column(ForeignKey("cv.id"))
    statut: Mapped[str] = mapped_column(String(20), default="soumise")
    score_matching: Mapped[float | None] = mapped_column(Float)
    detail_matching: Mapped[dict | None] = mapped_column(JSONType)  # {match, explication_entreprise, ...}
    message: Mapped[str | None] = mapped_column(Text)
    date_depot: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    date_maj: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    etudiant: Mapped[Etudiant] = relationship()
    offre: Mapped[OffreStage] = relationship()
    cv: Mapped[CV] = relationship()
    entretiens: Mapped[list[Entretien]] = relationship(back_populates="candidature", order_by="Entretien.date_heure")


class Entretien(Base):
    __tablename__ = "entretien"
    __table_args__ = (
        _check("statut", STATUTS_ENTRETIEN, "ck_entretien_statut"),
        _check("mode", MODES_ENTRETIEN, "ck_entretien_mode"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidature_id: Mapped[int] = mapped_column(ForeignKey("candidature.id", ondelete="CASCADE"), index=True)
    date_heure: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    mode: Mapped[str] = mapped_column(String(20), default="visio")
    lieu: Mapped[str | None] = mapped_column(String(255))  # address or meeting link
    statut: Mapped[str] = mapped_column(String(20), default="propose")
    commentaire: Mapped[str | None] = mapped_column(Text)
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    candidature: Mapped[Candidature] = relationship(back_populates="entretiens")


class Notification(Base):
    __tablename__ = "notification"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    utilisateur_id: Mapped[int] = mapped_column(ForeignKey("utilisateur.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(50))
    message: Mapped[str] = mapped_column(Text)
    lien: Mapped[str | None] = mapped_column(String(255))  # API path of the object concerned
    lue: Mapped[bool] = mapped_column(Boolean, default=False)
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
