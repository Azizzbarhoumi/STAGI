"""--dataset of the seed: demo-v1 by default, extended-v1 from ai_module/data/sets/extended-v1."""
from sqlalchemy import func, select

from app.ai_payload import offer_payload
from app.config import get_settings
from app.db import Base, SessionLocal, engine
from app.models import Entreprise, Etudiant, OffreStage
from app.seed import DEFAULT_DATASET, dataset_paths, datasets, demo_cv_path, load_offers, profile, seed

PAYLOAD_KEYS = ("id", "title", "description", "duration_months", "city", "required_skills")


def test_default_dataset_is_demo_v1():
    assert DEFAULT_DATASET == "demo-v1"
    data_dir = get_settings().seed_data_dir
    assert dataset_paths()["offers"] == data_dir / "offers.json"
    assert dataset_paths()["cvs"] == data_dir / "cvs"
    assert {"demo-v1", "extended-v1"} <= set(datasets())


def test_extended_dataset_seed():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        assert seed(db, "extended-v1") is True
        expected = [{k: o[k] for k in PAYLOAD_KEYS} for o in load_offers(get_settings().seed_data_dir, "extended-v1")]
        offres = db.scalars(select(OffreStage).order_by(OffreStage.id)).all()
        # the fields the AI module embeds and explains must be the dataset's, in the same order
        assert [offer_payload(o) for o in offres] == expected
        assert [o.id for o in offres] == list(range(101, 113))
        assert db.get(OffreStage, 101).statut == "brouillon"
        assert db.get(OffreStage, 101).entreprise.statut == "en_attente"
        assert sorted(e.statut for e in db.scalars(select(Entreprise))).count("en_attente") == 1
        assert db.scalar(select(func.count()).select_from(Etudiant)) == 10
    _, students = profile("extended-v1")
    for s in students:
        assert demo_cv_path(s["cv"], "extended-v1").is_file()
    Base.metadata.drop_all(engine)
