"""Offline tests: SQLite database, fake AI module (no network), console email provider."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="pfe-connect-tests-"))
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
        seed(session)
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
