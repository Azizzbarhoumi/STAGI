"""Demo seed data, for one dataset of the AI module (``ai_module/data/sets/registry.yaml``).

demo-v1 (default): the 8 offers of ``ai_module/data/offers.json`` with the same ids, titles,
descriptions, durations, cities and required skills in the same order (the AI replay cache only
answers inputs it has recorded), and 3 student accounts matching the 3 CV PDFs of
``ai_module/data/cvs/``.
extended-v1: the 12 offers of ``data/sets/extended-v1/offers.json`` (ids 101-112) owned by six
fictional companies, and one student account per candidate of ``candidates.yaml``.
The PDFs are uploaded during the demo, they are not stored by the seed.

Run: ``python -m app.seed`` (does nothing if users exist), ``python -m app.seed --reset``,
``python -m app.seed --reset --dataset extended-v1``.
"""
from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path

import yaml
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import Base, SessionLocal, engine
from app.models import (
    Competence, Entreprise, Etudiant, OffreCompetence, OffreStage, Utilisateur,
)
from app.security import hash_password

ADMIN = {"email": "admin@stagi.example.com", "password": "Admin123!"}

# (company, offers it owns). Atlas AI Labs is pending: the admin validates it during the demo,
# then it publishes offer 1, "Commercial AI agent (RAG)", which is seeded as a draft.
COMPANIES = [
    {"email": "rh@atlas-ai.example.com", "password": "Entreprise123!", "nom": "Atlas AI Labs",
     "secteur": "Artificial intelligence", "ville": "Tunis", "statut": "en_attente",
     "description": "Start-up building conversational assistants for retail and customer support.",
     "site_web": "https://atlas-ai.example.com", "offres": {1: "brouillon", 6: "publiee"}},
    {"email": "rh@carthage-data.example.com", "password": "Entreprise123!", "nom": "Carthage Data",
     "secteur": "Data and analytics", "ville": "Tunis", "statut": "validee",
     "description": "Data engineering and business intelligence for industry and retail.",
     "site_web": "https://carthage-data.example.com", "offres": {3: "publiee", 7: "publiee", 8: "publiee"}},
    {"email": "rh@medina-tech.example.com", "password": "Entreprise123!", "nom": "Medina Tech",
     "secteur": "Software and embedded systems", "ville": "Sfax", "statut": "validee",
     "description": "Software, computer vision and connected devices.",
     "site_web": "https://medina-tech.example.com", "offres": {2: "publiee", 4: "publiee", 5: "publiee"}},
]

STUDENTS = [
    {"email": "sami.bensalah@example.com", "password": "Etudiant123!", "prenom": "Sami", "nom": "Ben Salah",
     "universite": "ENSIT", "niveau_etude": "bac+5", "ville": "Tunis", "cv": "sami_ben_salah.pdf"},
    {"email": "yasmine.trabelsi@example.com", "password": "Etudiant123!", "prenom": "Yasmine", "nom": "Trabelsi",
     "universite": "ENIS", "niveau_etude": "bac+5", "ville": "Sfax", "cv": "yasmine_trabelsi.pdf"},
    {"email": "karim.mansour@example.com", "password": "Etudiant123!", "prenom": "Karim", "nom": "Mansour",
     "universite": "ISET Rades", "niveau_etude": "bac+3", "ville": "Tunis", "cv": "karim_mansour.pdf"},
]

DATE_LIMITE = date(2027, 3, 31)
DEFAULT_DATASET = "demo-v1"

# extended-v1: six fictional companies own the 12 offers. Lexia Legal AI is pending, like Atlas
# AI Labs in demo-v1: the admin validates it, then it publishes offer 101 (seeded as a draft),
# the offer of the `demo:` block of candidates.yaml.
EXTENDED_COMPANIES = [
    {"email": "rh@lexia-legal.example.com", "password": "Entreprise123!", "nom": "Lexia Legal AI",
     "secteur": "Legal technology", "ville": "Tunis", "statut": "en_attente",
     "description": "Generative AI assistants for law firms and compliance teams.",
     "site_web": "https://lexia-legal.example.com", "offres": {101: "brouillon", 102: "publiee"}},
    {"email": "rh@vision-industrie.example.com", "password": "Entreprise123!", "nom": "Vision Industrie",
     "secteur": "Computer vision", "ville": "Sousse", "statut": "validee",
     "description": "Visual inspection for factories and imaging tools for clinics.",
     "site_web": "https://vision-industrie.example.com", "offres": {103: "publiee", 104: "publiee"}},
    {"email": "rh@nord-data.example.com", "password": "Entreprise123!", "nom": "Nord Data",
     "secteur": "Data and analytics", "ville": "Tunis", "statut": "validee",
     "description": "Data platforms, warehouses and reporting for retail, payments and telecom.",
     "site_web": "https://nord-data.example.com", "offres": {105: "publiee", 106: "publiee", 110: "publiee"}},
    {"email": "rh@webcraft.example.com", "password": "Entreprise123!", "nom": "WebCraft Studio",
     "secteur": "Web development", "ville": "Tunis", "statut": "validee",
     "description": "E-commerce sites and business web applications.",
     "site_web": "https://webcraft.example.com", "offres": {107: "publiee", 108: "publiee"}},
    {"email": "rh@agrisense.example.com", "password": "Entreprise123!", "nom": "AgriSense",
     "secteur": "Embedded systems and IoT", "ville": "Sfax", "statut": "validee",
     "description": "Connected sensors for irrigation and farm monitoring.",
     "site_web": "https://agrisense.example.com", "offres": {109: "publiee"}},
    {"email": "rh@secureops.example.com", "password": "Entreprise123!", "nom": "SecureOps Cloud",
     "secteur": "Security and cloud", "ville": "Tunis", "statut": "validee",
     "description": "DevSecOps, cloud platforms and machine learning operations.",
     "site_web": "https://secureops.example.com", "offres": {111: "publiee", 112: "publiee"}},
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
    return "bac+5" if any(w in d for w in ("engineer", "ingénieur", "master")) else "bac+3"


def profile(dataset: str = DEFAULT_DATASET, data_dir: Path | None = None) -> tuple[list[dict], list[dict]]:
    """(companies, students) seeded for a dataset."""
    if dataset == DEFAULT_DATASET:
        return COMPANIES, STUDENTS
    if dataset != "extended-v1":
        raise ValueError(f"no seed profile for dataset {dataset!r}")
    path = dataset_paths(dataset, data_dir)["candidates"]
    students = []
    for c in yaml.safe_load(path.read_text(encoding="utf-8"))["candidates"]:
        first, _, last = c["name"].partition(" ")
        edu = c["education"][0]
        students.append({"email": c["contact"]["email"], "password": EXTENDED_STUDENT_PASSWORD, "prenom": first,
                         "nom": last, "universite": edu["institution"], "niveau_etude": _level(edu.get("degree", "")),
                         "ville": c["contact"]["city"], "cv": c["file"]})
    return EXTENDED_COMPANIES, students


def get_or_create_competence(db: Session, libelle: str) -> Competence:
    comp = db.scalar(select(Competence).where(Competence.libelle == libelle))
    if comp is None:
        comp = Competence(libelle=libelle)
        db.add(comp)
        db.flush()
    return comp


def seed(db: Session, dataset: str = DEFAULT_DATASET) -> bool:
    """Insert the demo data of ``dataset``. Returns False if the database already has users."""
    if db.scalar(select(func.count()).select_from(Utilisateur)):
        return False
    data_dir = get_settings().seed_data_dir
    offers = {o["id"]: o for o in load_offers(data_dir, dataset)}
    companies, students = profile(dataset, data_dir)

    # skills catalogue: the AI module's 60 skills (for the future offer form)
    skills_file = data_dir / "skills.json"
    if skills_file.exists():
        for s in json.loads(skills_file.read_text(encoding="utf-8")):
            get_or_create_competence(db, s["label"])

    db.add(Utilisateur(email=ADMIN["email"], mot_de_passe_hash=hash_password(ADMIN["password"]), role="admin"))

    now = datetime.now(timezone.utc)
    for c in companies:
        user = Utilisateur(email=c["email"], mot_de_passe_hash=hash_password(c["password"]), role="entreprise")
        ent = Entreprise(utilisateur=user, nom=c["nom"], secteur=c["secteur"], ville=c["ville"],
                         description=c["description"], site_web=c["site_web"], statut=c["statut"],
                         date_validation=now if c["statut"] == "validee" else None)
        db.add(ent)
        db.flush()
        for offer_id, statut in c["offres"].items():
            o = offers[offer_id]
            offre = OffreStage(id=o["id"], entreprise_id=ent.id, titre=o["title"], description=o["description"],
                               duree=o["duration_months"], ville=o["city"], statut=statut,
                               date_limite=DATE_LIMITE, date_publication=now if statut == "publiee" else None)
            db.add(offre)
            db.flush()
            for i, label in enumerate(o["required_skills"]):
                db.add(OffreCompetence(offre_id=offre.id, competence_id=get_or_create_competence(db, label).id, ordre=i))

    for s in students:
        user = Utilisateur(email=s["email"], mot_de_passe_hash=hash_password(s["password"]), role="etudiant")
        db.add(Etudiant(utilisateur=user, prenom=s["prenom"], nom=s["nom"], universite=s["universite"],
                        niveau_etude=s["niveau_etude"], ville=s["ville"]))
    db.flush()

    # offers were inserted with explicit ids: move the PostgreSQL sequence past them
    if db.bind.dialect.name == "postgresql":
        db.execute(text("SELECT setval(pg_get_serial_sequence('offre_stage', 'id'), "
                        "(SELECT MAX(id) FROM offre_stage))"))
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
        print(f"seeded {args.dataset}" if seed(db, args.dataset)
              else "database already has users: nothing done (use --reset)")
    engine.dispose()


if __name__ == "__main__":
    main()
