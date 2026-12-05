"""When the AI module is down or misses its replay cache, the app keeps working and says so (NFR)."""
from tests.conftest import CARTHAGE, SAMI, apply, upload_cv


def test_cv_importe_sans_ia(client, auth, fake_ai):
    fake_ai.down = True
    sami = auth(SAMI)
    r = upload_cv(client, sami)
    assert r.status_code == 201  # the CV is kept, the analysis waits
    assert r.json()["ia"]["disponible"] is False and "indisponible" in r.json()["ia"]["message"]
    fake_ai.down = False
    cv = r.json()["id"]
    assert client.post(f"/etudiant/cvs/{cv}/analyser", headers=sami).json()["ia"]["disponible"] is True  # retry


def test_recommandations_sans_ia(client, auth, fake_ai):
    sami = auth(SAMI)
    upload_cv(client, sami)
    fake_ai.down = True
    r = client.get("/etudiant/recommandations", headers=sami).json()
    assert r["ia"]["disponible"] is False and r["ia"]["message"].startswith("Analyse IA indisponible")


def test_candidature_sans_ia(client, auth, fake_ai):
    sami = auth(SAMI)
    upload_cv(client, sami)
    fake_ai.down = True
    r = apply(client, sami)
    assert r.status_code == 201  # applying never depends on the AI module
    rows = client.get("/organisme/offres/7/candidatures", headers=auth(CARTHAGE)).json()
    assert len(rows) == 1


def test_cache_miss_replay(client, auth, fake_ai):
    sami = auth(SAMI)
    upload_cv(client, sami)
    fake_ai.miss.add("/ai/explain")
    offres = client.get("/etudiant/recommandations", headers=sami).json()["recommandations"]
    r = client.get(f"/etudiant/offres/{offres[0]['offre']['id']}", headers=sami)
    assert r.status_code == 200
