"""Admin validation, interviews, notifications, statistics (every status change notifies)."""
from tests.conftest import ADMIN, ATLAS, CARTHAGE, SAMI, upload_cv


def types(client, headers):
    return [n["type"] for n in client.get("/notifications", headers=headers).json()]


def test_admin_validates_company_then_it_publishes(client, auth):
    admin, atlas = auth(ADMIN["email"]), auth(ATLAS)
    pending = client.get("/admin/entreprises", params={"statut": "en_attente"}, headers=admin).json()
    assert [e["nom"] for e in pending] == ["Atlas AI Labs"]
    assert client.get("/admin/entreprises", headers=atlas).status_code == 403
    r = client.post(f"/admin/entreprises/{pending[0]['id']}/valider", headers=admin)
    assert r.json()["statut"] == "validee"
    assert types(client, atlas) == ["entreprise_validee"]
    assert client.post("/entreprise/offres/1/publier", headers=atlas).json()["statut"] == "publiee"
    assert [o["id"] for o in client.get("/offres").json()] == [1, 2, 3, 4, 5, 6, 7, 8]


def test_reject_company_with_reason(client, auth):
    admin, atlas = auth(ADMIN["email"]), auth(ATLAS)
    r = client.post("/admin/entreprises/1/rejeter", headers=admin, json={"motif": "missing registration number"})
    assert r.json()["statut"] == "rejetee"
    n = client.get("/notifications", headers=atlas).json()[0]
    assert n["type"] == "entreprise_rejetee" and "missing registration number" in n["message"]


def test_shortlist_interview_confirm_and_stats(client, auth):
    sami, company, admin = auth(SAMI), auth(CARTHAGE), auth(ADMIN["email"])
    upload_cv(client, sami)
    cand = client.post("/etudiant/candidatures", headers=sami, json={"offre_id": 7}).json()
    r = client.post(f"/entreprise/candidatures/{cand['id']}/statut", headers=company, json={"statut": "preselectionnee"})
    assert r.json()["statut"] == "preselectionnee"
    e = client.post(f"/entreprise/candidatures/{cand['id']}/entretiens", headers=company,
                    json={"date_heure": "2026-12-10T10:00:00+01:00", "mode": "visio", "lieu": "https://meet.example.com/x"})
    assert e.status_code == 201 and e.json()["statut"] == "propose"
    assert types(client, sami) == ["entretien_propose", "candidature_preselectionnee"]
    mine = client.get("/etudiant/candidatures", headers=sami).json()[0]
    assert mine["statut"] == "entretien" and mine["entretiens"][0]["id"] == e.json()["id"]
    c = client.post(f"/etudiant/entretiens/{e.json()['id']}/confirmer", headers=sami)
    assert c.json()["statut"] == "confirme"
    assert client.post(f"/etudiant/entretiens/{e.json()['id']}/confirmer", headers=sami).status_code == 409
    assert types(client, company)[0] == "entretien_confirme"
    n = client.get("/notifications", params={"non_lues": True}, headers=sami).json()
    client.post(f"/notifications/{n[0]['id']}/lue", headers=sami)
    assert len(client.get("/notifications", params={"non_lues": True}, headers=sami).json()) == len(n) - 1
    assert client.post("/notifications/tout-lu", headers=sami).json()["marquees"] == len(n) - 1
    stats = client.get("/admin/statistiques", headers=admin).json()
    assert stats["candidatures"] == {"entretien": 1} and stats["entretiens"] == {"confirme": 1}
    assert stats["utilisateurs"] == {"admin": 1, "entreprise": 3, "etudiant": 3}
    assert stats["cvs_analyses"] == 1 and stats["score_ats_moyen"] == 80.0
    assert stats["offres_les_plus_demandees"][0]["offre_id"] == 7
    assert stats["top_competences_demandees"][0] == {"competence": "Python", "offres": 4}
    assert client.get("/admin/statistiques", headers=sami).status_code == 403


def test_accept_and_withdraw_rules(client, auth):
    sami, company = auth(SAMI), auth(CARTHAGE)
    upload_cv(client, sami)
    cand = client.post("/etudiant/candidatures", headers=sami, json={"offre_id": 3}).json()
    client.post(f"/etudiant/candidatures/{cand['id']}/retirer", headers=sami)
    r = client.post(f"/entreprise/candidatures/{cand['id']}/statut", headers=company, json={"statut": "acceptee"})
    assert r.status_code == 409
    assert types(client, company) == ["candidature_retiree", "nouvelle_candidature"]
