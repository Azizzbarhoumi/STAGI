"""Play the PFE Connect golden path end to end through the HTTP API (no UI).

    python scripts/demo_scenario.py                 # API at http://localhost:8000
    python scripts/demo_scenario.py --api http://localhost:8000 --quiet
    python scripts/demo_scenario.py --dataset extended-v1   # after seed --reset --dataset extended-v1

Needs a freshly seeded database of the same dataset
(``docker compose exec -T backend python -m app.seed --reset [--dataset extended-v1]``).
The AI module should run in replay mode: every AI answer then comes from the committed cache.
Exit code 0 only if every step worked and every AI result was available.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "ai_module" / "data"

ADMIN = ("admin@pfe-connect.example.com", "Admin123!")
ORG_PASSWORD = "Organisme123!"
# Per dataset: the organisation waiting for verification (it publishes the demo offer), the demo offer,
# the students (the first one is the main student, all of them apply) and the offers visible at the end.
DEMO_V1 = {
    "cvs": DATA / "cvs",
    "organisme": ("Atlas AI Labs", "rh@atlas-ai.example.com", ORG_PASSWORD),
    "offer_title": "Commercial AI agent (RAG)",
    "students": {
        "sami": ("sami.bensalah@example.com", "Etudiant123!", "sami_ben_salah.pdf"),
        "yasmine": ("yasmine.trabelsi@example.com", "Etudiant123!", "yasmine_trabelsi.pdf"),
        "karim": ("karim.mansour@example.com", "Etudiant123!", "karim_mansour.pdf"),
    },
    "offer_ids": list(range(1, 9)),
}


def extended_profile() -> dict:
    """extended-v1: read from data/sets/extended-v1 (candidates.yaml `demo:` block and offers.json)."""
    import yaml

    base = DATA / "sets" / "extended-v1"
    spec = yaml.safe_load((base / "candidates.yaml").read_text(encoding="utf-8"))
    offers = json.loads((base / "offers.json").read_text(encoding="utf-8"))
    demo, cands = spec["demo"], {c["id"]: c for c in spec["candidates"]}
    order = [demo["student"]] + [c for c in demo["applicants"] if c != demo["student"]]
    students = {cands[c]["name"].split()[0].lower(): (cands[c]["contact"]["email"], "Etudiant123!", cands[c]["file"])
                for c in order}
    return {
        "cvs": base / "cvs",
        "organisme": ("Lexia Legal AI", "rh@lexia-legal.example.com", ORG_PASSWORD),  # backend app/seed.py
        "offer_title": next(o["title"] for o in offers if o["id"] == demo["offer"]),
        "students": students,
        "offer_ids": sorted(o["id"] for o in offers),
    }


def profile(dataset: str) -> dict:
    if dataset == "demo-v1":
        return DEMO_V1
    if dataset == "extended-v1":
        return extended_profile()
    raise SystemExit(f"no demo profile for dataset {dataset!r}")


problems: list[str] = []
quiet = False


def say(msg: str = "") -> None:
    if not quiet:
        print(msg)


def step(n: int, title: str) -> None:
    print(f"\n=== {n}. {title}")


def check(ok: bool, what: str) -> None:
    print(f"  [{'ok' if ok else 'FAIL'}] {what}")
    if not ok:
        problems.append(what)


def ai_ok(payload: dict, what: str) -> None:
    ia = payload.get("ia", {})
    check(bool(ia.get("disponible")), f"{what}: AI result available" + ("" if ia.get("disponible") else f" ({ia.get('message')})"))


class API:
    def __init__(self, base: str):
        self.c = httpx.Client(base_url=base, timeout=180)

    def login(self, email: str, password: str) -> dict:
        r = self.c.post("/auth/login", json={"email": email, "password": password})
        r.raise_for_status()
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    def get(self, path: str, h: dict | None = None, **kw):
        r = self.c.get(path, headers=h, **kw)
        r.raise_for_status()
        return r.json()

    def post(self, path: str, h: dict | None = None, expect=(200, 201), **kw):
        r = self.c.post(path, headers=h, **kw)
        if r.status_code not in expect:
            raise RuntimeError(f"POST {path} -> {r.status_code}: {r.text[:300]}")
        return r


def main() -> int:
    global quiet
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--api", default="http://localhost:8000")
    p.add_argument("--quiet", action="store_true", help="only the step titles and checks")
    p.add_argument("--dataset", default="demo-v1", help="dataset the database was seeded with (default demo-v1)")
    args = p.parse_args()
    quiet = args.quiet
    api = API(args.api)
    prof = profile(args.dataset)
    CVS, STUDENTS, OFFER_TITLE = prof["cvs"], prof["students"], prof["offer_title"]
    org_name, *ORG = prof["organisme"]
    main_key, *others = list(STUDENTS)
    main_name = main_key.capitalize()
    n_offers = len(prof["offer_ids"])

    health = api.get("/health")
    print(f"API {args.api}: {health}")
    check(health["ia"].get("disponible", False), "AI module reachable")

    # 1 ---------------------------------------------------------------------------------
    step(1, "CU29 The administrator verifies the organisation; its representative is notified")
    admin = api.login(*ADMIN)
    pending = api.get("/admin/organismes", admin, params={"statut": "EN_ATTENTE_VERIFICATION"})
    say(f"  waiting for verification: {[o['raison_sociale'] for o in pending]}")
    org_id = next((o["id"] for o in api.get("/admin/organismes", admin) if o["raison_sociale"] == org_name), None)
    if any(o["id"] == org_id for o in pending):
        org = api.post(f"/admin/organismes/{org_id}/valider", admin).json()
        check(org["statut"] == "VERIFIE", f"{org_name} verified")
    else:
        say("  (already verified: database not freshly seeded)")
    rep = api.login(*ORG)
    notes = api.get("/notifications", rep)
    check(any(n["type"] == "VALIDATION_ORGANISME" for n in notes), "representative notified: " + (notes[0]["message"] if notes else "-"))

    # 2 ---------------------------------------------------------------------------------
    step(2, f"CU20 The representative publishes the offer '{OFFER_TITLE}'")
    offer = next(o for o in api.get("/organisme/offres", rep) if o["titre"] == OFFER_TITLE)
    say(f"  offer #{offer['id']} status before: {offer['statut']}")
    if offer["statut"] != "PUBLIEE":
        offer = api.post(f"/organisme/offres/{offer['id']}/publier", rep).json()
    check(offer["statut"] == "PUBLIEE", f"offer #{offer['id']} published")
    visible = [o["id"] for o in api.get("/offres")]
    check(sorted(visible) == prof["offer_ids"], f"{n_offers} published offers visible: {visible}")
    offer_id = offer["id"]

    # 3 ---------------------------------------------------------------------------------
    step(3, f"CU07 + CU11 + CU12 {main_name} imports a CV, opens the recommendations and 'Pourquoi ?'")
    tokens = {k: api.login(e, pw) for k, (e, pw, _) in STUDENTS.items()}
    cvs = {}
    for key, (_, _, pdf) in STUDENTS.items():
        existing = api.get("/etudiant/cvs", tokens[key])
        if existing:
            cvs[key] = next((c for c in existing if c["est_actif"]), existing[0])
            continue
        cvs[key] = api.post("/etudiant/cvs", tokens[key],
                            files={"file": (pdf, (CVS / pdf).read_bytes(), "application/pdf")}).json()
        ai_ok(cvs[key], f"{key.capitalize()}'s CV analysis")
    say(f"  skills detected: {', '.join(cvs[main_key]['competences'])}")
    recs = api.get("/etudiant/recommandations", tokens[main_key])
    ai_ok(recs, "recommendations")
    for r in recs["recommandations"][:3]:
        say(f"  #{r['offre']['id']} {r['offre']['titre']}: {r['score']:.1f} "
            f"(semantic {r['s_sem']:.2f}, skills {r['c_comp']:.0%}); has {r['competences_communes']}, "
            f"missing {r['competences_manquantes']}")
    top = recs["recommandations"][0]
    check(top["offre"]["id"] == offer_id, f"top recommendation is #{offer_id} ({top['score']:.1f})")
    check(bool(top["conseil"]), "'Pourquoi ?' explanation present")
    say(f"  Pourquoi ? {top['conseil']}")

    # 4 ---------------------------------------------------------------------------------
    step(4, f"CU13 + CU33 {main_name} opens the offer and applies with a CV and a cover letter; the others apply too")
    detail = api.get(f"/etudiant/offres/{offer_id}", tokens[main_key])
    check(detail["recevabilite"] == [] or detail["candidature_id"] is not None, "CU33 checks pass before applying")
    for key in STUDENTS:
        r = api.post("/etudiant/candidatures", tokens[key], expect=(201, 409), json={
            "offre_id": offer_id, "cv_id": cvs[key]["id"],
            "lettre_motivation": "Votre offre correspond à mon projet de fin d'études." if key == main_key else None})
        say(f"  {key.capitalize()}: " + (f"applied, match {r.json()['score_matching']}" if r.status_code == 201 else "already applied"))
    mine = api.get("/etudiant/candidatures", tokens[main_key])
    check(any(c["offre"]["id"] == offer_id for c in mine), f"{main_name}'s application listed with status " + mine[0]["statut"])

    # 5 ---------------------------------------------------------------------------------
    step(5, f"CU23 + CU24 The representative opens the applications sorted by score, shortlists {main_name}, plans an interview")
    ranked = api.get(f"/organisme/offres/{offer_id}/candidatures", rep)
    for c in ranked:
        say(f"  {c['rang']}. {c['etudiant']['prenom']} {c['etudiant']['nom']}: match {c['score_matching']}, "
            f"status {c['statut']}")
        ai_ok(c, f"match for {c['etudiant']['prenom']}")
    scores = [c["score_matching"] for c in ranked]
    check(scores == sorted(scores, reverse=True), "applications sorted by match score")
    best = ranked[0]
    check(best["etudiant"]["prenom"].lower() == main_key, f"{main_name} ranked first")
    detail = api.get(f"/organisme/candidatures/{best['id']}", rep)
    check(bool((detail["detail_matching"] or {}).get("explication")), "organisation-facing explanation present")
    pdf = api.c.get(f"/organisme/candidatures/{best['id']}/cv", headers=rep)
    check(pdf.status_code == 200 and pdf.content.startswith(b"%PDF"), f"candidate CV PDF downloadable ({len(pdf.content)} bytes)")
    c = api.post(f"/organisme/candidatures/{best['id']}/decision", rep, json={"decision": "PRESELECTIONNEE"}).json()
    check(c["statut"] == "PRESELECTIONNEE", f"{main_name} shortlisted")
    interview = api.post(f"/organisme/candidatures/{best['id']}/entretiens", rep, json={
        "date_heure": "2026-12-10T10:00:00+01:00", "lien": "https://meet.example.com/pfe-connect-demo",
        "commentaire": "30 minutes avec le responsable de l'équipe IA"}).json()
    check(interview["statut"] == "PLANIFIE", f"interview #{interview['id']} planned for {interview['date_heure']}")

    # 6 ---------------------------------------------------------------------------------
    step(6, f"CU27 + CU24 {main_name} reads the notifications and confirms the interview")
    notes = api.get("/notifications", tokens[main_key], params={"non_lues": True})
    for n in notes:
        say(f"  - [{n['type']}] {n['message']}")
    got = {n["type"] for n in notes}
    check({"PRESELECTION", "ENTRETIEN"} <= got, "shortlist and interview notifications received")
    conf = api.post(f"/etudiant/entretiens/{interview['id']}/confirmer", tokens[main_key]).json()
    check(conf["statut"] == "CONFIRME", "interview confirmed")
    api.post("/notifications/tout-lu", tokens[main_key])
    check(api.get("/notifications", rep)[0]["type"] == "ENTRETIEN", "representative notified of the confirmation")

    # 7 ---------------------------------------------------------------------------------
    step(7, "CU32 The administrator opens the indicators")
    stats = api.get("/admin/indicateurs", admin)
    for k in ("utilisateurs", "organismes", "offres", "candidatures", "entretiens"):
        say(f"  {k}: {stats[k]}")
    say(f"  average match {stats['score_matching_moyen']}")
    say(f"  most requested skills: {[(s['competence'], s['offres']) for s in stats['top_competences_demandees'][:5]]}")
    check(stats["organismes"].get("EN_ATTENTE_VERIFICATION", 0) == 0 and stats["offres"].get("PUBLIEE") == n_offers,
          "indicators consistent")

    print("\n" + ("DEMO SCENARIO OK" if not problems else f"{len(problems)} PROBLEM(S):\n  - " + "\n  - ".join(problems)))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
