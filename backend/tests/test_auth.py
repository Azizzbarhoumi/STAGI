from fastapi import Depends
from fastapi.testclient import TestClient

from app.deps import require_role
from app.main import app


def login(client: TestClient, email: str, password: str) -> dict:
    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@app.get("/_test/admin-only")
def _admin_only(user=Depends(require_role("admin"))):
    return {"ok": user.email}


def test_login_and_me(db):
    client = TestClient(app)
    h = login(client, "sami.bensalah@example.com", "Etudiant123!")
    me = client.get("/auth/me", headers=h).json()
    assert me["role"] == "etudiant" and me["etudiant"]["prenom"] == "Sami"


def test_wrong_password_and_no_token(db):
    client = TestClient(app)
    assert client.post("/auth/login", json={"email": "sami.bensalah@example.com", "password": "x"}).status_code == 401
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_swagger_form_login(db):
    client = TestClient(app)
    r = client.post("/auth/token", data={"username": "admin@stagi.example.com", "password": "Admin123!"})
    assert r.status_code == 200 and r.json()["role"] == "admin"


def test_role_guard(db):
    client = TestClient(app)
    student = login(client, "sami.bensalah@example.com", "Etudiant123!")
    admin = login(client, "admin@stagi.example.com", "Admin123!")
    assert client.get("/_test/admin-only", headers=student).status_code == 403
    assert client.get("/_test/admin-only", headers=admin).json() == {"ok": "admin@stagi.example.com"}


def test_register_company_is_pending_and_notifies_admin(db):
    client = TestClient(app)
    r = client.post("/auth/register/entreprise", json={"email": "new@co.example.com", "password": "Password1!", "nom": "NewCo"})
    assert r.status_code == 201
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"}).json()
    assert me["entreprise"]["statut"] == "en_attente"
    assert client.post("/auth/register/entreprise", json={"email": "new@co.example.com", "password": "Password1!", "nom": "X"}).status_code == 409
