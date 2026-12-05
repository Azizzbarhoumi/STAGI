"""CU02: each login refusal has a stable code the front end translates; the answer gives the role."""
from __future__ import annotations

from tests.conftest import ADMIN_EMAIL, KARIM, SAMI


def _code(r):
    return r.json()["detail"]["code"]


def test_identifiants_invalides(client):
    r = client.post("/auth/login", json={"email": SAMI, "password": "faux"})
    assert r.status_code == 401 and _code(r) == "IDENTIFIANTS_INVALIDES"
    r = client.post("/auth/login", json={"email": "inconnu@example.com", "password": "Motdepasse1"})
    assert r.status_code == 401 and _code(r) == "IDENTIFIANTS_INVALIDES"


def test_compte_en_attente(client):
    body = {"email": "attente@example.com", "password": "Motdepasse1", "prenom": "A", "nom": "B", "consentement": True}
    assert client.post("/auth/inscription/etudiant", json=body).status_code == 201
    r = client.post("/auth/login", json={"email": body["email"], "password": body["password"]})
    assert r.status_code == 403 and _code(r) == "COMPTE_EN_ATTENTE"


def test_compte_suspendu(client, auth):
    admin = auth(ADMIN_EMAIL)
    karim = auth(KARIM)
    uid = client.get("/auth/me", headers=karim).json()["id"]
    assert client.post(f"/admin/utilisateurs/{uid}/suspendre", headers=admin).status_code == 200
    r = client.post("/auth/login", json={"email": KARIM, "password": "Etudiant123!"})
    assert r.status_code == 403 and _code(r) == "COMPTE_SUSPENDU"


def test_role_et_statut_organisme_pour_le_controle_d_onglet(client, auth):
    r = client.post("/auth/login", json={"email": SAMI, "password": "Etudiant123!"})
    assert r.json()["role"] == "etudiant"
    r = client.post("/auth/inscription/representant", json={
        "email": "rh@attente.example.com", "password": "Motdepasse1", "prenom": "Ali", "nom": "Ben", "fonction": "RH",
        "raison_sociale": "Org en attente", "secteur": "Logiciel", "consentement": True})
    jeton = r.json()["lien_verification"].split("jeton=")[1]
    assert client.post("/auth/verifier-email", json={"jeton": jeton}).status_code == 200
    h = auth("rh@attente.example.com", "Motdepasse1")
    me = client.get("/auth/me", headers=h).json()
    assert me["role"] == "representant" and me["organisme"]["statut"] == "EN_ATTENTE_VERIFICATION"
