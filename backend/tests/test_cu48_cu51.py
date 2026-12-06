"""CU48 Rechercher et filtrer les candidatures, CU51 Inviter à postuler (organisme) and CU41 / CU16 (student)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from tests.conftest import CARTHAGE, KARIM, MEDINA, SAMI, YASMINE, apply, upload_cv

OFFRE = 3  # Carthage Data, published
CVS = ((SAMI, "sami_ben_salah.pdf"), (YASMINE, "yasmine_trabelsi.pdf"), (KARIM, "karim_mansour.pdf"))


# --- CU48 ----------------------------------------------------------------------------------------------------------
@pytest.fixture()
def trois(client, auth):
    """Sami, Yasmine and Karim apply to offer 3; Yasmine is shortlisted. Returns {first name: application}."""
    org = auth(CARTHAGE)
    for email, pdf in CVS:
        h = auth(email)
        upload_cv(client, h, pdf)
        assert apply(client, h, offre_id=OFFRE).status_code == 201
    rows = client.get(f"/organisme/offres/{OFFRE}/candidatures", headers=org).json()
    by_name = {r["etudiant"]["prenom"]: r for r in rows}
    client.post(f"/organisme/candidatures/{by_name['Yasmine']['id']}/decision", headers=org,
                json={"decision": "PRESELECTIONNEE"})
    return by_name


def _noms(client, org, query: str = "") -> list[str]:
    r = client.get(f"/organisme/offres/{OFFRE}/candidatures{query}", headers=org)
    assert r.status_code == 200, r.text
    return [row["etudiant"]["prenom"] for row in r.json()]


def test_cu48_sans_filtre_trie_par_score(client, auth, trois):
    org = auth(CARTHAGE)
    rows = client.get(f"/organisme/offres/{OFFRE}/candidatures", headers=org).json()
    scores = [r["score_matching"] for r in rows]
    assert len(rows) == 3 and scores == sorted(scores, reverse=True) and [r["rang"] for r in rows] == [1, 2, 3]


def test_cu48_recherche_texte_nom_et_competences(client, auth, trois):
    org = auth(CARTHAGE)
    assert _noms(client, org, "?q=sami") == ["Sami"]                  # first name, any case
    assert _noms(client, org, "?q=TRABELSI") == ["Yasmine"]           # last name
    assert _noms(client, org, "?q=opencv") == ["Yasmine"]             # a skill of the CV
    assert sorted(_noms(client, org, "?q=python")) == ["Sami", "Yasmine"]
    assert _noms(client, org, "?q=python%20rag") == ["Sami"]          # every word must match
    assert _noms(client, org, "?q=cobol") == []


def test_cu48_filtre_statut(client, auth, trois):
    org = auth(CARTHAGE)
    assert _noms(client, org, "?statut=PRESELECTIONNEE") == ["Yasmine"]
    assert sorted(_noms(client, org, "?statut=EN_ATTENTE")) == ["Karim", "Sami"]
    assert _noms(client, org, "?statut=ACCEPTEE") == []
    assert client.get(f"/organisme/offres/{OFFRE}/candidatures?statut=INCONNU", headers=org).status_code == 422


def test_cu48_filtre_score_minimum(client, auth, trois):
    org = auth(CARTHAGE)
    scores = {n: r["score_matching"] for n, r in trois.items()}
    distincts = sorted(set(scores.values()))
    assert len(distincts) >= 2
    seuil = distincts[-1]  # the best score: the others are left out
    attendus = sorted(n for n, s in scores.items() if s >= seuil)
    assert sorted(_noms(client, org, f"?score_min={seuil}")) == attendus and 1 <= len(attendus) < 3
    assert client.get(f"/organisme/offres/{OFFRE}/candidatures?score_min=101", headers=org).status_code == 422
    assert len(_noms(client, org, "?score_min=0")) == 3


def test_cu48_combinaisons_et_tri(client, auth, trois):
    org = auth(CARTHAGE)
    y = trois["Yasmine"]["score_matching"]
    assert _noms(client, org, f"?statut=PRESELECTIONNEE&score_min={y}") == ["Yasmine"]
    assert _noms(client, org, f"?statut=PRESELECTIONNEE&score_min={y + 0.01}") == []
    assert _noms(client, org, "?q=python&statut=EN_ATTENTE") == ["Sami"]
    # sorted by date of application: the latest first (Karim applied last), the rank by score is kept
    rows = client.get(f"/organisme/offres/{OFFRE}/candidatures?tri=date", headers=org).json()
    assert [r["etudiant"]["prenom"] for r in rows] == ["Karim", "Yasmine", "Sami"]
    assert {r["etudiant"]["prenom"]: r["rang"] for r in rows} == {n: r["rang"] for n, r in trois.items()}
    filtered = client.get(f"/organisme/offres/{OFFRE}/candidatures?q=karim", headers=org).json()
    assert filtered[0]["rang"] == trois["Karim"]["rang"]


# --- CU51 / CU41 / CU16 ----------------------------------------------------------------------------------------------
@pytest.fixture()
def recommandes(client, auth):
    """Sami and Yasmine have a CV and their recommendations (CU34): they are recommended candidates."""
    ids = {}
    for email, pdf in CVS[:2]:
        h = auth(email)
        upload_cv(client, h, pdf)
        client.get("/etudiant/recommandations", headers=h)
        ids[email] = client.get("/etudiant/profil", headers=h).json()["id"]
    return ids


def _inviter(client, org, etudiant_id: int, offre_id: int = OFFRE, **extra):
    return client.post(f"/organisme/offres/{offre_id}/invitations", headers=org,
                       json={"etudiant_id": etudiant_id, **extra})


def test_cu51_inviter_puis_postuler(client, auth, recommandes):
    org, sami = auth(CARTHAGE), auth(SAMI)
    url = f"/organisme/offres/{OFFRE}/candidats-recommandes"
    row = next(r for r in client.get(url, headers=org).json() if r["etudiant"]["prenom"] == "Sami")
    assert row["invitation"] is None and row["candidature_id"] is None
    r = _inviter(client, org, recommandes[SAMI], message="Votre profil RAG nous intéresse")
    assert r.status_code == 201, r.text
    inv = r.json()
    assert inv["statut"] == "ENVOYEE" and inv["offre"]["id"] == OFFRE and inv["score"] is not None
    n = client.get("/notifications", headers=sami).json()[0]
    assert n["type"] == "PROPOSITION" and "vous invite à postuler" in n["message"]
    row = next(r for r in client.get(url, headers=org).json() if r["etudiant"]["prenom"] == "Sami")
    assert row["invitation"]["statut"] == "ENVOYEE"
    # one active invitation per (student, offer)
    r = _inviter(client, org, recommandes[SAMI])
    assert r.status_code == 422 and r.json()["detail"]["code"] == "INVITATION_EXISTANTE"
    # CU41: the student sees the offer, the message and the score
    mine = client.get("/etudiant/invitations", headers=sami).json()
    assert len(mine) == 1 and mine[0]["message"] == "Votre profil RAG nous intéresse" and mine[0]["score"] == inv["score"]
    # accepting = applying through CU13 (admissibility CU33 included): the invitation becomes ACCEPTEE
    c = apply(client, sami, offre_id=OFFRE)
    assert c.status_code == 201
    mine = client.get("/etudiant/invitations", headers=sami).json()[0]
    assert mine["statut"] == "ACCEPTEE" and mine["candidature_id"] == c.json()["id"]
    n = client.get("/notifications", headers=org).json()[0]
    assert n["type"] == "CANDIDATURE" and "suite à votre invitation" in n["message"]
    # no invitation to a student who already applied
    r = _inviter(client, org, recommandes[SAMI])
    assert r.status_code == 422 and r.json()["detail"]["code"] == "DEJA_POSTULE"


def test_cu16_decliner_une_invitation(client, auth, recommandes):
    org, yasmine = auth(CARTHAGE), auth(YASMINE)
    inv = _inviter(client, org, recommandes[YASMINE]).json()
    assert inv["message"] == ""  # no message: the screens write their own sentence in the interface language
    assert client.post(f"/etudiant/invitations/{inv['id']}/decliner", headers=auth(SAMI)).status_code == 404
    r = client.post(f"/etudiant/invitations/{inv['id']}/decliner", headers=yasmine)
    assert r.status_code == 200 and r.json()["statut"] == "REFUSEE"
    n = client.get("/notifications", headers=org).json()[0]
    assert n["type"] == "PROPOSITION" and "décliné votre invitation" in n["message"]
    assert client.post(f"/etudiant/invitations/{inv['id']}/decliner", headers=yasmine).status_code == 409
    # declined: the organisme may invite again
    assert _inviter(client, org, recommandes[YASMINE]).status_code == 201
    # a PFE proposal answer route does not take an invitation
    assert client.post(f"/etudiant/propositions/{inv['id']}/repondre", headers=yasmine,
                       json={"accepte": True}).status_code == 404


def test_cu51_regles(client, auth, recommandes):
    org = auth(CARTHAGE)
    client.post("/organisme/offres/8/suspendre", headers=org)
    r = _inviter(client, org, recommandes[SAMI], offre_id=8)
    assert r.status_code == 422 and r.json()["detail"]["code"] == "OFFRE_NON_PUBLIEE"
    r = client.post("/organisme/offres/8/invitations", headers={**org, "X-Lang": "en"},
                    json={"etudiant_id": recommandes[SAMI]})
    assert r.json()["detail"]["message"] == "Only a published offer allows invitations to apply"
    assert _inviter(client, auth(MEDINA), recommandes[SAMI]).status_code == 404  # not Medina's offer
    assert _inviter(client, org, 999_999).status_code == 404
    client.patch("/etudiant/profil", headers=auth(YASMINE), json={"profil_visible": False})
    assert _inviter(client, org, recommandes[YASMINE]).status_code == 404  # hidden profile


def test_cu51_invitation_expiree(db, client, auth, recommandes):
    from app.models import PropositionPFE
    org, sami = auth(CARTHAGE), auth(SAMI)
    inv = _inviter(client, org, recommandes[SAMI]).json()
    row = db.get(PropositionPFE, inv["id"])
    row.date_expiration = datetime.now(timezone.utc) - timedelta(days=1)
    db.commit()
    assert client.get("/etudiant/invitations", headers=sami).json()[0]["statut"] == "EXPIREE"
    n = client.get("/notifications", headers=org).json()[0]
    assert n["type"] == "PROPOSITION" and "a expiré" in n["message"]
    assert client.post(f"/etudiant/invitations/{inv['id']}/decliner", headers=sami).status_code == 409
    assert _inviter(client, org, recommandes[SAMI]).status_code == 201  # expired: a new one is allowed
