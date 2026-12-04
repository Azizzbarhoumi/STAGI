"""The seeded offers must be byte-identical to the AI module's offers.json (replay cache)."""
import json

from sqlalchemy import func, select

from app.ai_payload import offer_payload
from app.config import get_settings
from app.models import Entreprise, Etudiant, OffreStage, Utilisateur
from app.seed import STUDENTS, demo_cv_path, load_offers, seed


def test_offers_match_offers_json_exactly(db):
    expected = load_offers(get_settings().seed_data_dir)
    offres = db.scalars(select(OffreStage).order_by(OffreStage.id)).all()
    got = [offer_payload(o) for o in offres]
    assert json.dumps(got, ensure_ascii=False) == json.dumps(expected, ensure_ascii=False)


def test_accounts_and_statuses(db):
    assert db.scalar(select(func.count()).select_from(Utilisateur).where(Utilisateur.role == "admin")) == 1
    statuts = sorted(e.statut for e in db.scalars(select(Entreprise)))
    assert statuts == ["en_attente", "validee", "validee"]
    assert db.scalar(select(func.count()).select_from(Etudiant)) == 3
    assert db.get(OffreStage, 1).statut == "brouillon"
    assert db.get(OffreStage, 1).entreprise.statut == "en_attente"


def test_demo_pdfs_exist():
    for s in STUDENTS:
        assert demo_cv_path(s["cv"]).is_file()


def test_seed_is_idempotent(db):
    assert seed(db) is False
