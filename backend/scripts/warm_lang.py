"""Opens, in one language, every screen that shows a text written by the AI module, for every account of the
database: ATS report and plan, recommendations and their advice, skill gaps, application explanations,
recommended candidates. Run with the AI module in live mode to fill its cache for that language:

    docker compose exec -T backend python scripts/warm_lang.py en
"""
from __future__ import annotations

import sys

import httpx
from sqlalchemy import select

from app.db import SessionLocal
from app.models import Etudiant, RepresentantOrganisme, Utilisateur
from app.security import create_token

lang = sys.argv[1] if len(sys.argv) > 1 else "en"
c = httpx.Client(base_url="http://localhost:8000", timeout=600)


def headers(u: Utilisateur) -> dict:
    return {"Authorization": f"Bearer {create_token(u.id, u.role, u.version_jeton)}", "X-Lang": lang}


def get(path: str, h: dict):
    r = c.get(path, headers=h)
    return r.json() if r.status_code == 200 else None


with SessionLocal() as db:
    etudiants = [(e.utilisateur, e.prenom) for e in db.scalars(select(Etudiant)) if e.cv_actif is not None]
    reps = [r.utilisateur for r in db.scalars(select(RepresentantOrganisme))]

missing = 0
for u, prenom in etudiants:
    h = headers(u)
    cvs = get("/etudiant/cvs", h) or []
    reco = get("/etudiant/recommandations", h) or {"recommandations": []}
    for r in reco["recommandations"]:
        o = get(f"/etudiant/offres/{r['offre']['id']}", h)
        missing += not (o and o.get("conseil"))
    gaps = get("/etudiant/competences-a-travailler", h)
    print(prenom, "cvs", len(cvs), "reco", len(reco["recommandations"]), "gaps", bool(gaps and gaps.get("lacunes")))
for u in reps:
    h = headers(u)
    for o in get("/organisme/offres", h) or []:
        for cand in get(f"/organisme/offres/{o['id']}/candidatures", h) or []:
            d = get(f"/organisme/candidatures/{cand['id']}", h)
            missing += not (d and (d.get("detail_matching") or {}).get("explication"))
        for rc in get(f"/organisme/offres/{o['id']}/candidats-recommandes", h) or []:
            e = get(f"/organisme/offres/{o['id']}/candidats-recommandes/{rc['etudiant']['id']}/explication", h)
            missing += not (e and e.get("texte"))
print("textes manquants:", missing)
