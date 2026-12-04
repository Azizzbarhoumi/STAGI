from tests.conftest import ADMIN, ATLAS, CARTHAGE, SAMI, YASMINE, upload_cv


def test_public_offers_hide_drafts_and_pending_companies(client):
    ids = [o["id"] for o in client.get("/offres").json()]
    assert ids == [2, 3, 4, 5, 7, 8]  # 1 is a draft, 6 belongs to the pending company
    assert client.get("/offres/1").status_code == 404
    assert [o["id"] for o in client.get("/offres", params={"competence": "sql"}).json()] == [3, 8]
    assert [o["id"] for o in client.get("/offres", params={"ville": "Sfax"}).json()] == [2, 5]


def test_company_offer_lifecycle(client, auth):
    h = auth(CARTHAGE)
    r = client.post("/entreprise/offres", headers=h, json={
        "titre": "Data quality intern", "description": "Build data quality checks on the warehouse.",
        "duree": 3, "ville": "Tunis", "competences": ["SQL", "Python", "dbt"]})
    assert r.status_code == 201 and r.json()["statut"] == "brouillon"
    oid = r.json()["id"]
    assert oid == 9 and r.json()["competences"] == ["SQL", "Python", "dbt"]
    r = client.patch(f"/entreprise/offres/{oid}", headers=h, json={"competences": ["Python", "SQL"]})
    assert r.json()["competences"] == ["Python", "SQL"]
    assert client.post(f"/entreprise/offres/{oid}/publier", headers=h).json()["statut"] == "publiee"
    assert oid in [o["id"] for o in client.get("/offres").json()]
    assert client.post(f"/entreprise/offres/{oid}/fermer", headers=h).json()["statut"] == "fermee"
    notes = client.get("/notifications", headers=h).json()
    assert [n["type"] for n in notes] == ["offre_fermee", "offre_publiee"]
    # another company cannot touch it
    assert client.patch(f"/entreprise/offres/{oid}", headers=auth(ATLAS), json={"ville": "X"}).status_code == 404


def test_pending_company_cannot_publish(client, auth):
    r = client.post("/entreprise/offres/1/publier", headers=auth(ATLAS))
    assert r.status_code == 403 and "not validated" in r.json()["detail"]


def test_apply_needs_cv_then_ranked_for_company(client, auth):
    sami, yasmine = auth(SAMI), auth(YASMINE)
    assert client.post("/etudiant/candidatures", headers=sami, json={"offre_id": 3}).status_code == 409
    assert upload_cv(client, sami).status_code == 201
    assert upload_cv(client, yasmine, "yasmine_trabelsi.pdf").status_code == 201
    r = client.post("/etudiant/candidatures", headers=sami, json={"offre_id": 3})
    assert r.status_code == 201, r.text
    assert client.post("/etudiant/candidatures", headers=sami, json={"offre_id": 3}).status_code == 409
    assert client.post("/etudiant/candidatures", headers=yasmine, json={"offre_id": 3}).status_code == 201
    assert client.post("/etudiant/candidatures", headers=sami, json={"offre_id": 1}).status_code == 404  # draft
    company = auth(CARTHAGE)
    ranked = client.get("/entreprise/offres/3/candidatures", headers=company).json()
    assert [c["rang"] for c in ranked] == [1, 2]
    assert all(c["score_matching"] is not None for c in ranked)
    assert [n["type"] for n in client.get("/notifications", headers=company).json()] == ["nouvelle_candidature"] * 2
    # the student cannot read the company routes and vice versa
    assert client.get("/entreprise/offres/3/candidatures", headers=sami).status_code == 403
    assert client.get("/etudiant/cv", headers=company).status_code == 403


def test_upload_rejects_non_pdf(client, auth):
    r = client.post("/etudiant/cv", headers=auth(SAMI), files={"file": ("x.pdf", b"hello", "application/pdf")})
    assert r.status_code == 422
