"""Tier 1 use cases through the API: CU01, CU02, CU11-CU15, CU44, CU23, CU49, CU50, CU52, CU24, CU40, CU29, CU33-CU35."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.models import Candidature, Notification
from tests.conftest import (
    ADMIN_EMAIL, ATLAS, CARTHAGE, KARIM, MEDINA, OFFRE_CARTHAGE, SAMI, YASMINE, admin_verifie_atlas, apply, creneaux,
    entretien_termine, planifier, rendre_passe, upload_cv,
)

FUTUR = (datetime.now(timezone.utc) + timedelta(days=5)).replace(microsecond=0).isoformat()


# --- CU01 / CU02 -----------------------------------------------------------------------------------
def test_cu01_inscription_verification_email(client, emails):
    body = {"email": "nouvelle@example.com", "password": "Motdepasse1", "prenom": "Rim", "nom": "Saidi",
            "consentement": True}
    r = client.post("/auth/inscription/etudiant", json=body)
    assert r.status_code == 201, r.text
    lien = r.json()["lien_verification"]
    assert lien and emails.envoyes and lien in emails.envoyes[-1].corps
    # EN_ATTENTE: no login before the email is verified
    assert client.post("/auth/login", json={"email": body["email"], "password": body["password"]}).status_code == 403
    jeton = lien.split("jeton=")[1]
    assert client.post("/auth/verifier-email", json={"jeton": jeton}).status_code == 200
    assert client.post("/auth/login", json={"email": body["email"], "password": body["password"]}).status_code == 200
    assert client.post("/auth/inscription/etudiant", json=body).status_code == 409


def test_cu01_consentement_obligatoire(client):
    body = {"email": "x@example.com", "password": "Motdepasse1", "prenom": "A", "nom": "B", "consentement": False}
    assert client.post("/auth/inscription/etudiant", json=body).status_code == 422


def test_cu01_inscription_representant_cree_organisme_en_attente(client, auth):
    r = client.post("/auth/inscription/representant", json={
        "email": "rh@nouvel-org.example.com", "password": "Motdepasse1", "prenom": "Ali", "nom": "Ben", "fonction": "RH",
        "raison_sociale": "Nouvel Org", "secteur": "Logiciel", "consentement": True})
    assert r.status_code == 201
    orgs = client.get("/admin/organismes?statut=EN_ATTENTE_VERIFICATION", headers=auth(ADMIN_EMAIL)).json()
    assert "Nouvel Org" in [o["raison_sociale"] for o in orgs]


def test_cu02_connexion_et_deconnexion(client, auth):
    assert client.post("/auth/login", json={"email": SAMI, "password": "faux"}).status_code == 401
    h = auth(SAMI)
    assert client.get("/auth/me", headers=h).json()["role"] == "etudiant"
    assert client.post("/auth/deconnexion", headers=h).status_code == 200
    assert client.get("/auth/me", headers=h).status_code == 401  # the token is no longer valid


# --- CU29 ----------------------------------------------------------------------------------------------
def test_cu29_verifier_et_refuser_organisme(client, auth, emails):
    h = auth(ADMIN_EMAIL)
    pending = client.get("/admin/organismes?statut=EN_ATTENTE_VERIFICATION", headers=h).json()
    assert [o["raison_sociale"] for o in pending] == ["Atlas AI Labs"]
    org_id = admin_verifie_atlas(client, auth)
    assert org_id in [o["id"] for o in client.get("/admin/organismes?statut=VERIFIE", headers=h).json()]
    notifs = client.get("/notifications", headers=auth(ATLAS)).json()
    assert notifs[0]["type"] == "VALIDATION_ORGANISME"
    assert any("vérifié" in e.corps for e in emails.envoyes)  # email through the provider
    # VERIFIE is final
    assert client.post(f"/admin/organismes/{org_id}/refuser", headers=h, json={"motif": "x"}).status_code == 409


def test_cu29_refus_avec_motif(client, auth):
    h = auth(ADMIN_EMAIL)
    org_id = client.get("/admin/organismes?statut=EN_ATTENTE_VERIFICATION", headers=h).json()[0]["id"]
    assert client.post(f"/admin/organismes/{org_id}/refuser", headers=h, json={"motif": ""}).status_code == 422
    r = client.post(f"/admin/organismes/{org_id}/refuser", headers=h, json={"motif": "Justificatif illisible"})
    assert r.json()["statut"] == "REFUSE" and r.json()["motif_refus"] == "Justificatif illisible"
    assert "Justificatif illisible" in client.get("/notifications", headers=auth(ATLAS)).json()[0]["message"]


# --- CU44 / CU34 ------------------------------------------------------------------------------------------
def test_cu20_publication_refusee_si_organisme_non_verifie(client, auth):
    r = client.post("/organisme/offres/1/publier", headers=auth(ATLAS))
    assert r.status_code == 409 and "vérifi" in r.json()["detail"]


def test_cu20_champs_obligatoires(client, auth):
    h = auth(CARTHAGE)
    o = client.post("/organisme/offres", headers=h, json={"titre": "Offre incomplète"}).json()
    assert o["statut"] == "BROUILLON" and "publier" in o["actions_possibles"]
    r = client.post(f"/organisme/offres/{o['id']}/publier", headers=h)
    assert r.status_code == 422
    assert set(r.json()["detail"]["champs"]) == {"description", "compétences", "durée", "date limite"}


def test_cu20_publier_suspendre_cloturer(client, auth):
    admin_verifie_atlas(client, auth)
    h = auth(ATLAS)
    r = client.post("/organisme/offres/1/publier", headers=h)
    assert r.status_code == 200 and r.json()["statut"] == "PUBLIEE" and r.json()["date_publication"]
    assert client.get("/offres/1").status_code == 200  # visible to visitors now
    assert client.post("/organisme/offres/1/suspendre", headers=h).json()["statut"] == "SUSPENDUE"
    assert client.get("/offres/1").status_code == 404
    assert client.post("/organisme/offres/1/publier", headers=h).json()["statut"] == "PUBLIEE"
    assert client.post("/organisme/offres/1/cloturer", headers=h).json()["statut"] == "CLOTUREE"
    assert client.post("/organisme/offres/1/publier", headers=h).status_code == 409


def test_cu20_modifier_seulement_brouillon_ou_suspendue(client, auth):
    h = auth(CARTHAGE)
    r = client.patch(f"/organisme/offres/{OFFRE_CARTHAGE}", headers=h, json={"titre": "Nouveau titre"})
    assert r.status_code == 409
    client.post(f"/organisme/offres/{OFFRE_CARTHAGE}/suspendre", headers=h)
    assert client.patch(f"/organisme/offres/{OFFRE_CARTHAGE}", headers=h,
                        json={"remuneration": 750}).json()["remuneration"] == 750


def test_cu20_cloture_refuse_les_candidatures_en_attente(client, auth):
    sami, karim, org = auth(SAMI), auth(KARIM), auth(CARTHAGE)
    upload_cv(client, sami)
    upload_cv(client, karim, "karim_mansour.pdf")
    c_sami = apply(client, sami).json()
    c_karim = apply(client, karim).json()
    client.post(f"/organisme/candidatures/{c_karim['id']}/decision", headers=org, json={"decision": "PRESELECTIONNEE"})
    client.post(f"/organisme/offres/{OFFRE_CARTHAGE}/cloturer", headers=org)
    s = client.get(f"/etudiant/candidatures/{c_sami['id']}", headers=sami).json()
    assert s["statut"] == "REFUSEE" and s["historique"][-1]["acteur"] == "systeme"
    assert client.get(f"/etudiant/candidatures/{c_karim['id']}", headers=karim).json()["statut"] == "PRESELECTIONNEE"
    assert client.get("/notifications", headers=sami).json()[0]["type"] == "DECISION"


def test_cu34_recalcul_en_arriere_plan(db, client, auth, fake_ai):
    from app import ai_service
    from app.db import SessionLocal
    sami = auth(SAMI)
    upload_cv(client, sami)
    client.get("/etudiant/recommandations", headers=sami)
    before = fake_ai.calls["/ai/recommendations"]
    admin_verifie_atlas(client, auth)
    client.post("/organisme/offres/1/publier", headers=auth(ATLAS))
    assert ai_service.recalculer_recommandations(SessionLocal) == 1  # the job the route schedules
    assert fake_ai.calls["/ai/recommendations"] == before + 1
    recs = client.get("/etudiant/recommandations", headers=sami).json()["recommandations"]
    assert 1 in [r["offre"]["id"] for r in recs]
    assert fake_ai.calls["/ai/recommendations"] == before + 1  # read from the stored result


# --- CU11 / CU12 -----------------------------------------------------------------------------------------------
def test_cu11_cu12_recommandations_et_pourquoi(client, auth):
    sami = auth(SAMI)
    upload_cv(client, sami)
    data = client.get("/etudiant/recommandations", headers=sami).json()
    assert data["ia"]["disponible"] is True
    scores = [r["score"] for r in data["recommandations"]]
    assert scores == sorted(scores, reverse=True) and len(scores) == 6  # Atlas (pending) offer 6 is hidden
    top = data["recommandations"][0]
    assert top["conseil"]  # « Pourquoi ? »
    detail = client.get(f"/etudiant/offres/{top['offre']['id']}", headers=sami).json()
    assert detail["conseil"] and detail["score"] == top["score"] and detail["recevabilite"] == []


# --- CU13 / CU33 / CU35 ----------------------------------------------------------------------------------------
def test_cu13_deposer_avec_cv_et_lettre(client, auth):
    sami, org = auth(SAMI), auth(CARTHAGE)
    cv1 = upload_cv(client, sami).json()
    upload_cv(client, sami)  # version 2 becomes active
    r = apply(client, sami, cv_id=cv1["id"], lettre="Je suis motivé")
    assert r.status_code == 201, r.text
    c = r.json()
    assert c["statut"] == "EN_ATTENTE" and c["cv_id"] == cv1["id"] and c["cv_version"] == 1
    assert c["lettre_motivation"] == "Je suis motivé" and c["score_matching"] is not None
    assert c["historique"][0]["nouveau_statut"] == "EN_ATTENTE"
    n = client.get("/notifications", headers=org).json()[0]
    assert n["type"] == "CANDIDATURE" and "Sami Ben Salah" in n["message"]


def test_cu33_recevabilite_liste_les_echecs(client, auth):
    sami, org = auth(SAMI), auth(CARTHAGE)
    r = apply(client, sami)
    assert r.status_code == 409
    assert [e["code"] for e in r.json()["detail"]["echecs"]] == ["aucun_cv"]
    upload_cv(client, sami)
    assert apply(client, sami).status_code == 201
    r = apply(client, sami)
    assert [e["code"] for e in r.json()["detail"]["echecs"]] == ["deja_postule"]
    # a closed offer is not visible any more
    client.post("/organisme/offres/8/cloturer", headers=org)
    assert apply(client, sami, offre_id=8).status_code == 404


def test_cu33_date_limite_depassee(db, client, auth):
    from datetime import date
    from app.models import OffreStage
    sami = auth(SAMI)
    upload_cv(client, sami)
    db.get(OffreStage, 8).date_limite = date(2020, 1, 1)
    db.commit()
    r = apply(client, sami, offre_id=8)
    assert r.status_code == 409 and "date_limite_depassee" in [e["code"] for e in r.json()["detail"]["echecs"]]
    assert client.get("/etudiant/offres/8", headers=sami).json()["recevabilite"][0]["code"] == "date_limite_depassee"


# --- CU14 / CU15 -------------------------------------------------------------------------------------------------
def test_cu14_cu15_suivre_et_retirer(client, auth):
    sami, org = auth(SAMI), auth(CARTHAGE)
    upload_cv(client, sami)
    c = apply(client, sami).json()
    client.post(f"/organisme/candidatures/{c['id']}/decision", headers=org, json={"decision": "PRESELECTIONNEE"})
    mine = client.get("/etudiant/candidatures", headers=sami).json()[0]
    assert [h["nouveau_statut"] for h in mine["historique"]] == ["EN_ATTENTE", "PRESELECTIONNEE"]
    assert mine["actions_possibles"] == ["retirer"]
    r = client.post(f"/etudiant/candidatures/{c['id']}/retirer", headers=sami)
    assert r.json()["statut"] == "RETIREE" and r.json()["actions_possibles"] == []
    assert client.post(f"/etudiant/candidatures/{c['id']}/retirer", headers=sami).status_code == 409
    # CU23 exception 4a: withdrawn meanwhile, no decision recorded (CU52)
    r = client.post(f"/organisme/candidatures/{c['id']}/decision", headers=org, json={"decision": "ACCEPTEE"})
    assert r.status_code == 409 and "retirée" in r.json()["detail"]


# --- CU23, CU49 / CU50 / CU52, CU24 / CU40 ---------------------------------------------------------------------------------------------------
def test_cu23_tri_par_score_et_decisions(client, auth):
    org = auth(CARTHAGE)
    for email, pdf in ((SAMI, "sami_ben_salah.pdf"), (YASMINE, "yasmine_trabelsi.pdf"), (KARIM, "karim_mansour.pdf")):
        h = auth(email)
        upload_cv(client, h, pdf)
        apply(client, h, offre_id=3)
    rows = client.get("/organisme/offres/3/candidatures", headers=org).json()
    scores = [r["score_matching"] for r in rows]
    assert scores == sorted(scores, reverse=True) and [r["rang"] for r in rows] == [1, 2, 3]
    first = rows[0]
    assert first["actions_possibles"] == ["preselectionner", "refuser"]
    # EN_ATTENTE -> ACCEPTEE is forbidden
    r = client.post(f"/organisme/candidatures/{first['id']}/decision", headers=org, json={"decision": "ACCEPTEE"})
    assert r.status_code == 409
    r = client.post(f"/organisme/candidatures/{first['id']}/decision", headers=org,
                    json={"decision": "PRESELECTIONNEE", "commentaire": "Profil intéressant"})
    assert r.json()["statut"] == "PRESELECTIONNEE" and "planifierEntretien" in r.json()["actions_possibles"]
    etudiant = first["etudiant"]["email"]
    n = client.get("/notifications", headers=auth(etudiant)).json()[0]
    assert n["type"] == "PRESELECTION" and "Profil intéressant" in n["message"]
    # CU52 guard: no acceptance before a finished interview; the UI gets the reason to disable the button
    assert r.json()["acceptation_bloquee"]
    r = client.post(f"/organisme/candidatures/{first['id']}/decision", headers=org, json={"decision": "ACCEPTEE"})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "ENTRETIEN_NON_TERMINE"
    entretien_termine(client, org, auth(etudiant), first["id"])
    assert client.get(f"/organisme/candidatures/{first['id']}", headers=org).json()["acceptation_bloquee"] is None
    r = client.post(f"/organisme/candidatures/{first['id']}/decision", headers=org, json={"decision": "ACCEPTEE"})
    assert r.json()["statut"] == "ACCEPTEE"
    assert client.get("/notifications", headers=auth(etudiant)).json()[0]["type"] == "DECISION"
    detail = client.get(f"/organisme/candidatures/{first['id']}", headers=org).json()
    assert detail["detail_matching"]["explication"] and detail["texte_cv"]


def test_cu24_cu40_creneaux(client, auth):
    sami, org = auth(SAMI), auth(CARTHAGE)
    upload_cv(client, sami)
    c = apply(client, sami).json()
    url = f"/organisme/candidatures/{c['id']}/entretiens"
    body = {"creneaux": creneaux(3), "lien": "https://meet.example.com/abc"}
    # only for a PRESELECTIONNEE application
    assert client.post(url, headers=org, json=body).status_code == 409
    client.post(f"/organisme/candidatures/{c['id']}/decision", headers=org, json={"decision": "PRESELECTIONNEE"})

    def code(json):
        r = client.post(url, headers=org, json=json)
        return r.status_code, (r.json()["detail"] or {}).get("code") if isinstance(r.json()["detail"], dict) else None
    assert code({**body, "creneaux": creneaux(1)}) == (422, "CRENEAUX_NOMBRE")      # at least 2
    assert code({**body, "creneaux": creneaux(6)}) == (422, "CRENEAUX_NOMBRE")      # at most 5
    assert code({**body, "creneaux": [creneaux()[0], "2020-01-01T10:00:00+01:00"]}) == (422, "CRENEAU_PASSE")
    un = creneaux()[0]
    assert code({**body, "creneaux": [un, un]}) == (422, "CRENEAUX_DOUBLONS")
    assert code({"creneaux": creneaux()}) == (422, "LIEU_MANQUANT")                 # no place and no link
    e = client.post(url, headers=org, json=body).json()
    assert e["statut"] == "PLANIFIE" and len(e["creneaux"]) == 3 and e["date_heure"] == e["creneaux"][0]
    n = client.get("/notifications", headers=sami).json()[0]
    assert n["type"] == "ENTRETIEN" and "3 créneaux" in n["message"]
    assert client.get("/etudiant/entretiens", headers=sami).json()[0]["actions_possibles"] == [
        "choisirCreneau", "declinerCreneaux", "annuler"]
    # PLANIFIE -> TERMINE is forbidden
    assert client.post(f"/organisme/entretiens/{e['id']}/terminer", headers=org).status_code == 409
    # CU40: a slot that was not proposed, then the second one
    choisir = f"/etudiant/entretiens/{e['id']}/choisir"
    r = client.post(choisir, headers=sami, json={"creneau": creneaux(1, jours=9)[0]})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "CRENEAU_INCONNU"
    r = client.post(choisir, headers=sami, json={"creneau": e["creneaux"][1]}).json()
    assert r["statut"] == "CONFIRME" and r["date_heure"] == e["creneaux"][1]
    n = client.get("/notifications", headers=org).json()[0]
    assert n["type"] == "ENTRETIEN" and "a choisi le créneau" in n["message"]
    assert client.post(choisir, headers=sami, json={"creneau": e["creneaux"][0]}).status_code == 409  # once
    # the interview is marked as finished only after the chosen slot
    r = client.post(f"/organisme/entretiens/{e['id']}/terminer", headers=org)
    assert r.status_code == 422 and r.json()["detail"]["code"] == "ENTRETIEN_A_VENIR"
    assert "terminer" not in client.get("/organisme/entretiens", headers=org).json()[0]["actions_possibles"]
    rendre_passe(e["id"])
    assert "terminer" in client.get("/organisme/entretiens", headers=org).json()[0]["actions_possibles"]
    assert client.post(f"/organisme/entretiens/{e['id']}/terminer", headers=org).json()["statut"] == "TERMINE"
    # a second interview: the student declines every slot, the interview is cancelled and the organisme told
    e2 = planifier(client, org, c["id"]).json()
    r = client.post(f"/etudiant/entretiens/{e2['id']}/decliner", headers=sami).json()
    assert r["statut"] == "ANNULE" and r["annule_par"] == "etudiant"
    n = client.get("/notifications", headers=org).json()[0]
    assert n["type"] == "ENTRETIEN" and "décliné les créneaux" in n["message"]
    assert client.post(f"/etudiant/entretiens/{e2['id']}/decliner", headers=sami).status_code == 409
    # a third one, confirmed then cancelled by the student
    e3 = planifier(client, org, c["id"]).json()
    client.post(f"/etudiant/entretiens/{e3['id']}/choisir", headers=sami, json={"creneau": e3["creneaux"][0]})
    r = client.post(f"/etudiant/entretiens/{e3['id']}/annuler", headers=sami).json()
    assert r["statut"] == "ANNULE" and r["annule_par"] == "etudiant"
    assert "annulé" in client.get("/notifications", headers=org).json()[0]["message"]


def test_cu40_creneau_passe_avant_le_choix(client, auth):
    sami, org = auth(SAMI), auth(CARTHAGE)
    upload_cv(client, sami)
    c = apply(client, sami).json()
    client.post(f"/organisme/candidatures/{c['id']}/decision", headers=org, json={"decision": "PRESELECTIONNEE"})
    e = planifier(client, org, c["id"]).json()
    rendre_passe(e["id"])
    passe = client.get("/etudiant/entretiens", headers=sami).json()[0]["creneaux"][0]
    r = client.post(f"/etudiant/entretiens/{e['id']}/choisir", headers=sami, json={"creneau": passe})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "CRENEAU_EXPIRE"


def test_cu52_accepter_garde(client, auth):
    """accepter() [entretien terminé]: only from PRESELECTIONNEE with a TERMINE interview; nothing else changes."""
    sami, org = auth(SAMI), auth(CARTHAGE)
    upload_cv(client, sami)
    c = apply(client, sami).json()
    decide = lambda d: client.post(f"/organisme/candidatures/{c['id']}/decision", headers=org, json={"decision": d})
    assert decide("ACCEPTEE").status_code == 409  # from EN_ATTENTE, the state machine already refuses
    decide("PRESELECTIONNEE")
    r = decide("ACCEPTEE")
    assert r.status_code == 409 and r.json()["detail"]["code"] == "ENTRETIEN_NON_TERMINE"
    e = planifier(client, org, c["id"]).json()
    client.post(f"/etudiant/entretiens/{e['id']}/choisir", headers=sami, json={"creneau": e["creneaux"][0]})
    assert decide("ACCEPTEE").json()["detail"]["code"] == "ENTRETIEN_NON_TERMINE"  # confirmed is not finished
    rendre_passe(e["id"])
    client.post(f"/organisme/entretiens/{e['id']}/terminer", headers=org)
    r = decide("ACCEPTEE")
    assert r.status_code == 200 and r.json()["statut"] == "ACCEPTEE" and r.json()["acceptation_bloquee"] is None
    # in English, the same code with an English message
    c2 = apply(client, sami, offre_id=3).json()
    client.post(f"/organisme/candidatures/{c2['id']}/decision", headers=org, json={"decision": "PRESELECTIONNEE"})
    r = client.post(f"/organisme/candidatures/{c2['id']}/decision", headers={**org, "X-Lang": "en"},
                    json={"decision": "ACCEPTEE"})
    assert r.json()["detail"] == {"code": "ENTRETIEN_NON_TERMINE",
                                  "message": "A candidate is accepted after a finished interview: "
                                             "mark their interview as finished first."}


def test_cu25_candidats_entretenus(client, auth):
    sami, yasmine, org = auth(SAMI), auth(YASMINE), auth(CARTHAGE)
    ids = {}
    for h, pdf in ((sami, "sami_ben_salah.pdf"), (yasmine, "yasmine_trabelsi.pdf")):
        upload_cv(client, h, pdf)
        ids[pdf] = apply(client, h).json()["id"]
        client.post(f"/organisme/candidatures/{ids[pdf]}/decision", headers=org, json={"decision": "PRESELECTIONNEE"})
    assert client.get("/organisme/candidats-entretenus", headers=org).json() == []
    entretien_termine(client, org, sami, ids["sami_ben_salah.pdf"])
    planifier(client, org, ids["yasmine_trabelsi.pdf"])  # planned, not finished: not in the list
    rows = client.get("/organisme/candidats-entretenus", headers=org).json()
    assert [r["etudiant"]["prenom"] for r in rows] == ["Sami"]
    r = rows[0]
    assert r["statut"] == "PRESELECTIONNEE" and r["offre_id"] == OFFRE_CARTHAGE and r["score_matching"] is not None
    assert {"accepter", "refuser"} <= set(r["actions_possibles"])
    client.post(f"/organisme/candidatures/{r['candidature_id']}/decision", headers=org, json={"decision": "ACCEPTEE"})
    assert client.get("/organisme/candidats-entretenus", headers=org).json()[0]["statut"] == "ACCEPTEE"


# --- CU35 -------------------------------------------------------------------------------------------------------------
def test_cu35_email_en_echec_n_annule_pas_l_evenement(db, client, auth):
    from app import notify

    class EnPanne:
        def envoyer(self, email):
            raise RuntimeError("SMTP en panne")

    old, notify.prestataire = notify.prestataire, EnPanne()
    try:
        sami = auth(SAMI)
        upload_cv(client, sami)
        r = apply(client, sami)
        assert r.status_code == 201
    finally:
        notify.prestataire = old
    db.expire_all()
    assert db.get(Candidature, r.json()["id"]) is not None
    assert db.query(Notification).filter(Notification.type == "CANDIDATURE").count() == 1


def test_cu35_preference_sans_email(client, auth, emails):
    org = auth(CARTHAGE)
    client.patch("/compte/preferences", headers=org, json={"recevoir_emails": False})
    sami = auth(SAMI)
    upload_cv(client, sami)
    n = len(emails.envoyes)
    apply(client, sami)
    assert len(emails.envoyes) == n  # internal notification only
    assert client.get("/notifications", headers=org).json()[0]["type"] == "CANDIDATURE"
