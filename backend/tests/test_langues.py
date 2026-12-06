"""The texts written by the AI module follow the interface language (X-Lang: fr | en)."""
from __future__ import annotations

from tests.conftest import CARTHAGE, OFFRE_CARTHAGE, SAMI, apply, upload_cv

EN = {"X-Lang": "en"}


def test_rapport_ats_et_plan_dans_la_langue(client, auth, fake_ai):
    h = auth(SAMI)
    cv = upload_cv(client, h).json()
    assert cv["analyse"]["points_perdus"][0]["fix"] == "Add numbers [fr]"
    en = client.get(f"/etudiant/cvs/{cv['id']}", headers={**h, **EN}).json()["analyse"]
    assert en["points_perdus"][0]["fix"] == "Add numbers [en]" and en["plan"]["potential_label"] == "up to 85 [en]"
    calls = fake_ai.calls["/ai/cv/analyse"]
    client.get(f"/etudiant/cvs/{cv['id']}", headers={**h, **EN})  # stored: no second call
    assert fake_ai.calls["/ai/cv/analyse"] == calls
    fr = client.get(f"/etudiant/cvs/{cv['id']}", headers=h).json()["analyse"]
    assert fr["points_perdus"][0]["fix"] == "Add numbers [fr]"


def test_conseils_lacunes_et_explication_dans_la_langue(client, auth):
    h = auth(SAMI)
    upload_cv(client, h)
    fr = client.get("/etudiant/recommandations", headers=h).json()
    en = client.get("/etudiant/recommandations", headers={**h, **EN}).json()
    first = lambda d: next(r for r in d["recommandations"] if r["conseil"])  # noqa: E731
    assert first(fr)["conseil"].endswith("[fr]") and first(en)["conseil"].endswith("[en]")
    o = client.get(f"/etudiant/offres/{OFFRE_CARTHAGE}", headers={**h, **EN}).json()
    assert o["conseil"].endswith("[en]")
    gaps = client.get("/etudiant/competences-a-travailler", headers={**h, **EN}).json()["lacunes"]
    assert gaps["gaps"][0]["how_to_learn"] == "Practise [en]"
    assert client.get("/etudiant/competences-a-travailler", headers=h).json()["lacunes"]["gaps"][0]["how_to_learn"] \
        == "Practise [fr]"

    c = apply(client, h).json()
    org = auth(CARTHAGE)
    assert client.get(f"/organisme/candidatures/{c['id']}", headers=org).json()["detail_matching"]["explication"] \
        .endswith("[fr]")
    assert client.get(f"/organisme/candidatures/{c['id']}", headers={**org, **EN}).json()["detail_matching"][
        "explication"].endswith("[en]")


def test_notifications_dans_la_langue(client, auth):
    h = auth(SAMI)
    upload_cv(client, h)
    apply(client, h)
    org = auth(CARTHAGE)
    fr = client.get("/notifications", headers=org).json()[0]["message"]
    en = client.get("/notifications", headers={**org, **EN}).json()[0]["message"]
    assert fr.startswith("Nouvelle candidature de Sami") and en.startswith("New application from Sami")


def test_messages_de_l_api_dans_la_langue(client, auth):
    h = auth(SAMI)
    assert client.get("/etudiant/cvs/999", headers=h).json()["detail"] == "CV introuvable"
    assert client.get("/etudiant/cvs/999", headers={**h, **EN}).json()["detail"] == "CV not found"
    r = client.post("/etudiant/candidatures", headers={**h, **EN}, json={"offre_id": OFFRE_CARTHAGE}).json()
    assert r["detail"]["message"] == "Upload a CV before applying."
    upload_cv(client, h)
    c = apply(client, h).json()
    assert client.post(f"/etudiant/candidatures/{c['id']}/retirer", headers={**h, **EN}).status_code == 200
    again = client.post(f"/etudiant/candidatures/{c['id']}/retirer", headers={**h, **EN}).json()["detail"]
    assert again.startswith("The application is withdrawn"), again


def test_anciennes_notifications_traduites():
    from app.traduction import notification_en
    assert notification_en("Message de Ahmed Aziz Barhoumi sur « Medical Chatbot » : hey yossri") == \
        "Message from Ahmed Aziz Barhoumi about “Medical Chatbot”: hey yossri"
    assert notification_en("Votre organisme kesah est vérifié : vous pouvez publier vos offres") == \
        "Your organisation kesah is verified: you can publish your offers"
    assert notification_en("Votre candidature pour « X » chez Y a été acceptée : bravo") == \
        "Your application for “X” at Y was accepted: bravo"
