"""Access control: roles, and no reading of another student's or another organisation's data."""
from __future__ import annotations

import pytest

from tests.conftest import (
    ADMIN_EMAIL, ATLAS, CARTHAGE, KARIM, MEDINA, OFFRE_CARTHAGE, SAMI, YASMINE, apply, creneaux, planifier, upload_cv,
)


@pytest.fixture()
def dossier(client, auth):
    """Sami applies to a Carthage offer, with an interview and a message."""
    sami, org = auth(SAMI), auth(CARTHAGE)
    cv = upload_cv(client, sami).json()
    c = apply(client, sami).json()
    client.post(f"/organisme/candidatures/{c['id']}/decision", headers=org, json={"decision": "PRESELECTIONNEE"})
    e = planifier(client, org, c["id"]).json()
    return {"cand": c["id"], "cv": cv["id"], "entretien": e["id"], "creneau": e["creneaux"][0]}


# --- a student cannot read another student's data -------------------------------------------------------------
def test_etudiant_ne_lit_pas_la_candidature_d_un_autre(client, auth, dossier):
    y = auth(YASMINE)
    assert client.get(f"/etudiant/candidatures/{dossier['cand']}", headers=y).status_code == 404
    assert client.post(f"/etudiant/candidatures/{dossier['cand']}/retirer", headers=y).status_code == 404
    assert client.get(f"/candidatures/{dossier['cand']}/messages", headers=y).status_code == 404
    assert client.post(f"/candidatures/{dossier['cand']}/messages", headers=y, json={"contenu": "x"}).status_code == 404
    assert client.get("/etudiant/candidatures", headers=y).json() == []


def test_etudiant_ne_lit_pas_le_cv_d_un_autre(client, auth, dossier):
    y = auth(YASMINE)
    for method, url in (("GET", f"/etudiant/cvs/{dossier['cv']}"), ("GET", f"/etudiant/cvs/{dossier['cv']}/pdf"),
                        ("POST", f"/etudiant/cvs/{dossier['cv']}/activer"), ("DELETE", f"/etudiant/cvs/{dossier['cv']}")):
        assert client.request(method, url, headers=y).status_code == 404, url


def test_etudiant_ne_postule_pas_avec_le_cv_d_un_autre(client, auth, dossier):
    y = auth(YASMINE)
    r = apply(client, y, offre_id=3, cv_id=dossier["cv"])
    assert r.status_code == 404  # another student's CV does not exist for Yasmine
    assert client.get("/etudiant/candidatures", headers=y).json() == []


def test_etudiant_ne_confirme_pas_l_entretien_d_un_autre(client, auth, dossier):
    y = auth(YASMINE)
    ent = dossier["entretien"]
    assert client.post(f"/etudiant/entretiens/{ent}/choisir", headers=y,
                       json={"creneau": dossier["creneau"]}).status_code == 404
    assert client.post(f"/etudiant/entretiens/{ent}/decliner", headers=y).status_code == 404
    assert client.get("/etudiant/entretiens", headers=y).json() == []


# --- an organisation cannot read another organisation's data --------------------------------------------------
def test_organisme_ne_lit_pas_les_candidatures_d_un_autre(client, auth, dossier):
    m = auth(MEDINA)
    c = dossier["cand"]
    assert client.get(f"/organisme/offres/{OFFRE_CARTHAGE}/candidatures", headers=m).status_code == 404
    assert client.get(f"/organisme/candidatures/{c}", headers=m).status_code == 404
    assert client.get(f"/organisme/candidatures/{c}/cv", headers=m).status_code == 404
    assert client.post(f"/organisme/candidatures/{c}/decision", headers=m, json={"decision": "ACCEPTEE"}).status_code == 404
    assert client.post(f"/organisme/candidatures/{c}/entretiens", headers=m,
                       json={"creneaux": creneaux(), "lieu": "Sfax"}).status_code == 404
    assert client.get("/organisme/candidats-entretenus", headers=m).json() == []
    assert client.post(f"/organisme/entretiens/{dossier['entretien']}/annuler", headers=m).status_code == 404
    assert client.get("/organisme/entretiens", headers=m).json() == []


def test_organisme_ne_modifie_pas_l_offre_d_un_autre(client, auth):
    m = auth(MEDINA)
    for method, url, body in (("GET", f"/organisme/offres/{OFFRE_CARTHAGE}", None),
                              ("PATCH", f"/organisme/offres/{OFFRE_CARTHAGE}", {"duree": 2}),
                              ("POST", f"/organisme/offres/{OFFRE_CARTHAGE}/suspendre", None),
                              ("POST", f"/organisme/offres/{OFFRE_CARTHAGE}/cloturer", None),
                              ("GET", f"/organisme/offres/{OFFRE_CARTHAGE}/candidats-recommandes", None)):
        assert client.request(method, url, headers=m, json=body).status_code == 404, url


def test_organisme_ne_retire_pas_le_membre_d_un_autre(client, auth):
    carthage_rep = client.get("/auth/me", headers=auth(CARTHAGE)).json()["representant"]["id"]
    assert client.request("DELETE", f"/organisme/membres/{carthage_rep}", headers=auth(MEDINA)).status_code == 404


def test_organisme_non_verifie_ne_lit_pas_les_profils(client, auth):
    a = auth(ATLAS)
    assert client.get("/organisme/profils", headers=a).status_code == 403
    assert client.post("/organisme/offres/1/publier", headers=a).status_code == 409


# --- roles ---------------------------------------------------------------------------------------------------------
ETUDIANT = ["/etudiant/profil", "/etudiant/candidatures", "/etudiant/recommandations", "/etudiant/favoris"]
ORGANISME = ["/organisme/profil", "/organisme/offres", "/organisme/indicateurs", "/organisme/membres"]
ADMIN = ["/admin/organismes", "/admin/utilisateurs", "/admin/indicateurs", "/admin/politique-matching",
         "/admin/signalements", "/admin/referentiels"]


@pytest.mark.parametrize("url", ETUDIANT + ORGANISME + ADMIN + ["/notifications", "/compte/export", "/signalements"])
def test_visiteur_refuse(client, url):
    assert client.get(url).status_code == 401


@pytest.mark.parametrize("who,urls", [(SAMI, ORGANISME + ADMIN), (CARTHAGE, ETUDIANT + ADMIN), (ADMIN_EMAIL, ETUDIANT + ORGANISME)])
def test_role_refuse(client, auth, who, urls):
    h = auth(who)
    for url in urls:
        assert client.get(url, headers=h).status_code == 403, (who, url)


def test_notifications_privees(client, auth, dossier):
    sami_notifs = client.get("/notifications", headers=auth(SAMI)).json()
    assert sami_notifs
    assert client.post(f"/notifications/{sami_notifs[0]['id']}/lue", headers=auth(KARIM)).status_code == 404


def test_jeton_invalide_et_deconnexion(client, auth):
    assert client.get("/auth/me", headers={"Authorization": "Bearer faux"}).status_code == 401
    h = auth(SAMI)
    assert client.post("/auth/deconnexion", headers=h).status_code == 200
    assert client.get("/auth/me", headers=h).status_code == 401  # the old token is revoked
