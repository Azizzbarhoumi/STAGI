"""The seed: demo-v1 by default, extended-v1 from the AI module's dataset; AI payloads equal the cached inputs."""
from sqlalchemy import func, select

from app.ai_payload import offer_payload
from app.config import get_settings
from app.db import Base, SessionLocal, engine
from app.models import CritereMatching, Etudiant, OffreStage, Organisme, Utilisateur
from app.seed import DEFAULT_DATASET, dataset_paths, datasets, demo_cv_path, load_offers, profile, seed

PAYLOAD_KEYS = ("id", "title", "description", "duration_months", "city", "required_skills")


def test_default_dataset_is_demo_v1():
    assert DEFAULT_DATASET == "demo-v1"
    data_dir = get_settings().seed_data_dir
    assert dataset_paths()["offers"] == data_dir / "offers.json"
    assert {"demo-v1", "extended-v1"} <= set(datasets())


def test_demo_seed(db):
    expected = [{k: o[k] for k in PAYLOAD_KEYS} for o in load_offers(get_settings().seed_data_dir)]
    offres = db.scalars(select(OffreStage).order_by(OffreStage.id)).all()
    # replay needs byte-identical inputs: the fields the AI module embeds, in the dataset's order
    assert [offer_payload(o) for o in offres] == expected
    assert db.get(OffreStage, 1).statut == "BROUILLON" and db.get(OffreStage, 6).statut == "PUBLIEE"
    assert {o.raison_sociale: o.statut for o in db.scalars(select(Organisme))} == {
        "Atlas AI Labs": "EN_ATTENTE_VERIFICATION", "Carthage Data": "VERIFIE", "Medina Tech": "VERIFIE"}
    assert db.scalar(select(func.count()).select_from(Etudiant)) == 3
    assert all(u.statut == "ACTIF" and u.date_consentement for u in db.scalars(select(Utilisateur)))
    assert {c.critere: c.poids for c in db.scalars(select(CritereMatching))} == {"SEMANTIQUE": 0.6, "COMPETENCES": 0.4}
    assert seed(db) is False  # idempotent


def test_extended_dataset_seed():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        assert seed(db, "extended-v1") is True
        expected = [{k: o[k] for k in PAYLOAD_KEYS} for o in load_offers(get_settings().seed_data_dir, "extended-v1")]
        offres = db.scalars(select(OffreStage).order_by(OffreStage.id)).all()
        assert [offer_payload(o) for o in offres] == expected
        assert [o.id for o in offres] == list(range(101, 113))
        assert db.get(OffreStage, 101).statut == "BROUILLON"
        assert db.get(OffreStage, 101).organisme.statut == "EN_ATTENTE_VERIFICATION"
        assert db.scalar(select(func.count()).select_from(Etudiant)) == 10
    _, students = profile("extended-v1")
    for s in students:
        assert demo_cv_path(s["cv"], "extended-v1").is_file()
    Base.metadata.drop_all(engine)
