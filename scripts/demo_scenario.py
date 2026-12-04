"""Play the STAGI demo scenario end to end through the HTTP API (no UI).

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

ADMIN = ("admin@stagi.example.com", "Admin123!")
# Per dataset: the pending company (it publishes the demo offer), the demo offer, the students
# (the first one is the main student, all of them apply) and the offers visible at the end.
DEMO_V1 = {
    "cvs": DATA / "cvs",
    "company": ("Atlas AI Labs", "rh@atlas-ai.example.com", "Entreprise123!"),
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
        "company": ("Lexia Legal AI", "rh@lexia-legal.example.com", "Entreprise123!"),  # backend app/seed.py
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
    company_name, *ATLAS = prof["company"]
    main_key, *others = list(STUDENTS)
    main_name = main_key.capitalize()
    n_offers = len(prof["offer_ids"])

    health = api.get("/health")
    print(f"API {args.api}: {health}")
    check(health["ia"].get("disponible", False), "AI module reachable")

    # 1 ---------------------------------------------------------------------------------
    step(1, "Administrator validates the pending company; the company is notified")
    admin = api.login(*ADMIN)
    pending = api.get("/admin/entreprises", admin, params={"statut": "en_attente"})
    say(f"  pending companies: {[e['nom'] for e in pending]}")
    atlas_id = next((e["id"] for e in api.get("/admin/entreprises", admin) if e["nom"] == company_name), None)
    if pending:
        ent = api.post(f"/admin/entreprises/{atlas_id}/valider", admin).json()
        check(ent["statut"] == "validee", f"{company_name} validated")
    else:
        say("  (already validated: database not freshly seeded)")
    atlas = api.login(*ATLAS)
    notes = api.get("/notifications", atlas)
    check(any(n["type"] == "entreprise_validee" for n in notes), "company notified: " + (notes[0]["message"] if notes else "-"))

    # 2 ---------------------------------------------------------------------------------
    step(2, f"Company publishes the offer '{OFFER_TITLE}'")
    offer = next(o for o in api.get("/entreprise/offres", atlas) if o["titre"] == OFFER_TITLE)
    say(f"  offer #{offer['id']} status before: {offer['statut']}")
    offer = api.post(f"/entreprise/offres/{offer['id']}/publier", atlas).json()
    check(offer["statut"] == "publiee", f"offer #{offer['id']} published")
    visible = [o["id"] for o in api.get("/offres")]
    check(sorted(visible) == prof["offer_ids"], f"{n_offers} published offers visible to students: {visible}")
    offer_id = offer["id"]

    # 3 ---------------------------------------------------------------------------------
    step(3, "Student logs in, uploads the CV, sees the ATS score, checklist and plan")
    tokens = {k: api.login(e, pw) for k, (e, pw, _) in STUDENTS.items()}
    cvs = {}
    for key, (_, _, pdf) in STUDENTS.items():
        existing = api.c.get("/etudiant/cv", headers=tokens[key])
        if existing.status_code == 200:
            cvs[key] = existing.json()
            continue
        cvs[key] = api.post("/etudiant/cv", tokens[key],
                            files={"file": (pdf, (CVS / pdf).read_bytes(), "application/pdf")}).json()
    cv = cvs[main_key]
    ai_ok(cv, f"{main_name}'s CV analysis")
    a = cv["analyse"] or {}
    if a:
        say(f"  ATS score {a['score_ats']}/100 ({a['label']}); blocks: "
            + ", ".join(f"{k} {v['earned']:g}/{v['max']:g}" for k, v in a["blocs"].items()))
        say(f"  skills detected: {', '.join(cv['competences'])}")
        say("  points lost (biggest first):")
        for it in a["points_perdus"][:5]:
            say(f"    - {it['label']}: {it['earned']:g}/{it['max']:g} -> {it['fix']}")
        plan = a["plan"]
        say(f"  improvement plan: {plan['potential_label']} ({plan['disclaimer']})")
        for s in plan["steps"]:
            say(f"    +{s['points_gain']:g} [{s['effort']}] {s['action']}")
            if s.get("example"):
                say(f"        e.g. '{s['example']['original'][:60]}' -> '{s['example']['suggested'][:60]}'")
        view = a["rapport"]["ats_view"]
        say(f"  what the ATS sees: name={view['name']}, email={view['email']}, sections={view['sections_found']}, "
            f"{view['experience_count']} experience / {view['project_count']} project entries, columns={view['columns']}")
        check(not a["rapport"]["notes"] and not plan["notes"], "ATS report and plan complete (no degraded step)")
    for key in others:
        ai_ok(cvs[key], f"{key.capitalize()}'s CV analysis")
        say(f"  {key.capitalize()}: ATS {cvs[key]['analyse']['score_ats'] if cvs[key]['analyse'] else '-'}")

    # 4 ---------------------------------------------------------------------------------
    step(4, "The offer is at the top of the student's recommendations")
    recs = api.get("/etudiant/recommandations", tokens[main_key])
    ai_ok(recs, "recommendations")
    for r in recs["recommandations"][:3]:
        say(f"  #{r['offre']['id']} {r['offre']['titre']}: {r['score']:.1f} "
            f"(semantic {r['s_sem']:.2f}, skills {r['c_comp']:.0%}); has {r['competences_communes']}, "
            f"missing {r['competences_manquantes']}")
    top = recs["recommandations"][0]
    check(top["offre"]["id"] == offer_id, f"top recommendation is #{offer_id} ({top['score']:.1f})")
    check(bool(top["conseil"]), "student advice present")
    say(f"  advice: {top['conseil']}")
    gaps = api.get("/etudiant/competences-a-travailler", tokens[main_key])
    ai_ok(gaps, "skills to work on")
    if gaps["lacunes"]:
        for g in gaps["lacunes"]["gaps"][:3]:
            say(f"  learn {g['skill']}: +{g['score_gain']:g} match on {g['offers_affected']} offer(s) -> {g['how_to_learn']}")
        check(not gaps["lacunes"]["notes"], "skill gaps complete (learning tips present)")

    # 5 ---------------------------------------------------------------------------------
    step(5, f"Student applies (the other {len(others)} demo students apply too, for the ranking)")
    for key in STUDENTS:
        r = api.post("/etudiant/candidatures", tokens[key], expect=(201, 409), json={"offre_id": offer_id})
        say(f"  {key.capitalize()}: " + (f"applied, match {r.json()['score_matching']}" if r.status_code == 201 else "already applied"))
    mine = api.get("/etudiant/candidatures", tokens[main_key])
    check(any(c["offre"]["id"] == offer_id for c in mine), f"{main_name}'s application listed with status " + mine[0]["statut"])

    # 6 ---------------------------------------------------------------------------------
    step(6, "Company opens the ranked applications, reads the CV and explanation, shortlists, schedules an interview")
    ranked = api.get(f"/entreprise/offres/{offer_id}/candidatures", atlas)
    for c in ranked:
        say(f"  {c['rang']}. {c['etudiant']['prenom']} {c['etudiant']['nom']}: match {c['score_matching']}, "
            f"ATS {c['score_ats']}, status {c['statut']}")
        ai_ok(c, f"match + explanation for {c['etudiant']['prenom']}")
    scores = [c["score_matching"] for c in ranked]
    check(scores == sorted(scores, reverse=True), "applications sorted by match score")
    best = ranked[0]
    check(best["etudiant"]["prenom"].lower() == main_key, f"{main_name} ranked first")
    detail = api.get(f"/entreprise/candidatures/{best['id']}", atlas)
    m = detail["detail_matching"]["match"]
    say(f"  breakdown: semantic {m['s_sem']:.2f}, skills {m['c_comp']:.0%}, matching {m['matching_skills']}, "
        f"missing {m['missing_skills']}")
    say(f"  why this score: {detail['detail_matching']['explication']}")
    check(bool(detail["detail_matching"]["explication"]), "company-facing explanation present")
    pdf = api.c.get(f"/entreprise/candidatures/{best['id']}/cv", headers=atlas)
    check(pdf.status_code == 200 and pdf.content.startswith(b"%PDF"), f"candidate CV PDF downloadable ({len(pdf.content)} bytes)")
    check(len(detail["texte_cv"] or "") > 500, "CV text readable in the detail")
    api.post(f"/entreprise/candidatures/{best['id']}/statut", atlas, json={"statut": "preselectionnee"})
    interview = api.post(f"/entreprise/candidatures/{best['id']}/entretiens", atlas, json={
        "date_heure": "2026-12-10T10:00:00+01:00", "mode": "visio", "lieu": "https://meet.example.com/stagi-demo",
        "commentaire": "30 minutes with the AI team lead"}).json()
    check(interview["statut"] == "propose", f"interview #{interview['id']} proposed for {interview['date_heure']}")

    # 7 ---------------------------------------------------------------------------------
    step(7, "Student gets the notifications and confirms the interview")
    notes = api.get("/notifications", tokens[main_key], params={"non_lues": True})
    for n in notes:
        say(f"  - [{n['type']}] {n['message']}")
    got = {n["type"] for n in notes}
    check({"candidature_preselectionnee", "entretien_propose"} <= got, "shortlist and interview notifications received")
    conf = api.post(f"/etudiant/entretiens/{interview['id']}/confirmer", tokens[main_key]).json()
    check(conf["statut"] == "confirme", "interview confirmed")
    api.post("/notifications/tout-lu", tokens[main_key])
    check(api.get("/notifications", atlas)[0]["type"] == "entretien_confirme", "company notified of the confirmation")

    # 8 ---------------------------------------------------------------------------------
    step(8, "Administrator checks the statistics")
    stats = api.get("/admin/statistiques", admin)
    for k in ("utilisateurs", "entreprises", "offres", "candidatures", "entretiens"):
        say(f"  {k}: {stats[k]}")
    say(f"  CVs analysed: {stats['cvs_analyses']}, average ATS {stats['score_ats_moyen']}, "
        f"average match {stats['score_matching_moyen']}")
    say(f"  most requested skills: {[(s['competence'], s['offres']) for s in stats['top_competences_demandees'][:5]]}")
    check(stats["entreprises"].get("en_attente", 0) == 0 and stats["offres"].get("publiee") == n_offers, "statistics consistent")

    print("\n" + ("DEMO SCENARIO OK" if not problems else f"{len(problems)} PROBLEM(S):\n  - " + "\n  - ".join(problems)))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
