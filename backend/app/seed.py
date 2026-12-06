"""Demo seed data, for one dataset of the AI module (``ai_module/data/sets/registry.yaml``).

demo-v1 (default): the 8 offers of ``ai_module/data/offers.json`` with the same ids, titles,
descriptions, durations, cities and required skills in the same order (the AI replay cache only
answers inputs it has recorded), and 3 student accounts matching the 3 CV PDFs of
``ai_module/data/cvs/``.
extended-v1: the 12 offers of ``data/sets/extended-v1/offers.json`` (ids 101-112) owned by six
fictional organisations, and one student account per candidate of ``candidates.yaml``.
The PDFs are uploaded during the demo, they are not stored by the seed.

Run: ``python -m app.seed`` (does nothing if users exist), ``python -m app.seed --reset``,
``python -m app.seed --reset --dataset extended-v1``.
"""
from __future__ import annotations

import argparse
import json
import shutil
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import yaml
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import Base, SessionLocal, engine
from app.etats import StatutCompte, StatutEntretien, StatutOrganisme
from app.models import (
    Administrateur, Competence, CritereMatching, Domaine, Entretien, Etudiant, OffreCompetence, OffreStage, Organisme,
    PreferenceEtudiant, RepresentantOrganisme, Utilisateur, Ville,
)
from app.regles import POIDS_MODULE_IA
from app.security import hash_password

ADMIN = {"email": "admin@stagi.example.com", "password": "Admin123!"}
ORG_PASSWORD = "Organisme123!"

DOMAINES = ["Intelligence artificielle", "Données et BI", "Développement web", "Systèmes embarqués et IoT",
            "Vision par ordinateur", "Sécurité et cloud"]
VILLES = ["Tunis", "Ariana", "Ben Arous", "Bizerte", "Nabeul", "Sousse", "Monastir", "Sfax", "Gabès"]
# offer id -> (domaine, monthly pay in TND); the AI module's offer files have neither
OFFRES_EXTRA = {
    1: ("Intelligence artificielle", 900), 2: ("Vision par ordinateur", 700), 3: ("Données et BI", 800),
    4: ("Développement web", 600), 5: ("Systèmes embarqués et IoT", 600), 6: ("Intelligence artificielle", 800),
    7: ("Intelligence artificielle", 700), 8: ("Données et BI", 700),
    101: ("Intelligence artificielle", 900), 102: ("Intelligence artificielle", 900), 103: ("Vision par ordinateur", 700),
    104: ("Vision par ordinateur", 800), 105: ("Données et BI", 800), 106: ("Données et BI", 700),
    107: ("Développement web", 600), 108: ("Développement web", 600), 109: ("Systèmes embarqués et IoT", 500),
    110: ("Données et BI", 700), 111: ("Sécurité et cloud", 800), 112: ("Sécurité et cloud", 900),
}

# (organisme, its representative, offers it owns). Atlas AI Labs waits for verification: the administrator
# verifies it during the demo (CU29), then its representative publishes offer 1 (seeded as a draft, CU44).
ORGANISMES = [
    {"raison_sociale": "Atlas AI Labs", "secteur": "Intelligence artificielle", "adresse": "Les Berges du Lac, Tunis",
     "statut": "EN_ATTENTE_VERIFICATION", "site_web": "https://atlas-ai.example.com", "justificatif": "RNE 1789456A",
     "description": "Start-up qui conçoit des assistants conversationnels pour le commerce et le service client.",
     "representant": {"email": "rh@atlas-ai.example.com", "prenom": "Leila", "nom": "Haddad",
                      "fonction": "Responsable recrutement"},
     "offres": {1: "BROUILLON", 6: "PUBLIEE"}},
    {"raison_sociale": "Carthage Data", "secteur": "Données et analytique", "adresse": "Centre Urbain Nord, Tunis",
     "statut": "VERIFIE", "site_web": "https://carthage-data.example.com", "justificatif": "RNE 1654321B",
     "description": "Ingénierie des données et informatique décisionnelle pour l'industrie et la distribution.",
     "representant": {"email": "rh@carthage-data.example.com", "prenom": "Mehdi", "nom": "Gharbi",
                      "fonction": "Directeur technique"},
     "offres": {3: "PUBLIEE", 7: "PUBLIEE", 8: "PUBLIEE"}},
    {"raison_sociale": "Medina Tech", "secteur": "Logiciel et systèmes embarqués", "adresse": "Route de Tunis, Sfax",
     "statut": "VERIFIE", "site_web": "https://medina-tech.example.com", "justificatif": "RNE 1598765C",
     "description": "Logiciel, vision par ordinateur et objets connectés.",
     "representant": {"email": "rh@medina-tech.example.com", "prenom": "Amira", "nom": "Ben Ali",
                      "fonction": "Chargée des stages"},
     "offres": {2: "PUBLIEE", 4: "PUBLIEE", 5: "PUBLIEE"}},
]

STUDENTS = [
    {"email": "sami.bensalah@example.com", "password": "Etudiant123!", "prenom": "Sami", "nom": "Ben Salah",
     "etablissement": "ENSIT", "filiere": "Génie informatique", "niveau": "Bac+5", "ville": "Tunis",
     "cv": "sami_ben_salah.pdf",
     "preference": {"mode_stage": "PRESENTIEL", "duree_souhaitee": 6, "date_debut_dispo": date(2027, 2, 1),
                    "date_fin_dispo": date(2027, 7, 31), "domaine": "Intelligence artificielle", "ville": "Tunis"}},
    {"email": "yasmine.trabelsi@example.com", "password": "Etudiant123!", "prenom": "Yasmine", "nom": "Trabelsi",
     "etablissement": "ENIS", "filiere": "Génie électrique", "niveau": "Bac+5", "ville": "Sfax",
     "cv": "yasmine_trabelsi.pdf"},
    {"email": "karim.mansour@example.com", "password": "Etudiant123!", "prenom": "Karim", "nom": "Mansour",
     "etablissement": "ISET Radès", "filiere": "Technologies de l'informatique", "niveau": "Bac+3", "ville": "Tunis",
     "cv": "karim_mansour.pdf"},
]

DATE_LIMITE = date(2027, 3, 31)

# demo-v1: an application whose interview took place yesterday, so that the golden path can mark it as finished
# and accept the candidate (CU24 -> CU25 -> CU52) without waiting for a future slot. Karim applied to offer 6 of
# Atlas AI Labs, was shortlisted, chose the morning slot (CU40); the interview is CONFIRME.
ENTRETIEN_PASSE = {"etudiant": "karim.mansour@example.com", "offre": 6, "cv": "karim_mansour.pdf",
                   "lieu": "Atlas AI Labs, Les Berges du Lac, Tunis",
                   "lettre": "Je souhaite rejoindre votre équipe pour mon projet de fin d'études."}
DEFAULT_DATASET = "demo-v1"

# extended-v1: six fictional organisations own the 12 offers. Lexia Legal AI waits for verification, like Atlas
# AI Labs in demo-v1: the administrator verifies it, then it publishes offer 101 (seeded as a draft).
EXTENDED_ORGANISMES = [
    {"raison_sociale": "Lexia Legal AI", "secteur": "Legaltech", "adresse": "Tunis", "statut": "EN_ATTENTE_VERIFICATION",
     "site_web": "https://lexia-legal.example.com", "justificatif": "RNE 1700001D",
     "description": "Assistants d'IA générative pour les cabinets d'avocats et les équipes conformité.",
     "representant": {"email": "rh@lexia-legal.example.com", "prenom": "Nour", "nom": "Jaziri", "fonction": "RH"},
     "offres": {101: "BROUILLON", 102: "PUBLIEE"}},
    {"raison_sociale": "Vision Industrie", "secteur": "Vision par ordinateur", "adresse": "Sousse", "statut": "VERIFIE",
     "site_web": "https://vision-industrie.example.com", "justificatif": "RNE 1700002E",
     "description": "Inspection visuelle pour l'industrie et outils d'imagerie pour les cliniques.",
     "representant": {"email": "rh@vision-industrie.example.com", "prenom": "Hatem", "nom": "Sassi", "fonction": "RH"},
     "offres": {103: "PUBLIEE", 104: "PUBLIEE"}},
    {"raison_sociale": "Nord Data", "secteur": "Données et analytique", "adresse": "Tunis", "statut": "VERIFIE",
     "site_web": "https://nord-data.example.com", "justificatif": "RNE 1700003F",
     "description": "Plateformes de données, entrepôts et reporting pour la distribution, le paiement et les télécoms.",
     "representant": {"email": "rh@nord-data.example.com", "prenom": "Ines", "nom": "Khelifi", "fonction": "RH"},
     "offres": {105: "PUBLIEE", 106: "PUBLIEE", 110: "PUBLIEE"}},
    {"raison_sociale": "WebCraft Studio", "secteur": "Développement web", "adresse": "Tunis", "statut": "VERIFIE",
     "site_web": "https://webcraft.example.com", "justificatif": "RNE 1700004G",
     "description": "Sites de commerce en ligne et applications web métier.",
     "representant": {"email": "rh@webcraft.example.com", "prenom": "Youssef", "nom": "Mabrouk", "fonction": "RH"},
     "offres": {107: "PUBLIEE", 108: "PUBLIEE"}},
    {"raison_sociale": "AgriSense", "secteur": "Systèmes embarqués et IoT", "adresse": "Sfax", "statut": "VERIFIE",
     "site_web": "https://agrisense.example.com", "justificatif": "RNE 1700005H",
     "description": "Capteurs connectés pour l'irrigation et le suivi des exploitations.",
     "representant": {"email": "rh@agrisense.example.com", "prenom": "Salma", "nom": "Trabelsi", "fonction": "RH"},
     "offres": {109: "PUBLIEE"}},
    {"raison_sociale": "SecureOps Cloud", "secteur": "Sécurité et cloud", "adresse": "Tunis", "statut": "VERIFIE",
     "site_web": "https://secureops.example.com", "justificatif": "RNE 1700006I",
     "description": "DevSecOps, plateformes cloud et mise en production de modèles d'apprentissage automatique.",
     "representant": {"email": "rh@secureops.example.com", "prenom": "Karim", "nom": "Zouari", "fonction": "RH"},
     "offres": {111: "PUBLIEE", 112: "PUBLIEE"}},
]
EXTENDED_STUDENT_PASSWORD = "Etudiant123!"


def _registry(data_dir: Path) -> dict:
    return yaml.safe_load((data_dir / "sets" / "registry.yaml").read_text(encoding="utf-8"))


def datasets(data_dir: Path | None = None) -> list[str]:
    return list(_registry(data_dir or get_settings().seed_data_dir))


def dataset_paths(dataset: str = DEFAULT_DATASET, data_dir: Path | None = None) -> dict[str, Path | None]:
    """offers / cvs / candidates paths of a dataset. The registry paths are relative to
    ai_module/ and start with data/, which is the seed data dir (/seed in Docker)."""
    data_dir = data_dir or get_settings().seed_data_dir
    reg = _registry(data_dir)
    if dataset not in reg:
        raise ValueError(f"unknown dataset {dataset!r}; known: {', '.join(reg)}")
    d = reg[dataset]
    rel = lambda p: data_dir / Path(p).relative_to("data") if p else None  # noqa: E731
    return {"offers": rel(d["offers"]), "cvs": rel(d["cvs"]), "candidates": rel(d.get("candidates"))}


def load_offers(data_dir: Path, dataset: str = DEFAULT_DATASET) -> list[dict]:
    return json.loads(dataset_paths(dataset, data_dir)["offers"].read_text(encoding="utf-8"))


def demo_cv_path(filename: str, dataset: str = DEFAULT_DATASET) -> Path:
    return dataset_paths(dataset)["cvs"] / filename


def _level(degree: str) -> str:
    d = degree.lower()
    return "Bac+5" if any(w in d for w in ("engineer", "ingénieur", "master")) else "Bac+3"


def profile(dataset: str = DEFAULT_DATASET, data_dir: Path | None = None) -> tuple[list[dict], list[dict]]:
    """(organisations, students) seeded for a dataset."""
    if dataset == DEFAULT_DATASET:
        return ORGANISMES, STUDENTS
    if dataset != "extended-v1":
        raise ValueError(f"no seed profile for dataset {dataset!r}")
    path = dataset_paths(dataset, data_dir)["candidates"]
    students = []
    for c in yaml.safe_load(path.read_text(encoding="utf-8"))["candidates"]:
        first, _, last = c["name"].partition(" ")
        edu = c["education"][0]
        students.append({"email": c["contact"]["email"], "password": EXTENDED_STUDENT_PASSWORD, "prenom": first,
                         "nom": last, "etablissement": edu["institution"], "niveau": _level(edu.get("degree", "")),
                         "filiere": edu.get("degree"), "ville": c["contact"]["city"], "cv": c["file"]})
    return EXTENDED_ORGANISMES, students


def _get_or_create(db: Session, model, attr: str, value: str):
    row = db.scalar(select(model).where(getattr(model, attr) == value))
    if row is None:
        row = model(**{attr: value})
        db.add(row)
        db.flush()
    return row


def get_or_create_competence(db: Session, libelle: str) -> Competence:
    return _get_or_create(db, Competence, "libelle", libelle)


def _user(email: str, password: str, role: str) -> Utilisateur:
    return Utilisateur(email=email, mot_de_passe_hash=hash_password(password), role=role, statut=StatutCompte.ACTIF,
                       date_consentement=datetime.now(timezone.utc))


def seed_entretien_passe(db: Session, dataset: str = DEFAULT_DATASET) -> int:
    """The application of ENTRETIEN_PASSE with its confirmed interview of yesterday (no AI call: the score is
    computed by ``scorer_seed`` or by « Recalculer »). Returns the application id."""
    d = ENTRETIEN_PASSE
    et = db.scalar(select(Etudiant).join(Utilisateur).where(Utilisateur.email == d["etudiant"]))
    offre = db.get(OffreStage, d["offre"])
    rel = f"cv/{et.id}/seed_{d['cv']}"
    dest = get_settings().upload_dir / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(demo_cv_path(d["cv"], dataset), dest)
    cv = et.importerCV(rel, d["cv"])
    t = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    c = et.deposerCandidature(offre, cv, d["lettre"])
    c.date_depot = c.date_maj = t - timedelta(days=6)
    c.preselectionner()
    hier = (t - timedelta(days=1)).replace(hour=9)  # 10:00 and 14:00 in Tunis (UTC+1)
    slots = [hier, hier + timedelta(hours=4)]
    c.entretiens.append(Entretien(date_heure=slots[0], creneaux=[x.isoformat() for x in slots], lieu=d["lieu"],
                                  statut=StatutEntretien.CONFIRME, date_creation=t - timedelta(days=4)))
    db.add(c)
    db.flush()
    return c.id


def scorer_seed(db: Session) -> None:
    """Best effort, after the seed: the matching score of the seeded applications (AI module up and the inputs
    in its cache). Without it the score stays empty and the organisme can recompute it later."""
    from app import ai_service
    from app.models import Candidature
    for c in db.scalars(select(Candidature)):
        if c.score is None:
            try:
                ai_service.score_candidature(db, c)
                db.commit()
            except Exception:  # noqa: BLE001 - the demo starts even if the AI module is not ready
                db.rollback()


def seed(db: Session, dataset: str = DEFAULT_DATASET, scenario: bool = True) -> bool:
    """Insert the demo data of ``dataset``. Returns False if the database already has users.
    ``scenario``: also the demo-v1 application with a past interview (ENTRETIEN_PASSE)."""
    if db.scalar(select(func.count()).select_from(Utilisateur)):
        return False
    data_dir = get_settings().seed_data_dir
    offers = {o["id"]: o for o in load_offers(data_dir, dataset)}
    organismes, students = profile(dataset, data_dir)

    # referentials (CU31): the AI module's 60 skills, domains, cities; global matching policy
    skills_file = data_dir / "skills.json"
    if skills_file.exists():
        for sk in json.loads(skills_file.read_text(encoding="utf-8")):
            get_or_create_competence(db, sk["label"])
    for d in DOMAINES:
        _get_or_create(db, Domaine, "libelle", d)
    for v in VILLES:
        _get_or_create(db, Ville, "nom", v)
    for critere, poids in POIDS_MODULE_IA.items():
        db.add(CritereMatching(critere=critere, poids=poids, niveau_requis=0.0))

    admin = _user(ADMIN["email"], ADMIN["password"], "administrateur")
    admin.administrateur = Administrateur(niveau_acces=1)
    db.add(admin)
    db.flush()

    now = datetime.now(timezone.utc)
    for o_def in organismes:
        org = Organisme(raison_sociale=o_def["raison_sociale"], secteur=o_def["secteur"], adresse=o_def["adresse"],
                        description=o_def["description"], site_web=o_def["site_web"], justificatif=o_def["justificatif"],
                        statut=o_def["statut"])
        if o_def["statut"] == StatutOrganisme.VERIFIE:
            org.date_verification, org.verifie_par = now, admin.administrateur
        r = o_def["representant"]
        user = _user(r["email"], ORG_PASSWORD, "representant")
        user.representant = RepresentantOrganisme(organisme=org, prenom=r["prenom"], nom=r["nom"], fonction=r["fonction"])
        db.add(user)
        db.flush()
        for offer_id, statut in o_def["offres"].items():
            o = offers[offer_id]
            domaine, paie = OFFRES_EXTRA.get(offer_id, (None, None))
            offre = OffreStage(id=o["id"], organisme=org, titre=o["title"], description=o["description"],
                               duree=o["duration_months"], ville=_get_or_create(db, Ville, "nom", o["city"]),
                               domaine=_get_or_create(db, Domaine, "libelle", domaine) if domaine else None,
                               remuneration=paie, statut=statut, date_limite=DATE_LIMITE,
                               date_publication=now if statut == "PUBLIEE" else None)
            db.add(offre)
            db.flush()
            for i, label in enumerate(o["required_skills"]):
                db.add(OffreCompetence(offre_id=offre.id, competence_id=get_or_create_competence(db, label).id, ordre=i))

    for st in students:
        user = _user(st["email"], st["password"], "etudiant")
        et = Etudiant(prenom=st["prenom"], nom=st["nom"], etablissement=st.get("etablissement"),
                      filiere=st.get("filiere"), niveau=st.get("niveau"), ville=st.get("ville"))
        user.etudiant = et
        pref = st.get("preference")
        if pref:
            et.preference = PreferenceEtudiant(
                mode_stage=pref["mode_stage"], duree_souhaitee=pref["duree_souhaitee"],
                date_debut_dispo=pref["date_debut_dispo"], date_fin_dispo=pref["date_fin_dispo"],
                domaine=_get_or_create(db, Domaine, "libelle", pref["domaine"]),
                ville=_get_or_create(db, Ville, "nom", pref["ville"]))
        db.add(user)
    db.flush()

    # offers were inserted with explicit ids: move the PostgreSQL sequence past them
    if db.bind.dialect.name == "postgresql":
        db.execute(text("SELECT setval(pg_get_serial_sequence('offre_stage', 'id'), "
                        "(SELECT MAX(id) FROM offre_stage))"))
    if scenario and dataset == DEFAULT_DATASET:
        seed_entretien_passe(db, dataset)
    db.commit()
    return True


def reset(db: Session) -> None:
    """Delete every row (schema is kept; managed by Alembic). Ids restart at 1 on PostgreSQL."""
    if db.bind.dialect.name == "postgresql":
        names = ", ".join(t.name for t in Base.metadata.sorted_tables)
        db.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
    else:
        for table in reversed(Base.metadata.sorted_tables):
            db.execute(table.delete())
    db.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true", help="delete all rows first")
    parser.add_argument("--dataset", default=DEFAULT_DATASET, choices=datasets(),
                        help=f"AI module dataset to seed (default {DEFAULT_DATASET})")
    args = parser.parse_args()
    with SessionLocal() as db:
        if args.reset:
            reset(db)
            print("all rows deleted")
        if seed(db, args.dataset):
            print(f"seeded {args.dataset}")
            scorer_seed(db)
        else:
            print("database already has users: nothing done (use --reset)")
    engine.dispose()


if __name__ == "__main__":
    main()
