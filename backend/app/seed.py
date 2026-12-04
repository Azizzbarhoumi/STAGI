"""Demo seed data.

The 8 offers come from ``ai_module/data/offers.json`` with the same ids, titles, descriptions,
durations, cities and required skills in the same order: the AI replay cache only answers
inputs it has recorded. The 3 student accounts match the 3 CV PDFs of ``ai_module/data/cvs/``
(the PDFs are uploaded during the demo, they are not stored by the seed).

Run: ``python -m app.seed`` (does nothing if users exist) or ``python -m app.seed --reset``.
"""
from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path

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


def load_offers(data_dir: Path) -> list[dict]:
    return json.loads((data_dir / "offers.json").read_text(encoding="utf-8"))


def demo_cv_path(filename: str) -> Path:
    return get_settings().seed_data_dir / "cvs" / filename


def get_or_create_competence(db: Session, libelle: str) -> Competence:
    comp = db.scalar(select(Competence).where(Competence.libelle == libelle))
    if comp is None:
        comp = Competence(libelle=libelle)
        db.add(comp)
        db.flush()
    return comp


def seed(db: Session) -> bool:
    """Insert the demo data. Returns False if the database already has users."""
    if db.scalar(select(func.count()).select_from(Utilisateur)):
        return False
    data_dir = get_settings().seed_data_dir
    offers = {o["id"]: o for o in load_offers(data_dir)}

    # skills catalogue: the AI module's 60 skills (for the future offer form)
    skills_file = data_dir / "skills.json"
    if skills_file.exists():
        for s in json.loads(skills_file.read_text(encoding="utf-8")):
            get_or_create_competence(db, s["label"])

    db.add(Utilisateur(email=ADMIN["email"], mot_de_passe_hash=hash_password(ADMIN["password"]), role="admin"))

    now = datetime.now(timezone.utc)
    for c in COMPANIES:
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

    for s in STUDENTS:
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
    args = parser.parse_args()
    with SessionLocal() as db:
        if args.reset:
            reset(db)
            print("all rows deleted")
        print("seeded" if seed(db) else "database already has users: nothing done (use --reset)")
    engine.dispose()


if __name__ == "__main__":
    main()
