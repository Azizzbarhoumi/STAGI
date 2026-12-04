"""Small routes added for the front end: CORS, skills list, company profile, delete offer,
edit interview, edit application, user management, offer moderation."""
from tests.conftest import ADMIN, ATLAS, CARTHAGE, KARIM, SAMI, upload_cv


def test_cors_allows_the_front_end(client):
    r = client.options("/auth/login", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST"})
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_skills_list(client):
    labels = client.get("/offres/competences").json()
    assert "Python" in labels and labels == sorted(labels)


def test_company_profile_edit(client, auth):
    h = auth(CARTHAGE)
    r = client.patch("/entreprise/profil", headers=h, json={"secteur": "Data", "site_web": "https://x.example.com"})
    assert r.status_code == 200 and r.json()["secteur"] == "Data"
    assert client.patch("/entreprise/profil", headers=h, json={"nom": " "}).status_code == 422


def test_delete_offer_only_without_applications(client, auth):
    company, sami = auth(CARTHAGE), auth(SAMI)
    new = client.post("/entreprise/offres", headers=company, json={
        "titre": "Data intern", "description": "A twenty-character description at least.", "duree": 4,
        "ville": "Tunis", "competences": ["Python", "SQL"]}).json()
    assert client.delete(f"/entreprise/offres/{new['id']}", headers=company).status_code == 204
    assert client.get(f"/entreprise/offres/{new['id']}", headers=company).status_code == 404
    upload_cv(client, sami)
    client.post("/etudiant/candidatures", headers=sami, json={"offre_id": 7})
    assert client.delete("/entreprise/offres/7", headers=company).status_code == 409


def test_edit_interview_and_lists_have_context(client, auth):
    sami, company = auth(SAMI), auth(CARTHAGE)
    upload_cv(client, sami)
    cand = client.post("/etudiant/candidatures", headers=sami, json={"offre_id": 7}).json()
    e = client.post(f"/entreprise/candidatures/{cand['id']}/entretiens", headers=company,
                    json={"date_heure": "2026-12-10T10:00:00+01:00", "mode": "visio"}).json()
    client.post(f"/etudiant/entretiens/{e['id']}/confirmer", headers=sami)
    r = client.patch(f"/entreprise/entretiens/{e['id']}", headers=company,
                     json={"date_heure": "2026-12-11T14:00:00+01:00", "lieu": "Office, Tunis", "mode": "presentiel"})
    assert r.status_code == 200 and r.json()["statut"] == "propose" and r.json()["lieu"] == "Office, Tunis"
    listed = client.get("/entreprise/entretiens", headers=company).json()[0]
    assert listed["etudiant_nom"] == "Sami Ben Salah" and listed["offre_id"] == 7 and listed["offre_titre"]
    types = [n["type"] for n in client.get("/notifications", headers=sami).json()]
    assert types[0] == "entretien_modifie"


def test_student_edits_message_while_pending(client, auth):
    sami, company = auth(SAMI), auth(CARTHAGE)
    upload_cv(client, sami)
    cand = client.post("/etudiant/candidatures", headers=sami, json={"offre_id": 7}).json()
    r = client.patch(f"/etudiant/candidatures/{cand['id']}", headers=sami, json={"message": "Motivated!"})
    assert r.status_code == 200 and r.json()["message"] == "Motivated!"
    client.post(f"/entreprise/candidatures/{cand['id']}/statut", headers=company, json={"statut": "preselectionnee"})
    assert client.patch(f"/etudiant/candidatures/{cand['id']}", headers=sami, json={"message": "x"}).status_code == 409


def test_admin_suspends_and_reactivates_a_user(client, auth):
    admin = auth(ADMIN["email"])
    users = client.get("/admin/utilisateurs", headers=admin).json()
    karim = next(u for u in users if u["email"] == KARIM)
    assert karim["nom"] == "Karim Mansour" and karim["role"] == "etudiant"
    assert client.post(f"/admin/utilisateurs/{karim['id']}/suspendre", headers=admin).json()["statut"] == "suspendu"
    assert client.post("/auth/login", json={"email": KARIM, "password": "Etudiant123!"}).status_code in (401, 403)
    assert client.post(f"/admin/utilisateurs/{karim['id']}/reactiver", headers=admin).json()["statut"] == "actif"
    assert client.post("/auth/login", json={"email": KARIM, "password": "Etudiant123!"}).status_code == 200
    me = next(u for u in users if u["role"] == "admin")
    assert client.post(f"/admin/utilisateurs/{me['id']}/suspendre", headers=admin).status_code == 409
    assert client.get("/admin/utilisateurs", headers=auth(SAMI)).status_code == 403


def test_admin_flags_and_unflags_an_offer(client, auth):
    admin, company = auth(ADMIN["email"]), auth(CARTHAGE)
    r = client.post("/admin/offres/7/signaler", headers=admin, json={"motif": "duplicate offer"})
    assert r.json()["statut"] == "signalee" and r.json()["motif_signalement"] == "duplicate offer"
    assert 7 not in [o["id"] for o in client.get("/offres").json()]
    mine = client.get("/entreprise/offres/7", headers=company).json()
    assert mine["motif_signalement"] == "duplicate offer"
    assert client.post("/entreprise/offres/7/publier", headers=company).status_code == 409
    n = client.get("/notifications", headers=company).json()[0]
    assert n["type"] == "offre_signalee" and "duplicate offer" in n["message"]
    assert client.post("/admin/offres/7/retablir", headers=admin).json()["statut"] == "publiee"
    assert 7 in [o["id"] for o in client.get("/offres").json()]
    assert {o["statut"] for o in client.get("/admin/offres", headers=admin).json()} >= {"publiee", "brouillon"}
