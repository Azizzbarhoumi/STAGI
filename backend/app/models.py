"""STAGI entities: the classes of the class diagram (document section 5.1).

Classes are PascalCase and keep the document's names; tables and columns are snake_case (mapping in
``deliverables/class_mapping.md``). The business methods of the diagram are camelCase methods of the
entities: they change the state through ``app.etats`` (one transition table per object) and never notify
anybody; the controllers (``app.services``) notify, as in the design sequences of section 5.2.

Utilisateur is abstract: Etudiant, RepresentantOrganisme and Administrateur each have their own table
joined one-to-one to ``utilisateur`` (column ``role`` says which one).
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from sqlalchemy import (
    Boolean, CheckConstraint, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, JSONType
from app.etats import (
    StatutCandidature, StatutCompte, StatutEntretien, StatutOffre, StatutOrganisme, StatutProposition,
    StatutSignalement, TransitionInterdite, TypeNotification, ErreurMetier, suivant,
)

ROLES = ("etudiant", "representant", "administrateur")
MODES_STAGE = ("PRESENTIEL", "HYBRIDE", "DISTANCIEL")
CIBLES_SIGNALEMENT = ("OFFRE", "ORGANISME", "UTILISATEUR")
CRITERES = ("SEMANTIQUE", "COMPETENCES")
STATUTS_IA = ("OK", "INDISPONIBLE")
DELAI_REPONSE_PROPOSITION = timedelta(days=7)
CRENEAUX_MIN, CRENEAUX_MAX = 2, 5  # CU24 / CU40: the organisme proposes 2 to 5 interview slots
TYPES_PROPOSITION = ("PFE", "INVITATION")  # PFE subject after CU52, CU51 invitation to apply
ENTRETIEN_NON_TERMINE = "ENTRETIEN_NON_TERMINE"  # CU52 guard: error code (the UI and the tests rely on it)
MESSAGE_ENTRETIEN_NON_TERMINE = ("Le candidat s'accepte après un entretien terminé : "
                                 "marquez d'abord son entretien comme terminé.")


def now() -> datetime:
    return datetime.now(timezone.utc)


def aujourd_hui_tunis() -> date:
    """Today's date in Africa/Tunis (UTC+1, no daylight saving time)."""
    return (now() + timedelta(hours=1)).date()


def aware(d: datetime | None) -> datetime | None:
    """SQLite gives naive datetimes back: they are UTC."""
    return d.replace(tzinfo=timezone.utc) if d is not None and d.tzinfo is None else d


def _check(column: str, values, name: str) -> CheckConstraint:
    allowed = ", ".join(f"'{v}'" for v in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=name)


# --- referentials -------------------------------------------------------------------------------
class Competence(Base):
    __tablename__ = "competence"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    libelle: Mapped[str] = mapped_column(String(100), unique=True)


class Domaine(Base):
    __tablename__ = "domaine"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    libelle: Mapped[str] = mapped_column(String(100), unique=True)


class Ville(Base):
    __tablename__ = "ville"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nom: Mapped[str] = mapped_column(String(100), unique=True)


# --- users ---------------------------------------------------------------------------------------
class Utilisateur(Base):
    """{abstrait}: always one of Etudiant, RepresentantOrganisme or Administrateur."""
    __tablename__ = "utilisateur"
    __table_args__ = (
        _check("role", ROLES, "ck_utilisateur_role"),
        _check("statut", list(StatutCompte), "ck_utilisateur_statut"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255))  # motDePasse, bcrypt
    role: Mapped[str] = mapped_column(String(20))
    statut: Mapped[str] = mapped_column(String(20), default=StatutCompte.EN_ATTENTE)
    date_inscription: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    date_consentement: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # CU01 / CU04
    recevoir_emails: Mapped[bool] = mapped_column(Boolean, default=True)  # CU27 preference
    version_jeton: Mapped[int] = mapped_column(Integer, default=0)  # seDeconnecter() invalidates the tokens

    etudiant: Mapped[Etudiant | None] = relationship(back_populates="utilisateur", uselist=False,
                                                      cascade="all, delete-orphan")
    representant: Mapped[RepresentantOrganisme | None] = relationship(back_populates="utilisateur", uselist=False,
                                                                       cascade="all, delete-orphan")
    administrateur: Mapped[Administrateur | None] = relationship(back_populates="utilisateur", uselist=False,
                                                                  cascade="all, delete-orphan")
    notifications: Mapped[list[Notification]] = relationship(back_populates="utilisateur", cascade="all, delete-orphan",
                                                             order_by="Notification.id.desc()")

    @property
    def nom_affiche(self) -> str:
        if self.etudiant:
            return f"{self.etudiant.prenom} {self.etudiant.nom}"
        if self.representant:
            return f"{self.representant.prenom} {self.representant.nom}"
        return "Administrateur"

    def sAuthentifier(self, mot_de_passe: str) -> bool:
        from app.security import verify_password
        return verify_password(mot_de_passe, self.mot_de_passe_hash)

    def seDeconnecter(self) -> None:
        self.version_jeton += 1

    def reinitialiserMotDePasse(self, nouveau: str) -> None:
        from app.security import hash_password
        self.mot_de_passe_hash = hash_password(nouveau)
        self.version_jeton += 1

    def consulterNotifications(self) -> list[Notification]:
        return list(self.notifications)

    def verifierEmail(self) -> None:
        self.statut = suivant("Compte", self.statut, "verifierEmail")

    def suspendre(self) -> None:
        self.statut = suivant("Compte", self.statut, "suspendre")

    def reactiver(self) -> None:
        self.statut = suivant("Compte", self.statut, "reactiver")


class Etudiant(Base):
    __tablename__ = "etudiant"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    utilisateur_id: Mapped[int] = mapped_column(ForeignKey("utilisateur.id", ondelete="CASCADE"), unique=True)
    nom: Mapped[str] = mapped_column(String(100))
    prenom: Mapped[str] = mapped_column(String(100))
    telephone: Mapped[str | None] = mapped_column(String(30))
    ville: Mapped[str | None] = mapped_column(String(100))
    filiere: Mapped[str | None] = mapped_column(String(150))
    niveau: Mapped[str | None] = mapped_column(String(50))
    etablissement: Mapped[str | None] = mapped_column(String(200))  # not in the document (school name)
    profil_visible: Mapped[bool] = mapped_column(Boolean, default=True)  # CU21: visible to verified organisations

    utilisateur: Mapped[Utilisateur] = relationship(back_populates="etudiant")
    cvs: Mapped[list[CV]] = relationship(back_populates="etudiant", cascade="all, delete-orphan",
                                         order_by="CV.version.desc()")
    preference: Mapped[PreferenceEtudiant | None] = relationship(back_populates="etudiant", uselist=False,
                                                                  cascade="all, delete-orphan")
    favoris: Mapped[list[Favori]] = relationship(back_populates="etudiant", cascade="all, delete-orphan")
    candidatures: Mapped[list[Candidature]] = relationship(back_populates="etudiant", cascade="all, delete-orphan")

    @property
    def cv_actif(self) -> CV | None:
        return next((cv for cv in self.cvs if cv.est_actif), None)

    def gererProfil(self, **champs) -> None:
        for k, v in champs.items():
            setattr(self, k, v)

    def importerCV(self, fichier_pdf: str, nom_fichier: str) -> CV:
        """A new version, which becomes the active CV."""
        version = max((cv.version for cv in self.cvs), default=0) + 1
        for cv in self.cvs:
            cv.est_actif = False
        cv = CV(fichier_pdf=fichier_pdf, nom_fichier=nom_fichier, version=version, est_actif=True)
        self.cvs.append(cv)
        return cv

    def ajouterFavori(self, offre: OffreStage) -> Favori:
        f = next((f for f in self.favoris if f.offre_id == offre.id), None)
        if f is None:
            f = Favori(offre=offre)
            self.favoris.append(f)
        return f

    def deposerCandidature(self, offre: OffreStage, cv: CV, lettre: str | None) -> Candidature:
        c = Candidature(etudiant=self, offre=offre, cv=cv, lettre_motivation=lettre)
        c.statut = suivant("Candidature", None, "deposerCandidature")
        c.historique.append(HistoriqueCandidature(ancien_statut=None, nouveau_statut=c.statut, acteur="etudiant"))
        return c

    def retirerCandidature(self, c: Candidature) -> None:
        c.retirer()

    def repondreProposition(self, p: PropositionPFE, accepte: bool) -> None:
        p.accepter() if accepte else p.refuser()

    def confirmerEntretien(self, e: Entretien, creneau: datetime) -> None:
        """CU40: confirms the interview by choosing one of the proposed slots."""
        e.choisirCreneau(creneau)


class Organisme(Base):
    __tablename__ = "organisme"
    __table_args__ = (_check("statut", list(StatutOrganisme), "ck_organisme_statut"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    raison_sociale: Mapped[str] = mapped_column(String(200))
    secteur: Mapped[str | None] = mapped_column(String(100))
    adresse: Mapped[str | None] = mapped_column(String(255))
    site_web: Mapped[str | None] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    justificatif: Mapped[str | None] = mapped_column(String(255))  # registration number, shown to the administrator
    statut: Mapped[str] = mapped_column(String(30), default=StatutOrganisme.EN_ATTENTE_VERIFICATION)
    motif_refus: Mapped[str | None] = mapped_column(Text)
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    date_verification: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verifie_par_id: Mapped[int | None] = mapped_column(ForeignKey("administrateur.id", ondelete="SET NULL"))

    representants: Mapped[list[RepresentantOrganisme]] = relationship(back_populates="organisme",
                                                                      cascade="all, delete-orphan",
                                                                      order_by="RepresentantOrganisme.id")
    offres: Mapped[list[OffreStage]] = relationship(back_populates="organisme", cascade="all, delete-orphan")
    verifie_par: Mapped[Administrateur | None] = relationship()

    def valider(self, admin: Administrateur | None = None) -> None:
        self.statut = suivant("Organisme", self.statut, "valider")
        self.date_verification, self.verifie_par, self.motif_refus = now(), admin, None

    def refuser(self, motif: str, admin: Administrateur | None = None) -> None:
        if not (motif or "").strip():
            raise ErreurMetier("Le motif du refus est obligatoire")
        self.statut = suivant("Organisme", self.statut, "refuser")
        self.date_verification, self.verifie_par, self.motif_refus = now(), admin, motif.strip()


class RepresentantOrganisme(Base):
    __tablename__ = "representant_organisme"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    utilisateur_id: Mapped[int] = mapped_column(ForeignKey("utilisateur.id", ondelete="CASCADE"), unique=True)
    organisme_id: Mapped[int] = mapped_column(ForeignKey("organisme.id", ondelete="CASCADE"), index=True)
    nom: Mapped[str] = mapped_column(String(100))
    prenom: Mapped[str] = mapped_column(String(100))
    fonction: Mapped[str | None] = mapped_column(String(100))

    utilisateur: Mapped[Utilisateur] = relationship(back_populates="representant")
    organisme: Mapped[Organisme] = relationship(back_populates="representants")

    def creerOffre(self, **champs) -> OffreStage:
        o = OffreStage(statut=StatutOffre.BROUILLON, **champs)
        self.organisme.offres.append(o)
        return o

    def publierOffre(self, o: OffreStage) -> None:
        o.publier()

    def consulterCandidatures(self, o: OffreStage) -> list[Candidature]:
        return list(o.candidatures)

    def decider(self, c: Candidature, decision: str) -> None:
        """decision: PRESELECTIONNEE, ACCEPTEE or REFUSEE (CU49, CU52, CU50: the alt fragment of the CU23 sequence)."""
        actions = {StatutCandidature.PRESELECTIONNEE: c.preselectionner, StatutCandidature.ACCEPTEE: c.accepter,
                   StatutCandidature.REFUSEE: c.refuser}
        if decision not in actions:
            raise TransitionInterdite("Candidature", c.statut, f"décider {decision}")
        actions[decision]()

    def planifierEntretien(self, c: Candidature, creneaux: list[datetime], lieu: str | None, lien: str | None,
                           commentaire: str | None = None) -> Entretien:
        return Entretien.planifier(c, creneaux, lieu, lien, commentaire)

    def envoyerProposition(self, c: Candidature, sujet: str) -> PropositionPFE:
        return PropositionPFE.envoyer(c, sujet)


class Administrateur(Base):
    __tablename__ = "administrateur"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    utilisateur_id: Mapped[int] = mapped_column(ForeignKey("utilisateur.id", ondelete="CASCADE"), unique=True)
    niveau_acces: Mapped[int] = mapped_column(Integer, default=1)

    utilisateur: Mapped[Utilisateur] = relationship(back_populates="administrateur")

    def verifierOrganisme(self, org: Organisme, decision: bool, motif: str | None = None) -> None:
        org.valider(self) if decision else org.refuser(motif or "", self)

    def modererSignalement(self, s: Signalement, decision: str, fonde: bool) -> None:
        s.traiter(decision, fonde, self)


# --- offers ----------------------------------------------------------------------------------------
class ChampsManquants(Exception):
    def __init__(self, champs: list[str]):
        self.champs = champs
        super().__init__("Champs obligatoires à compléter : " + ", ".join(champs))


class OffreStage(Base):
    __tablename__ = "offre_stage"
    __table_args__ = (_check("statut", list(StatutOffre), "ck_offre_statut"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organisme_id: Mapped[int] = mapped_column(ForeignKey("organisme.id", ondelete="CASCADE"), index=True)
    titre: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    duree: Mapped[int | None] = mapped_column(Integer)  # months
    remuneration: Mapped[int | None] = mapped_column(Integer)  # TND per month
    date_publication: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    date_limite: Mapped[date | None] = mapped_column(Date)
    statut: Mapped[str] = mapped_column(String(20), default=StatutOffre.BROUILLON)
    ville_id: Mapped[int | None] = mapped_column(ForeignKey("ville.id"))
    domaine_id: Mapped[int | None] = mapped_column(ForeignKey("domaine.id"))
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    organisme: Mapped[Organisme] = relationship(back_populates="offres")
    ville: Mapped[Ville | None] = relationship()
    domaine: Mapped[Domaine | None] = relationship()
    competences: Mapped[list[OffreCompetence]] = relationship(
        back_populates="offre", order_by="OffreCompetence.ordre", cascade="all, delete-orphan")
    criteres: Mapped[list[CritereMatching]] = relationship(back_populates="offre", cascade="all, delete-orphan")
    candidatures: Mapped[list[Candidature]] = relationship(back_populates="offre", cascade="all, delete-orphan")

    CHAMPS_OBLIGATOIRES = {"titre": "titre", "description": "description", "competences": "compétences",
                           "duree": "durée", "date_limite": "date limite"}

    @property
    def libelles_competences(self) -> list[str]:
        return [oc.competence.libelle for oc in self.competences]

    def champsManquants(self) -> list[str]:
        """verifierChampsObligatoires() of the CU44 sequences: the French names of the missing fields."""
        manque = [nom for champ, nom in self.CHAMPS_OBLIGATOIRES.items()
                  if not (self.competences if champ == "competences" else getattr(self, champ))]
        if self.date_limite is not None and self.date_limite < aujourd_hui_tunis():
            manque.append("date limite (dépassée)")
        return manque

    def publier(self) -> None:
        nouveau = suivant("OffreStage", self.statut, "publier")
        if self.organisme.statut != StatutOrganisme.VERIFIE:
            raise TransitionInterdite("Organisme", self.organisme.statut, "publier une offre")
        manque = self.champsManquants()
        if manque:
            raise ChampsManquants(manque)
        self.statut = nouveau
        self.date_publication = now()

    def suspendre(self) -> None:
        self.statut = suivant("OffreStage", self.statut, "suspendre")

    def cloturer(self) -> None:
        self.statut = suivant("OffreStage", self.statut, "cloturer")

    def modifier(self, **champs) -> None:
        """Only a draft or a suspended offer can be edited (students applied to the published text)."""
        if self.statut not in (StatutOffre.BROUILLON, StatutOffre.SUSPENDUE):
            raise TransitionInterdite("OffreStage", self.statut, "modifier")
        for k, v in champs.items():
            setattr(self, k, v)

    def estOuverte(self) -> bool:
        return self.statut == StatutOffre.PUBLIEE and (self.date_limite is None
                                                       or self.date_limite >= aujourd_hui_tunis())


class OffreCompetence(Base):
    """OffreStage 0..* — 1..* Competence (requiert). The order is part of what the AI module embeds."""
    __tablename__ = "offre_competence"

    offre_id: Mapped[int] = mapped_column(ForeignKey("offre_stage.id", ondelete="CASCADE"), primary_key=True)
    competence_id: Mapped[int] = mapped_column(ForeignKey("competence.id"), primary_key=True)
    ordre: Mapped[int] = mapped_column(Integer, default=0)

    offre: Mapped[OffreStage] = relationship(back_populates="competences")
    competence: Mapped[Competence] = relationship()


class CritereMatching(Base):
    """A weight of the matching score. Rows without an offer are the global policy (CU31); rows of an
    offer (composition OffreStage 1 ◆ 0..* CritereMatching) win over the global ones for that offer.

    critere SEMANTIQUE weighs s_sem and COMPETENCES weighs c_comp (the two parts the AI module returns);
    niveau_requis (0 to 1) is the minimum of that part for a recommendation (CU11, CU22).
    """
    __tablename__ = "critere_matching"
    __table_args__ = (
        _check("critere", CRITERES, "ck_critere_matching_critere"),
        UniqueConstraint("offre_id", "critere", name="uq_critere_offre"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    offre_id: Mapped[int | None] = mapped_column(ForeignKey("offre_stage.id", ondelete="CASCADE"))
    critere: Mapped[str] = mapped_column(String(20))
    poids: Mapped[float] = mapped_column(Float)
    niveau_requis: Mapped[float] = mapped_column(Float, default=0.0)

    offre: Mapped[OffreStage | None] = relationship(back_populates="criteres")

    def modifierPoids(self, p: float) -> None:
        if not 0.0 <= p <= 1.0:
            raise ErreurMetier("Le poids doit être compris entre 0 et 1")
        self.poids = p


# --- student side --------------------------------------------------------------------------------
class CV(Base):
    __tablename__ = "cv"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    etudiant_id: Mapped[int] = mapped_column(ForeignKey("etudiant.id", ondelete="CASCADE"), index=True)
    fichier_pdf: Mapped[str] = mapped_column(String(500))  # fichierPDF: path relative to UPLOAD_DIR
    nom_fichier: Mapped[str] = mapped_column(String(255))
    texte_extrait: Mapped[str | None] = mapped_column(Text)  # exactly as /ai/cv/analyse returned it (replay)
    version: Mapped[int] = mapped_column(Integer, default=1)
    est_actif: Mapped[bool] = mapped_column(Boolean, default=True)
    date_import: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    etudiant: Mapped[Etudiant] = relationship(back_populates="cvs")
    competences: Mapped[list[CVCompetence]] = relationship(order_by="CVCompetence.ordre", cascade="all, delete-orphan")
    analyse: Mapped[AnalyseCV | None] = relationship(back_populates="cv", uselist=False, cascade="all, delete-orphan")

    @property
    def libelles_competences(self) -> list[str]:
        return [cc.competence.libelle for cc in self.competences]

    @staticmethod
    def verifierFormat(contenu: bytes, taille_max_mo: int) -> bool:
        return contenu.startswith(b"%PDF") and len(contenu) <= taille_max_mo * 1024 * 1024

    def extraireTexte(self, texte: str, competences: list[Competence]) -> None:
        """Stores the text and skills the AI module read from the PDF (the reading is the module's job)."""
        self.texte_extrait = texte
        self.competences = [CVCompetence(competence=c, ordre=i) for i, c in enumerate(competences)]


class CVCompetence(Base):
    """CV 0..* — 0..* Competence (contient), in the order the AI module returned them."""
    __tablename__ = "cv_competence"

    cv_id: Mapped[int] = mapped_column(ForeignKey("cv.id", ondelete="CASCADE"), primary_key=True)
    competence_id: Mapped[int] = mapped_column(ForeignKey("competence.id"), primary_key=True)
    ordre: Mapped[int] = mapped_column(Integer, default=0)

    competence: Mapped[Competence] = relationship()


class AnalyseCV(Base):
    """The ATS analysis of a CV (the AI module's report), plus the AI results cached for this CV
    (recommendations of CU34 and skill gaps, keyed by the offer set they were computed for)."""
    __tablename__ = "analyse_cv"
    __table_args__ = (_check("statut_ia", STATUTS_IA, "ck_analyse_statut_ia"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cv_id: Mapped[int] = mapped_column(ForeignKey("cv.id", ondelete="CASCADE"), unique=True)
    statut_ia: Mapped[str] = mapped_column(String(20), default="OK")
    erreur_ia: Mapped[str | None] = mapped_column(Text)
    score_ats: Mapped[int | None] = mapped_column(Integer)
    label: Mapped[str | None] = mapped_column(String(20))
    rapport: Mapped[dict | None] = mapped_column(JSONType)
    plan: Mapped[dict | None] = mapped_column(JSONType)
    recommandations: Mapped[list | None] = mapped_column(JSONType)
    recommandations_cle: Mapped[str | None] = mapped_column(String(64))
    explications_organisme: Mapped[dict | None] = mapped_column(JSONType)  # CU36, by offer id
    lacunes: Mapped[dict | None] = mapped_column(JSONType)
    lacunes_cle: Mapped[str | None] = mapped_column(String(64))
    # The same AI texts in another language than AI_LANG: {"en": {"rapport", "plan", "lacunes", "lacunes_cle"}}
    traductions: Mapped[dict | None] = mapped_column(JSONType)
    date_analyse: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    cv: Mapped[CV] = relationship(back_populates="analyse")

    @property
    def pointsForts(self) -> list[str]:
        return [it["label"] for it in (self.rapport or {}).get("items", []) if it.get("earned") == it.get("max")]

    @property
    def competencesManquantes(self) -> list[str]:
        return [g.get("skill") for g in (self.lacunes or {}).get("skills_to_learn", [])]

    @property
    def suggestions(self) -> list[str]:
        return [it["fix"] for it in (self.rapport or {}).get("items", []) if it.get("fix")]

    def genererRapport(self) -> dict | None:
        return self.rapport


class PreferenceEtudiant(Base):
    __tablename__ = "preference_etudiant"
    __table_args__ = (_check("mode_stage", MODES_STAGE, "ck_preference_mode"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    etudiant_id: Mapped[int] = mapped_column(ForeignKey("etudiant.id", ondelete="CASCADE"), unique=True)
    mode_stage: Mapped[str | None] = mapped_column(String(20))
    duree_souhaitee: Mapped[int | None] = mapped_column(Integer)  # months
    date_debut_dispo: Mapped[date | None] = mapped_column(Date)
    date_fin_dispo: Mapped[date | None] = mapped_column(Date)
    domaine_id: Mapped[int | None] = mapped_column(ForeignKey("domaine.id"))  # not in the document
    ville_id: Mapped[int | None] = mapped_column(ForeignKey("ville.id"))  # not in the document

    etudiant: Mapped[Etudiant] = relationship(back_populates="preference")
    domaine: Mapped[Domaine | None] = relationship()
    ville: Mapped[Ville | None] = relationship()

    def definir(self, **champs) -> None:
        debut = champs.get("date_debut_dispo", self.date_debut_dispo)
        fin = champs.get("date_fin_dispo", self.date_fin_dispo)
        if debut and fin and fin < debut:
            raise ErreurMetier("La fin de disponibilité doit suivre le début")
        if champs.get("mode_stage") not in (None, *MODES_STAGE):
            raise ErreurMetier("Mode de stage inconnu")
        for k, v in champs.items():
            setattr(self, k, v)


class Favori(Base):
    """Association class Etudiant 0..* — 0..* OffreStage, carrying dateAjout."""
    __tablename__ = "favori"

    etudiant_id: Mapped[int] = mapped_column(ForeignKey("etudiant.id", ondelete="CASCADE"), primary_key=True)
    offre_id: Mapped[int] = mapped_column(ForeignKey("offre_stage.id", ondelete="CASCADE"), primary_key=True)
    date_ajout: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    etudiant: Mapped[Etudiant] = relationship(back_populates="favoris")
    offre: Mapped[OffreStage] = relationship()


# --- applications --------------------------------------------------------------------------------
class Candidature(Base):
    __tablename__ = "candidature"
    __table_args__ = (
        UniqueConstraint("etudiant_id", "offre_id", name="uq_candidature_etudiant_offre"),
        _check("statut", list(StatutCandidature), "ck_candidature_statut"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    etudiant_id: Mapped[int] = mapped_column(ForeignKey("etudiant.id", ondelete="CASCADE"), index=True)
    offre_id: Mapped[int] = mapped_column(ForeignKey("offre_stage.id", ondelete="CASCADE"), index=True)
    cv_id: Mapped[int] = mapped_column(ForeignKey("cv.id"))
    date_depot: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    lettre_motivation: Mapped[str | None] = mapped_column(Text)
    statut: Mapped[str] = mapped_column(String(20), default=StatutCandidature.EN_ATTENTE)
    date_maj: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    etudiant: Mapped[Etudiant] = relationship(back_populates="candidatures")
    offre: Mapped[OffreStage] = relationship(back_populates="candidatures")
    cv: Mapped[CV] = relationship()
    score: Mapped[ScoreMatching | None] = relationship(back_populates="candidature", uselist=False,
                                                       cascade="all, delete-orphan")
    entretiens: Mapped[list[Entretien]] = relationship(back_populates="candidature", order_by="Entretien.date_heure",
                                                       cascade="all, delete-orphan")
    messages: Mapped[list[Message]] = relationship(back_populates="candidature", order_by="Message.id",
                                                   cascade="all, delete-orphan")
    proposition: Mapped[PropositionPFE | None] = relationship(back_populates="candidature", uselist=False,
                                                              cascade="all, delete-orphan")
    historique: Mapped[list[HistoriqueCandidature]] = relationship(order_by="HistoriqueCandidature.id",
                                                                   cascade="all, delete-orphan")

    def verifierRecevabilite(self) -> bool:
        from app.regles import recevabilite
        return not recevabilite(self.etudiant, self.offre, self.cv)

    def _passer(self, evenement: str, acteur: str) -> None:
        ancien = self.statut
        self.statut = suivant("Candidature", ancien, evenement)
        self.date_maj = now()
        self.historique.append(HistoriqueCandidature(ancien_statut=ancien, nouveau_statut=self.statut, acteur=acteur))

    def preselectionner(self) -> None:
        self._passer("preselectionner", "organisme")

    def aEntretienTermine(self) -> bool:
        return any(e.statut == StatutEntretien.TERMINE for e in self.entretiens)

    def accepter(self) -> None:
        """CU52 and the guard of the state diagram: accepter() [entretien terminé]."""
        if self.statut == StatutCandidature.PRESELECTIONNEE and not self.aEntretienTermine():
            raise TransitionInterdite("Candidature", self.statut, "accepter", code=ENTRETIEN_NON_TERMINE,
                                      message=MESSAGE_ENTRETIEN_NON_TERMINE)
        self._passer("accepter", "organisme")

    def refuser(self) -> None:
        self._passer("refuser", "organisme")

    def retirer(self) -> None:
        self._passer("retirer", "etudiant")

    def refuserSurCloture(self) -> None:
        self._passer("cloturerOffre", "systeme")


class HistoriqueCandidature(Base):
    """CU14: one row per status change (not in the class diagram: the history the use case asks for)."""
    __tablename__ = "historique_candidature"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidature_id: Mapped[int] = mapped_column(ForeignKey("candidature.id", ondelete="CASCADE"), index=True)
    ancien_statut: Mapped[str | None] = mapped_column(String(20))
    nouveau_statut: Mapped[str] = mapped_column(String(20))
    acteur: Mapped[str] = mapped_column(String(20))  # etudiant, organisme, systeme
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class ScoreMatching(Base):
    """Candidature 1 — 0..1 ScoreMatching: the matching of the application's CV with the offer."""
    __tablename__ = "score_matching"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidature_id: Mapped[int] = mapped_column(ForeignKey("candidature.id", ondelete="CASCADE"), unique=True)
    valeur: Mapped[float | None] = mapped_column(Float)  # 0-100 with the matching policy (CU31)
    detail: Mapped[dict | None] = mapped_column(JSONType)  # {disponible, match, explication, erreur}
    date_calcul: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    candidature: Mapped[Candidature] = relationship(back_populates="score")

    @property
    def match(self) -> dict | None:
        return (self.detail or {}).get("match")

    def calculer(self, politique) -> float | None:
        """The score with the policy weights, from the two parts the AI module returned (no AI call)."""
        m = self.match
        self.valeur = None if m is None else politique.score(m)
        return self.valeur


class Entretien(Base):
    """Candidature 1 ◆ 0..* Entretien. The organisme proposes 2 to 5 slots (``creneaux``, CU24); the student
    chooses one (CU40: PLANIFIE -> CONFIRME, ``date_heure`` becomes the chosen slot) or declines them all
    (PLANIFIE -> ANNULE). While no slot is chosen ``date_heure`` is the earliest slot."""
    __tablename__ = "entretien"
    __table_args__ = (_check("statut", list(StatutEntretien), "ck_entretien_statut"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidature_id: Mapped[int] = mapped_column(ForeignKey("candidature.id", ondelete="CASCADE"), index=True)
    date_heure: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    creneaux: Mapped[list | None] = mapped_column(JSONType)  # ISO 8601 UTC strings, sorted
    lieu: Mapped[str | None] = mapped_column(String(255))
    lien: Mapped[str | None] = mapped_column(String(500))  # video call link
    statut: Mapped[str] = mapped_column(String(20), default=StatutEntretien.PLANIFIE)
    commentaire: Mapped[str | None] = mapped_column(Text)
    annule_par: Mapped[str | None] = mapped_column(String(20))  # etudiant or organisme
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    candidature: Mapped[Candidature] = relationship(back_populates="entretiens")

    @staticmethod
    def _utc(d: datetime) -> datetime:
        return aware(d).astimezone(timezone.utc).replace(microsecond=0)

    @property
    def liste_creneaux(self) -> list[datetime]:
        if self.creneaux:
            return [datetime.fromisoformat(x) for x in self.creneaux]
        return [aware(self.date_heure)]

    @classmethod
    def verifierCreneaux(cls, creneaux: list[datetime]) -> list[datetime]:
        """2 to 5 slots, all in the future, no two the same. Returns them in UTC, sorted."""
        if not CRENEAUX_MIN <= len(creneaux) <= CRENEAUX_MAX:
            raise ErreurMetier(f"Proposez entre {CRENEAUX_MIN} et {CRENEAUX_MAX} créneaux", "CRENEAUX_NOMBRE")
        utc = [cls._utc(d) for d in creneaux]
        if any(d <= now() for d in utc):
            raise ErreurMetier("Chaque créneau doit être dans le futur", "CRENEAU_PASSE")
        if len(set(utc)) != len(utc):
            raise ErreurMetier("Deux créneaux proposés sont identiques", "CRENEAUX_DOUBLONS")
        return sorted(utc)

    @classmethod
    def planifier(cls, c: Candidature, creneaux: list[datetime], lieu: str | None, lien: str | None,
                  commentaire: str | None = None) -> Entretien:
        if c.statut != StatutCandidature.PRESELECTIONNEE:
            raise TransitionInterdite("Candidature", c.statut, "planifier un entretien")
        slots = cls.verifierCreneaux(creneaux)
        if not ((lieu or "").strip() or (lien or "").strip()):
            raise ErreurMetier("Indiquez un lieu ou un lien de visioconférence", "LIEU_MANQUANT")
        e = cls(date_heure=slots[0], creneaux=[d.isoformat() for d in slots], lieu=lieu, lien=lien,
                commentaire=commentaire)
        e.statut = suivant("Entretien", None, "planifier")
        c.entretiens.append(e)
        return e

    def choisirCreneau(self, creneau: datetime) -> None:
        """CU40: the chosen slot becomes the interview date (PLANIFIE -> CONFIRME)."""
        if self.statut != StatutEntretien.PLANIFIE:
            raise TransitionInterdite("Entretien", self.statut, "choisir un créneau")
        choisi = self._utc(creneau)
        if choisi not in self.liste_creneaux:
            raise ErreurMetier("Ce créneau ne fait pas partie des créneaux proposés", "CRENEAU_INCONNU")
        if choisi <= now():
            raise ErreurMetier("Ce créneau est passé : choisissez-en un autre ou déclinez", "CRENEAU_EXPIRE")
        self.statut = suivant("Entretien", self.statut, "confirmer")
        self.date_heure = choisi

    def declinerCreneaux(self) -> None:
        """CU40: none of the slots suits the student (PLANIFIE -> ANNULE)."""
        if self.statut != StatutEntretien.PLANIFIE:
            raise TransitionInterdite("Entretien", self.statut, "décliner les créneaux")
        self.annuler("etudiant")

    def annuler(self, par: str) -> None:
        self.statut = suivant("Entretien", self.statut, "annuler")
        self.annule_par = par

    def estPasse(self) -> bool:
        return aware(self.date_heure) <= now()

    def terminer(self) -> None:
        """Only a confirmed interview whose slot has passed is finished."""
        nouveau = suivant("Entretien", self.statut, "terminer")
        if not self.estPasse():
            raise ErreurMetier("L'entretien n'a pas encore eu lieu : il se termine après la date choisie",
                               "ENTRETIEN_A_VENIR")
        self.statut = nouveau


class PropositionPFE(Base):
    """Two kinds, one state machine {ENVOYEE, ACCEPTEE, REFUSEE, EXPIREE}, 7 days to answer:

    - PFE: Candidature 1 — 0..1 PropositionPFE, the PFE subject proposed to an accepted student (after CU52);
    - INVITATION (CU51): an organisme invites a recommended student to apply to a published offer. It names
      the student and the offer and has no application; the student accepts by applying (CU13).
    """
    __tablename__ = "proposition_pfe"
    __table_args__ = (_check("statut", list(StatutProposition), "ck_proposition_statut"),
                      _check("type", TYPES_PROPOSITION, "ck_proposition_type"))

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    type: Mapped[str] = mapped_column(String(20), default="PFE", server_default="PFE")
    candidature_id: Mapped[int | None] = mapped_column(ForeignKey("candidature.id", ondelete="CASCADE"), unique=True)
    etudiant_id: Mapped[int | None] = mapped_column(ForeignKey("etudiant.id", ondelete="CASCADE"))
    offre_id: Mapped[int | None] = mapped_column(ForeignKey("offre_stage.id", ondelete="CASCADE"))
    sujet: Mapped[str] = mapped_column(Text)  # the PFE subject, or the invitation's message
    date_envoi: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    date_expiration: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    date_reponse: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    statut: Mapped[str] = mapped_column(String(20), default=StatutProposition.ENVOYEE)

    candidature: Mapped[Candidature | None] = relationship(back_populates="proposition")
    etudiant: Mapped[Etudiant | None] = relationship()
    offre: Mapped[OffreStage | None] = relationship()

    @classmethod
    def envoyer(cls, c: Candidature, sujet: str) -> PropositionPFE:
        if c.statut != StatutCandidature.ACCEPTEE:
            raise TransitionInterdite("Candidature", c.statut, "envoyer une proposition")
        if c.proposition is not None:
            raise TransitionInterdite("PropositionPFE", c.proposition.statut, "envoyer")
        if not (sujet or "").strip():
            raise ErreurMetier("Le sujet est obligatoire")
        t = now()
        p = cls(type="PFE", sujet=sujet.strip(), date_envoi=t, date_expiration=t + DELAI_REPONSE_PROPOSITION,
                etudiant_id=c.etudiant_id, offre_id=c.offre_id)
        p.statut = suivant("PropositionPFE", None, "envoyer")
        c.proposition = p
        return p

    @classmethod
    def inviter(cls, etudiant: Etudiant, offre: OffreStage, message: str | None,
                invitations: list[PropositionPFE]) -> PropositionPFE:
        """CU51. ``invitations``: the ones already sent to this student for this offer."""
        if offre.statut != StatutOffre.PUBLIEE:
            raise ErreurMetier("Seule une offre publiée permet d'inviter à postuler", "OFFRE_NON_PUBLIEE")
        if any(c.offre_id == offre.id for c in etudiant.candidatures):
            raise ErreurMetier("Ce candidat a déjà postulé à cette offre", "DEJA_POSTULE")
        if any(p.statut == StatutProposition.ENVOYEE and not p.estExpiree() for p in invitations):
            raise ErreurMetier("Ce candidat a déjà une invitation en cours pour cette offre", "INVITATION_EXISTANTE")
        t = now()
        # empty message: the screens show their own sentence, in the interface language
        p = cls(type="INVITATION", sujet=(message or "").strip(), date_envoi=t, date_expiration=t + DELAI_REPONSE_PROPOSITION,
                etudiant=etudiant, offre=offre)
        p.statut = suivant("PropositionPFE", None, "envoyer")
        return p

    def estExpiree(self) -> bool:
        return self.statut == StatutProposition.ENVOYEE and aware(self.date_expiration) < now()

    def _repondre(self, evenement: str) -> None:
        if self.estExpiree():
            self.expirer()
        self.statut = suivant("PropositionPFE", self.statut, evenement)
        self.date_reponse = now()

    def accepter(self) -> None:
        self._repondre("accepter")

    def refuser(self) -> None:
        self._repondre("refuser")

    def expirer(self) -> None:
        self.statut = suivant("PropositionPFE", self.statut, "expirer")


class Message(Base):
    """Candidature 1 ◆ 0..* Message (CU26)."""
    __tablename__ = "message"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidature_id: Mapped[int] = mapped_column(ForeignKey("candidature.id", ondelete="CASCADE"), index=True)
    auteur_id: Mapped[int | None] = mapped_column(ForeignKey("utilisateur.id", ondelete="SET NULL"))
    contenu: Mapped[str] = mapped_column(Text)
    date_envoi: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    lu: Mapped[bool] = mapped_column(Boolean, default=False)

    candidature: Mapped[Candidature] = relationship(back_populates="messages")
    auteur: Mapped[Utilisateur | None] = relationship()

    @classmethod
    def envoyer(cls, c: Candidature, auteur: Utilisateur, contenu: str) -> Message:
        if c.statut == StatutCandidature.RETIREE:
            raise TransitionInterdite("Candidature", c.statut, "envoyer un message")
        if not (contenu or "").strip():
            raise ErreurMetier("Le message est vide")
        m = cls(auteur=auteur, contenu=contenu.strip())
        c.messages.append(m)
        return m


class Notification(Base):
    __tablename__ = "notification"
    __table_args__ = (_check("type", list(TypeNotification), "ck_notification_type"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    utilisateur_id: Mapped[int] = mapped_column(ForeignKey("utilisateur.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(30))
    message: Mapped[str] = mapped_column(Text)
    message_en: Mapped[str | None] = mapped_column(Text)  # the same text in English (FR | EN switch)
    lien: Mapped[str | None] = mapped_column(String(255))  # screen of the object concerned
    date_envoi: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    lue: Mapped[bool] = mapped_column(Boolean, default=False)

    utilisateur: Mapped[Utilisateur] = relationship(back_populates="notifications")

    def marquerCommeLue(self) -> None:
        self.lue = True

    @property
    def texte(self) -> str:
        """The message in the language of the request (French when there is no English text)."""
        from app.langue import langue
        if langue() != "en":
            return self.message
        from app.traduction import notification_en
        return self.message_en or notification_en(self.message) or self.message


class Signalement(Base):
    """Utilisateur 1 — 0..* Signalement (émet): a report about an offer, an organisation or an account."""
    __tablename__ = "signalement"
    __table_args__ = (
        _check("statut", list(StatutSignalement), "ck_signalement_statut"),
        _check("cible_type", CIBLES_SIGNALEMENT, "ck_signalement_cible"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    auteur_id: Mapped[int | None] = mapped_column(ForeignKey("utilisateur.id", ondelete="SET NULL"), index=True)
    cible_type: Mapped[str] = mapped_column(String(20))
    cible_id: Mapped[int] = mapped_column(Integer)
    motif: Mapped[str] = mapped_column(Text)
    date_signalement: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    statut: Mapped[str] = mapped_column(String(20), default=StatutSignalement.OUVERT)
    decision: Mapped[str | None] = mapped_column(Text)
    traite_par_id: Mapped[int | None] = mapped_column(ForeignKey("administrateur.id", ondelete="SET NULL"))
    date_traitement: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    auteur: Mapped[Utilisateur | None] = relationship()

    def traiter(self, decision: str, fonde: bool, admin: Administrateur | None = None) -> None:
        """fonde: the report is founded (TRAITE, an action was taken) or not (REJETE)."""
        self.statut = suivant("Signalement", self.statut, "traiter" if fonde else "rejeter")
        self.decision, self.date_traitement = decision, now()
        self.traite_par_id = admin.id if admin else None
