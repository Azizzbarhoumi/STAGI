"""Offline tests: SQLite database, fake AI module (no network)."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="stagi-tests-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TMP / 'test.db').as_posix()}"
os.environ["UPLOAD_DIR"] = str(_TMP / "uploads")
os.environ["JWT_SECRET"] = "test-secret-key-for-the-offline-test-suite"
os.environ["BCRYPT_ROUNDS"] = "4"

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


@pytest.fixture
def db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        seed(session)
        yield session


from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.seed import ADMIN, COMPANIES, STUDENTS, demo_cv_path  # noqa: E402

PASSWORDS = {ADMIN["email"]: ADMIN["password"], **{c["email"]: c["password"] for c in COMPANIES},
             **{s["email"]: s["password"] for s in STUDENTS}}
SAMI, YASMINE, KARIM = (s["email"] for s in STUDENTS)
ATLAS, CARTHAGE, MEDINA = (c["email"] for c in COMPANIES)


@pytest.fixture
def client(db):
    return TestClient(app)


@pytest.fixture
def auth(client):
    """auth(email) -> Authorization header of that demo account."""
    def _auth(email: str) -> dict:
        r = client.post("/auth/login", json={"email": email, "password": PASSWORDS[email]})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['access_token']}"}
    return _auth


def upload_cv(client, headers, filename="sami_ben_salah.pdf"):
    path = demo_cv_path(filename)
    return client.post("/etudiant/cv", headers=headers, files={"file": (filename, path.read_bytes(), "application/pdf")})
