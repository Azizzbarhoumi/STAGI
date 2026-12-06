"""Offline tests: SQLite database, fake AI module (no network), console email provider."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="stagi-tests-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TMP / 'test.db').as_posix()}"
os.environ["UPLOAD_DIR"] = str(_TMP / "uploads")
os.environ["JWT_SECRET"] = "test-secret-key-for-the-offline-test-suite"
os.environ["BCRYPT_ROUNDS"] = "4"
os.environ["RECALCUL_ARRIERE_PLAN"] = "false"  # the background job is tested on its own

import pytest  # noqa: E402

from app import models  # noqa: E402,F401
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.seed import seed  # noqa: E402


@pytest.fixture(autouse=True)
def fake_ai():
    """Every test talks to a fake AI module (no network)."""
    import httpx

    from app import ai_client
    from tests.fake_ai import FakeAI
    fake = FakeAI()
    ai_client.transport = httpx.MockTransport(fake.handler)
    yield fake
    ai_client.transport = None


@pytest.fixture(autouse=True)
def emails():
    """The console email provider of the app, emptied for each test: emails.envoyes lists what was sent."""
    from app import notify
    p = notify.PrestataireConsole()
    old, notify.prestataire = notify.prestataire, p
    yield p
    notify.prestataire = old


@pytest.fixture
def db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        seed(session, scenario=False)  # test_seed checks the demo scenario on its own
        yield session


from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.seed import ADMIN, ORG_PASSWORD, ORGANISMES, STUDENTS, demo_cv_path  # noqa: E402

PASSWORDS = {ADMIN["email"]: ADMIN["password"], **{o["representant"]["email"]: ORG_PASSWORD for o in ORGANISMES},
             **{s["email"]: s["password"] for s in STUDENTS}}
SAMI, YASMINE, KARIM = (s["email"] for s in STUDENTS)
ATLAS, CARTHAGE, MEDINA = (o["representant"]["email"] for o in ORGANISMES)
ADMIN_EMAIL = ADMIN["email"]
# offers of the seed: 1 and 6 belong to Atlas (pending), 3/7/8 to Carthage Data, 2/4/5 to Medina Tech
OFFRE_CARTHAGE = 7


@pytest.fixture
def client(db):
    return TestClient(app)


@pytest.fixture
def auth(client):
    """auth(email) -> Authorization header of that demo account."""
    def _auth(email: str, password: str | None = None) -> dict:
        r = client.post("/auth/login", json={"email": email, "password": password or PASSWORDS[email]})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['access_token']}"}
    return _auth


def upload_cv(client, headers, filename="sami_ben_salah.pdf"):
    path = demo_cv_path(filename)
    return client.post("/etudiant/cvs", headers=headers, files={"file": (filename, path.read_bytes(), "application/pdf")})


def apply(client, headers, offre_id=OFFRE_CARTHAGE, lettre="Lettre de motivation", cv_id=None):
    body = {"offre_id": offre_id, "lettre_motivation": lettre}
    if cv_id:
        body["cv_id"] = cv_id
    return client.post("/etudiant/candidatures", headers=headers, json=body)


def admin_verifie_atlas(client, auth):
    h = auth(ADMIN_EMAIL)
    org_id = next(o["id"] for o in client.get("/admin/organismes", headers=h).json()
                  if o["raison_sociale"] == "Atlas AI Labs")
    r = client.post(f"/admin/organismes/{org_id}/valider", headers=h)
    assert r.status_code == 200, r.text
    return org_id


# --- CU24 / CU40 interviews ------------------------------------------------------------------------------------
def creneaux(n: int = 2, jours: int = 5) -> list[str]:
    """n future slots, two hours apart, ``jours`` days from now (ISO 8601, UTC)."""
    from datetime import datetime, timedelta, timezone
    base = (datetime.now(timezone.utc) + timedelta(days=jours)).replace(minute=0, second=0, microsecond=0)
    return [(base + timedelta(hours=2 * i)).isoformat() for i in range(n)]


def planifier(client, org, cand_id: int, n: int = 2, **extra):
    """CU24: the organisme proposes n slots (Tunis by default)."""
    body = {"creneaux": creneaux(n), "lieu": "Tunis", **extra}
    return client.post(f"/organisme/candidatures/{cand_id}/entretiens", headers=org, json=body)


def rendre_passe(ent_id: int) -> None:
    """Moves an interview and its slots one week back, as if the chosen slot had passed."""
    from datetime import datetime, timedelta
    from app.models import Entretien
    with SessionLocal() as s:
        e = s.get(Entretien, ent_id)
        e.date_heure = e.date_heure - timedelta(days=7)
        e.creneaux = [(datetime.fromisoformat(x) - timedelta(days=7)).isoformat() for x in (e.creneaux or [])]
        s.commit()


def entretien_termine(client, auth_org, auth_etudiant, cand_id: int) -> dict:
    """PRESELECTIONNEE application -> slots proposed (CU24), first slot chosen (CU40), the date passes,
    interview marked as finished (CU24). Returns the interview."""
    e = planifier(client, auth_org, cand_id).json()
    client.post(f"/etudiant/entretiens/{e['id']}/choisir", headers=auth_etudiant, json={"creneau": e["creneaux"][0]})
    rendre_passe(e["id"])
    r = client.post(f"/organisme/entretiens/{e['id']}/terminer", headers=auth_org)
    assert r.status_code == 200 and r.json()["statut"] == "TERMINE", r.text
    return r.json()
