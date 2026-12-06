"""Tier 2 and 3 use cases through the API."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from tests.conftest import (
    ADMIN_EMAIL, ATLAS, CARTHAGE, KARIM, MEDINA, OFFRE_CARTHAGE, SAMI, YASMINE, admin_verifie_atlas, apply,
    entretien_termine, upload_cv,
)


def _accepted(client, auth):
    """Sami applies to a Carthage offer, is shortlisted, has his interview, then is accepted (CU52)."""
    sami, org = auth(SAMI), auth(CARTHAGE)
    upload_cv(client, sami)
    c = apply(client, sami).json()
    client.post(f"/organisme/candidatures/{c['id']}/decision", headers=org, json={"decision": "PRESELECTIONNEE"})
    entretien_termine(client, org, sami, c["id"])
    r = client.post(f"/organisme/candidatures/{c['id']}/decision", headers=org, json={"decision": "ACCEPTEE"})
    assert r.json()["statut"] == "ACCEPTEE", r.text
    return sami, org, c


# --- CU03 / CU04 ----------------------------------------------------------------------------------------------
def test_cu03_reinitialiser_mot_de_passe(client, emails):
    r = client.post("/auth/mot-de-passe/demande", json={"email": SAMI})
    lien = r.json()["lien_reinitialisation"]
    assert lien and lien in emails.envoyes[-1].corps
    # unknown email: same message, nothing sent
    r2 = client.post("/auth/mot-de-passe/demande", json={"email": "inconnu@example.com"})
    assert r2.json()["message"] == r.json()["message"] and r2.json()["lien_reinitialisation"] is None
    jeton = lien.split("jeton=")[1]
    assert client.post("/auth/mot-de-passe/reinitialiser", json={"jeton": jeton, "password": "NouveauMdp1"}).status_code == 200
    assert client.post("/auth/mot-de-passe/reinitialiser", json={"jeton": jeton, "password": "Autre1234"}).status_code == 400
    assert client.post("/auth/login", json={"email": SAMI, "password": "NouveauMdp1"}).status_code == 200


def test_cu04_export_et_suppression(client, auth):
    sami = auth(SAMI)
    upload_cv(client, sami)
    apply(client, sami)
    data = client.get("/compte/export", headers=sami).json()
    assert data["compte"]["email"] == SAMI and data["compte"]["date_consentement"]
    assert len(data["cvs"]) == 1 and len(data["candidatures"]) == 1
    assert client.request("DELETE", "/compte", headers=sami, json={"password": "faux", "confirmation": True}).status_code == 403
    assert client.request("DELETE", "/compte", headers=sami,
                          json={"password": "Etudiant123!", "confirmation": False}).status_code == 422
    assert client.request("DELETE", "/compte", headers=sami,
                          json={"password": "Etudiant123!", "confirmation": True}).status_code == 200
    assert client.post("/auth/login", json={"email": SAMI, "password": "Etudiant123!"}).status_code == 401
    # the organisation no longer sees the application
    assert client.get(f"/organisme/offres/{OFFRE_CARTHAGE}/candidatures", headers=auth(CARTHAGE)).json() == []


def test_cu04_seul_representant_ne_peut_pas_supprimer(client, auth):
    r = client.request("DELETE", "/compte", headers=auth(CARTHAGE), json={"password": "Organisme123!", "confirmation": True})
    assert r.status_code == 409


# --- CU05 / CU09 / CU38 ------------------------------------------------------------------------------------------------
def test_cu05_visiteur_offres_et_organismes(client):
    offres = client.get("/offres").json()
    assert len(offres) == 6 and all(o["statut"] == "PUBLIEE" for o in offres)
    orgs = client.get("/organismes").json()
    assert [o["raison_sociale"] for o in orgs] == ["Carthage Data", "Medina Tech"]  # Atlas is not verified
    assert orgs[0]["nb_offres"] == 3
    assert client.get(f"/organismes/{orgs[0]['id']}").status_code == 200
    assert client.get("/offres/1").status_code == 404  # draft


def test_cu38_filtres(client):
    assert {o["id"] for o in client.get("/offres?ville=Sfax").json()} == {2, 5}
    assert {o["id"] for o in client.get("/offres?domaine=Données et BI").json()} == {3, 8}
    assert {o["id"] for o in client.get("/offres?competence=Python").json()} >= {3}
    assert all(o["duree"] <= 4 for o in client.get("/offres?duree_max=4").json())
    assert client.get("/offres?q=Medina").json()  # organisation name


# --- CU06 / CU07 / CU08 / CU10 ----------------------------------------------------------------------------------
def test_cu06_profil(client, auth):
    sami = auth(SAMI)
    r = client.patch("/etudiant/profil", headers=sami, json={"filiere": "Génie logiciel", "telephone": "+216 20 000 000"})
    assert r.json()["filiere"] == "Génie logiciel"
    assert client.patch("/etudiant/profil", headers=sami, json={"nom": ""}).status_code == 422


def test_cu07_cv_versionnes(client, auth):
    sami = auth(SAMI)
    v1 = upload_cv(client, sami).json()
    v2 = upload_cv(client, sami).json()
    assert (v1["version"], v2["version"], v2["est_actif"]) == (1, 2, True)
    cvs = client.get("/etudiant/cvs", headers=sami).json()
    assert [c["version"] for c in cvs] == [2, 1] and [c["est_actif"] for c in cvs] == [True, False]
    assert client.post(f"/etudiant/cvs/{v1['id']}/activer", headers=sami).json()["est_actif"] is True
    apply(client, sami)  # uses v1 (active)
    assert client.request("DELETE", f"/etudiant/cvs/{v1['id']}", headers=sami).status_code == 409
    assert client.request("DELETE", f"/etudiant/cvs/{v2['id']}", headers=sami).status_code == 200
    r = client.post("/etudiant/cvs", headers=sami, files={"file": ("x.txt", b"hello", "text/plain")})
    assert r.status_code == 422


def test_cu08_recherche_et_disponibilites(client, auth):
    sami = auth(SAMI)
    assert client.get("/etudiant/preferences", headers=sami).json()["mode_stage"] == "PRESENTIEL"  # seeded
    body = {"mode_stage": "HYBRIDE", "duree_souhaitee": 4, "date_debut_dispo": "2027-03-01",
            "date_fin_dispo": "2027-06-30", "domaine": "Données et BI", "ville": "Sfax"}
    r = client.put("/etudiant/preferences", headers=sami, json=body)
    assert r.json() == body
    bad = {**body, "date_fin_dispo": "2027-01-01"}
    assert client.put("/etudiant/preferences", headers=sami, json=bad).status_code == 422


def test_cu10_favoris(client, auth):
    sami = auth(SAMI)
    assert client.post("/etudiant/favoris/3", headers=sami).status_code == 201
    assert client.post("/etudiant/favoris/3", headers=sami).status_code == 201  # idempotent
    favs = client.get("/etudiant/favoris", headers=sami).json()
    assert [f["offre"]["id"] for f in favs] == [3] and favs[0]["date_ajout"]
    assert next(o for o in client.get("/offres", headers=sami).json() if o["id"] == 3)["est_favori"] is True
    assert client.request("DELETE", "/etudiant/favoris/3", headers=sami).status_code == 200
    assert client.get("/etudiant/favoris", headers=sami).json() == []
    assert client.post("/etudiant/favoris/1", headers=sami).status_code == 404  # draft


# --- CU52 (suite) / CU41 / CU16 -----------------------------------------------------------------------------------------------------
def test_cu52_cu41_cu16_proposition(client, auth):
    sami, org, c = _accepted(client, auth)
    r = client.post(f"/organisme/candidatures/{c['id']}/proposition", headers=org, json={"sujet": "Agent RAG pour le support"})
    assert r.status_code == 201 and r.json()["statut"] == "ENVOYEE"
    assert client.post(f"/organisme/candidatures/{c['id']}/proposition", headers=org,
                       json={"sujet": "Encore"}).status_code == 409  # 0..1
    props = client.get("/etudiant/propositions", headers=sami).json()
    assert props[0]["sujet"] == "Agent RAG pour le support"
    assert client.get("/notifications", headers=sami).json()[0]["type"] == "PROPOSITION"
    r = client.post(f"/etudiant/propositions/{props[0]['id']}/repondre", headers=sami, json={"accepte": True})
    assert r.json()["statut"] == "ACCEPTEE"
    assert client.post(f"/etudiant/propositions/{props[0]['id']}/repondre", headers=sami,
                       json={"accepte": False}).status_code == 409


def test_cu52_proposition_seulement_si_acceptee(client, auth):
    sami, org = auth(SAMI), auth(CARTHAGE)
    upload_cv(client, sami)
    c = apply(client, sami).json()
    assert client.post(f"/organisme/candidatures/{c['id']}/proposition", headers=org,
                       json={"sujet": "Sujet"}).status_code == 409


def test_cu16_proposition_expiree(db, client, auth):
    from app.models import PropositionPFE
    sami, org, c = _accepted(client, auth)
    p = client.post(f"/organisme/candidatures/{c['id']}/proposition", headers=org, json={"sujet": "Sujet"}).json()
    row = db.get(PropositionPFE, p["id"])
    row.date_expiration = datetime.now(timezone.utc) - timedelta(days=1)
    db.commit()
    assert client.get("/etudiant/propositions", headers=sami).json()[0]["statut"] == "EXPIREE"
    assert client.post(f"/etudiant/propositions/{p['id']}/repondre", headers=sami, json={"accepte": True}).status_code == 409


# --- CU17 (organisme et membres) / CU43 / CU45 / CU44 / CU46 ------------------------------------------------------------------------------------------------
def test_cu17_mettre_a_jour_organisme(client, auth):
    h = auth(CARTHAGE)
    r = client.patch("/organisme/profil", headers=h, json={"secteur": "Data", "adresse": "Tunis"})
    assert r.json()["secteur"] == "Data"
    assert client.patch("/organisme/profil", headers=h, json={"raison_sociale": ""}).status_code == 422


def test_cu17_membres(client, auth):
    h = auth(CARTHAGE)
    r = client.post("/organisme/membres", headers=h, json={"email": "data2@carthage-data.example.com", "prenom": "Sana",
                                                            "nom": "Ayari", "fonction": "Data lead"})
    assert r.status_code == 201
    m = r.json()
    assert m["membre"]["statut_compte"] == "EN_ATTENTE"
    jeton = m["lien_activation"].split("jeton=")[1]
    assert client.post("/auth/mot-de-passe/reinitialiser", json={"jeton": jeton, "password": "Membre1234"}).status_code == 200
    h2 = auth("data2@carthage-data.example.com", "Membre1234")
    assert len(client.get("/organisme/offres", headers=h2).json()) == 3  # same organisation's offers
    assert len(client.get("/organisme/membres", headers=h).json()) == 2
    me = client.get("/auth/me", headers=h).json()["representant"]["id"]
    assert client.request("DELETE", f"/organisme/membres/{me}", headers=h).status_code == 409
    assert client.request("DELETE", f"/organisme/membres/{m['membre']['id']}", headers=h).status_code == 200


def test_cu43_cu45_cu44_cu46_offre(client, auth):
    h = auth(CARTHAGE)
    body = {"titre": "Stage data", "description": "Pipeline de données.", "duree": 4, "remuneration": 600,
            "date_limite": "2027-04-30", "ville": "Tunis", "domaine": "Données et BI", "competences": ["Python", "SQL"]}
    o = client.post("/organisme/offres", headers=h, json=body).json()
    assert (o["statut"], o["ville"], o["domaine"], o["competences"]) == ("BROUILLON", "Tunis", "Données et BI", ["Python", "SQL"])
    assert client.post("/organisme/offres", headers=h, json={**body, "ville": "Atlantis"}).status_code == 422
    assert client.patch(f"/organisme/offres/{o['id']}", headers=h, json={"duree": 5}).json()["duree"] == 5
    assert client.post(f"/organisme/offres/{o['id']}/publier", headers=h).json()["statut"] == "PUBLIEE"
    assert client.request("DELETE", f"/organisme/offres/{o['id']}", headers=h).status_code == 409


# --- CU21 / CU22 / CU36 ----------------------------------------------------------------------------------------------------
def test_cu21_rechercher_profils(client, auth):
    for email, pdf in ((SAMI, "sami_ben_salah.pdf"), (YASMINE, "yasmine_trabelsi.pdf")):
        upload_cv(client, auth(email), pdf)
    h = auth(CARTHAGE)
    assert len(client.get("/organisme/profils", headers=h).json()) == 3
    r = client.get("/organisme/profils?competence=OpenCV", headers=h).json()
    assert [p["etudiant"]["prenom"] for p in r] == ["Yasmine"]
    client.patch("/etudiant/profil", headers=auth(KARIM), json={"profil_visible": False})
    assert "Karim" not in [p["etudiant"]["prenom"] for p in client.get("/organisme/profils", headers=h).json()]
    assert client.get("/organisme/profils", headers=auth(ATLAS)).status_code == 403  # not verified


def test_cu22_cu36_candidats_recommandes(client, auth):
    for email, pdf in ((SAMI, "sami_ben_salah.pdf"), (YASMINE, "yasmine_trabelsi.pdf")):
        h = auth(email)
        upload_cv(client, h, pdf)
        client.get("/etudiant/recommandations", headers=h)  # CU34 stores the scores
    h = auth(CARTHAGE)
    rows = client.get("/organisme/offres/3/candidats-recommandes", headers=h).json()
    assert [r["etudiant"]["prenom"] for r in rows][:2] and rows == sorted(rows, key=lambda r: -r["score"])
    e = client.get(f"/organisme/offres/3/candidats-recommandes/{rows[0]['etudiant']['id']}/explication", headers=h).json()
    assert e["ia"]["disponible"] and e["texte"]


# --- CU26 -------------------------------------------------------------------------------------------------------------
def test_cu26_messages(client, auth):
    sami, org = auth(SAMI), auth(CARTHAGE)
    upload_cv(client, sami)
    c = apply(client, sami).json()
    assert client.post(f"/candidatures/{c['id']}/messages", headers=sami, json={"contenu": "Bonjour"}).status_code == 201
    assert client.get("/notifications", headers=org).json()[0]["type"] == "MESSAGE"
    msgs = client.get(f"/candidatures/{c['id']}/messages", headers=org).json()
    assert msgs[0]["contenu"] == "Bonjour" and msgs[0]["est_moi"] is False
    client.post(f"/candidatures/{c['id']}/messages", headers=org, json={"contenu": "Merci, à bientôt"})
    assert client.get(f"/candidatures/{c['id']}/messages", headers=sami).json()[1]["auteur_nom"] == "Mehdi Gharbi"
    # another organisation and another student cannot read the thread
    assert client.get(f"/candidatures/{c['id']}/messages", headers=auth(MEDINA)).status_code == 404
    assert client.get(f"/candidatures/{c['id']}/messages", headers=auth(KARIM)).status_code == 404


# --- CU27 / CU28 / CU30 ------------------------------------------------------------------------------------------------
def test_cu27_notifications(client, auth):
    _accepted(client, auth)
    sami = auth(SAMI)
    notifs = client.get("/notifications", headers=sami).json()
    types = [n["type"] for n in notifs]
    assert types[0] == "DECISION" and types[-1] == "PRESELECTION" and "ENTRETIEN" in types
    client.post(f"/notifications/{notifs[0]['id']}/lue", headers=sami)
    assert len(client.get("/notifications?non_lues=true", headers=sami).json()) == len(notifs) - 1
    client.post("/notifications/tout-lu", headers=sami)
    assert client.get("/notifications?non_lues=true", headers=sami).json() == []


def test_cu28_cu30_signalement_et_moderation(client, auth):
    sami, admin = auth(SAMI), auth(ADMIN_EMAIL)
    r = client.post("/signalements", headers=sami, json={"cible_type": "OFFRE", "cible_id": 8, "motif": "Offre trompeuse"})
    assert r.status_code == 201 and r.json()["statut"] == "OUVERT"
    assert client.get("/notifications", headers=admin).json()[0]["type"] == "MODERATION"
    s = client.get("/admin/signalements", headers=admin).json()[0]
    r = client.post(f"/admin/signalements/{s['id']}/traiter", headers=admin,
                    json={"fonde": True, "decision": "Offre suspendue", "sanction": "SUSPENDRE_OFFRE"})
    assert r.json()["statut"] == "TRAITE"
    assert client.get("/offres/8").status_code == 404  # suspended
    assert client.get("/signalements", headers=sami).json()[0]["statut"] == "TRAITE"
    assert client.post(f"/admin/signalements/{s['id']}/traiter", headers=admin,
                       json={"fonde": False, "decision": "x"}).status_code == 409


def test_cu30_suspendre_et_reactiver_compte(client, auth):
    admin = auth(ADMIN_EMAIL)
    karim = auth(KARIM)
    uid = client.get("/auth/me", headers=karim).json()["id"]
    assert client.post(f"/admin/utilisateurs/{uid}/suspendre", headers=admin).json()["statut"] == "SUSPENDU"
    assert client.get("/auth/me", headers=karim).status_code == 401
    assert client.post("/auth/login", json={"email": KARIM, "password": "Etudiant123!"}).status_code == 403
    assert client.post(f"/admin/utilisateurs/{uid}/suspendre", headers=admin).status_code == 409
    assert client.post(f"/admin/utilisateurs/{uid}/reactiver", headers=admin).json()["statut"] == "ACTIF"
    r = client.post("/signalements", headers=auth(SAMI), json={"cible_type": "UTILISATEUR", "cible_id": uid, "motif": "Spam"})
    s = r.json()
    r = client.post(f"/admin/signalements/{s['id']}/traiter", headers=admin,
                    json={"fonde": True, "decision": "Compte suspendu", "sanction": "SUSPENDRE_COMPTE"})
    assert r.status_code == 200
    assert client.post("/auth/login", json={"email": KARIM, "password": "Etudiant123!"}).status_code == 403


# --- CU31 / CU32 --------------------------------------------------------------------------------------------------------------
def test_cu31_referentiels(client, auth):
    admin = auth(ADMIN_EMAIL)
    refs = client.get("/admin/referentiels", headers=admin).json()
    assert len(refs["competences"]) == 60 and len(refs["domaines"]) == 6
    v = client.post("/admin/referentiels/villes", headers=admin, json={"libelle": "Kairouan"}).json()
    assert client.post("/admin/referentiels/villes", headers=admin, json={"libelle": "kairouan"}).status_code == 409
    assert client.patch(f"/admin/referentiels/villes/{v['id']}", headers=admin, json={"libelle": "Kairouan Ville"}).status_code == 200
    assert client.request("DELETE", f"/admin/referentiels/villes/{v['id']}", headers=admin).status_code == 200
    tunis = next(x for x in refs["villes"] if x["libelle"] == "Tunis")
    assert tunis["nb_utilisations"] > 0
    assert client.request("DELETE", f"/admin/referentiels/villes/{tunis['id']}", headers=admin).status_code == 409


def test_cu31_politique_matching(client, auth):
    admin, sami = auth(ADMIN_EMAIL), auth(SAMI)
    upload_cv(client, sami)
    before = {r["offre"]["id"]: r for r in client.get("/etudiant/recommandations", headers=sami).json()["recommandations"]}
    pol = client.get("/admin/politique-matching", headers=admin).json()
    assert {c["critere"]: c["poids"] for c in pol["criteres"]} == {"SEMANTIQUE": 0.6, "COMPETENCES": 0.4}
    assert client.put("/admin/politique-matching", headers=admin,
                      json={"poids_semantique": 0.5, "poids_competences": 0.6}).status_code == 422
    client.put("/admin/politique-matching", headers=admin, json={"poids_semantique": 0.2, "poids_competences": 0.8})
    after = {r["offre"]["id"]: r for r in client.get("/etudiant/recommandations", headers=sami).json()["recommandations"]}
    for oid, r in after.items():
        assert r["score"] == round(100 * (0.2 * r["s_sem"] + 0.8 * r["c_comp"]), 1)
    assert after != before
    # a required level hides the offers below it
    client.put("/admin/politique-matching", headers=admin,
               json={"poids_semantique": 0.6, "poids_competences": 0.4, "niveau_requis_competences": 0.5})
    kept = client.get("/etudiant/recommandations", headers=sami).json()["recommandations"]
    assert all(r["c_comp"] >= 0.5 for r in kept) and len(kept) < len(after)


def test_cu32_indicateurs(client, auth):
    _accepted(client, auth)
    g = client.get("/admin/indicateurs", headers=auth(ADMIN_EMAIL)).json()
    assert g["perimetre"] == "global" and g["etudiants_places"] == 1 and g["taux_acceptation"] == 100.0
    assert g["organismes"]["VERIFIE"] == 2
    o = client.get("/organisme/indicateurs", headers=auth(CARTHAGE)).json()
    assert o["perimetre"] == "Carthage Data" and o["candidatures"] == {"ACCEPTEE": 1} and o["utilisateurs"] is None
    assert client.get("/organisme/indicateurs", headers=auth(MEDINA)).json()["candidatures"] == {}
