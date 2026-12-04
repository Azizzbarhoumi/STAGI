"""AI results are computed once, stored, read back; failures keep the pages working."""
from sqlalchemy import func, select

from app.models import CV, Entreprise
from tests.conftest import ATLAS, CARTHAGE, KARIM, SAMI, YASMINE, upload_cv


def test_upload_stores_report_and_plan_then_reads_from_db(client, auth, fake_ai, db):
    h = auth(SAMI)
    r = upload_cv(client, h)
    assert r.status_code == 201, r.text
    cv = r.json()
    assert cv["ia"] == {"disponible": True, "message": None}
    assert cv["competences"][:2] == ["Python", "RAG"]
    assert cv["texte_extrait"] == "CV text of sami_ben_salah.pdf"
    an = cv["analyse"]
    assert an["score_ats"] == 80 and an["label"] == "good"
    assert an["blocs"]["content"] == {"earned": 27, "max": 35}
    assert [p["id"] for p in an["points_perdus"]] == ["quantified"] and an["points_perdus"][0]["fix"] == "Add numbers"
    assert an["plan"]["potential_label"] == "up to 85"
    assert an["rapport"]["ats_view"]["name"] == "Test"
    assert fake_ai.calls["/ai/cv/analyse"] == 1
    again = client.get("/etudiant/cv", headers=h).json()
    assert again["analyse"]["score_ats"] == 80 and fake_ai.calls["/ai/cv/analyse"] == 1  # no recompute


def test_unreadable_pdf_is_422_and_not_stored(client, auth, db):
    r = client.post("/etudiant/cv", headers=auth(SAMI), files={"file": ("x.pdf", b"%PDF-broken", "application/pdf")})
    assert r.status_code == 422 and "cannot be read" in r.json()["detail"]
    assert db.scalar(select(func.count()).select_from(CV)) == 0


def test_ai_down_at_upload_keeps_the_cv_and_retries_later(client, auth, fake_ai):
    h = auth(SAMI)
    fake_ai.down = True
    r = upload_cv(client, h)
    assert r.status_code == 201
    assert r.json()["ia"] == {"disponible": False,
                              "message": "AI analysis unavailable: the AI module is not reachable"}
    assert r.json()["analyse"] is None
    recs = client.get("/etudiant/recommandations", headers=h).json()
    assert recs["ia"]["disponible"] is False
    assert len(recs["recommandations"]) == 6 and all(x["score"] is None for x in recs["recommandations"])
    fake_ai.down = False
    r = client.post(f"/etudiant/cv/{r.json()['id']}/analyser", headers=h)
    assert r.json()["ia"]["disponible"] is True and r.json()["analyse"]["score_ats"] == 80


def test_recommendations_stored_per_offer_set(client, auth, fake_ai, db):
    h = auth(SAMI)
    upload_cv(client, h)
    recs = client.get("/etudiant/recommandations", headers=h).json()
    assert recs["ia"]["disponible"] is True
    scores = [x["score"] for x in recs["recommandations"]]
    assert scores == sorted(scores, reverse=True) and len(scores) == 6
    top = recs["recommandations"][0]
    assert {"competences_communes", "competences_manquantes", "conseil", "s_sem", "c_comp"} <= set(top)
    assert top["conseil"] == f"student text for offer {top['offre']['id']}"
    assert fake_ai.calls["/ai/recommendations"] == 1 and fake_ai.calls["/ai/explain"] == 5
    client.get("/etudiant/recommandations", headers=h)
    assert fake_ai.calls["/ai/recommendations"] == 1  # read from the database
    # the offer set changes: Atlas gets validated and publishes offer 1
    db.get(Entreprise, 1).statut = "validee"
    db.commit()
    client.post("/entreprise/offres/1/publier", headers=auth(ATLAS))
    recs = client.get("/etudiant/recommandations", headers=h).json()
    assert fake_ai.calls["/ai/recommendations"] == 2
    assert recs["recommandations"][0]["offre"]["id"] == 1  # Sami has every required skill of offer 1


def test_offer_detail_adds_missing_advice_and_stores_it(client, auth, fake_ai):
    h = auth(SAMI)
    upload_cv(client, h)
    recs = client.get("/etudiant/recommandations", headers=h).json()["recommandations"]
    last = recs[-1]["offre"]["id"]
    assert recs[-1]["conseil"] is None  # beyond the top 5
    d = client.get(f"/etudiant/offres/{last}", headers=h).json()
    assert d["conseil"] == f"student text for offer {last}" and d["ia"]["disponible"] is True
    n = fake_ai.calls["/ai/explain"]
    client.get(f"/etudiant/offres/{last}", headers=h)
    assert fake_ai.calls["/ai/explain"] == n


def test_skill_gaps_stored(client, auth, fake_ai):
    h = auth(KARIM)
    upload_cv(client, h, "karim_mansour.pdf")
    g = client.get("/etudiant/competences-a-travailler", headers=h).json()
    assert g["ia"]["disponible"] is True and g["lacunes"]["gaps"][0]["skill"] == "Docker"
    client.get("/etudiant/competences-a-travailler", headers=h)
    assert fake_ai.calls["/ai/skill-gaps"] == 1


def test_apply_stores_match_and_company_explanation(client, auth, fake_ai):
    sami, yasmine = auth(SAMI), auth(YASMINE)
    upload_cv(client, sami)
    upload_cv(client, yasmine, "yasmine_trabelsi.pdf")
    client.post("/etudiant/candidatures", headers=yasmine, json={"offre_id": 7})
    client.post("/etudiant/candidatures", headers=sami, json={"offre_id": 7})
    company = auth(CARTHAGE)
    ranked = client.get("/entreprise/offres/7/candidatures", headers=company).json()
    assert [c["etudiant"]["prenom"] for c in ranked] == ["Yasmine", "Sami"] or ranked[0]["score_matching"] >= ranked[1]["score_matching"]
    best = ranked[0]
    assert best["rang"] == 1 and best["ia"]["disponible"] is True
    assert best["detail_matching"]["explication"] == "company text for offer 7"
    assert set(best["detail_matching"]["match"]) == {"offer_id", "score", "s_sem", "c_comp", "matching_skills", "missing_skills"}
    assert best["score_ats"] == 80 and best["texte_cv"] is None
    detail = client.get(f"/entreprise/candidatures/{best['id']}", headers=company).json()
    assert detail["texte_cv"].startswith("CV text of") and detail["rang"] == 1
    pdf = client.get(f"/entreprise/candidatures/{best['id']}/cv", headers=company)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")


def test_apply_when_ai_down_then_recompute(client, auth, fake_ai):
    sami = auth(SAMI)
    upload_cv(client, sami)
    fake_ai.down = True
    r = client.post("/etudiant/candidatures", headers=sami, json={"offre_id": 3})
    assert r.status_code == 201 and r.json()["score_matching"] is None
    company = auth(CARTHAGE)
    c = client.get("/entreprise/offres/3/candidatures", headers=company).json()[0]
    assert c["ia"] == {"disponible": False, "message": "AI analysis unavailable: the AI module is not reachable"}
    fake_ai.down = False
    c = client.post(f"/entreprise/candidatures/{c['id']}/recalculer", headers=company).json()
    assert c["score_matching"] is not None and c["detail_matching"]["explication"] == "company text for offer 3"


def test_explanation_cache_miss_keeps_the_score(client, auth, fake_ai):
    sami = auth(SAMI)
    upload_cv(client, sami)
    fake_ai.miss.add("/ai/explain")
    client.post("/etudiant/candidatures", headers=sami, json={"offre_id": 3})
    c = client.get("/entreprise/offres/3/candidatures", headers=auth(CARTHAGE)).json()[0]
    assert c["score_matching"] is not None and c["detail_matching"]["explication"] is None
    assert c["detail_matching"]["erreur_explication"] == "this input is not in the AI replay cache"


def test_health_reports_ai_status(client, fake_ai):
    assert client.get("/health").json()["ia"]["disponible"] is True
    fake_ai.down = True
    h = client.get("/health").json()
    assert h["status"] == "ok" and h["ia"]["disponible"] is False
