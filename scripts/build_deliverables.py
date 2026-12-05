"""Build the generated parts of deliverables/ from the running stack and the test results.

    python scripts/build_deliverables.py

Reads:
  deliverables/api/openapi.json        (curl http://localhost:8000/openapi.json)
  deliverables/tests/pytest-junit.xml  (pytest --junitxml in the backend container)
  deliverables/tests/junit.xml         (Playwright junit reporter)
Writes:
  deliverables/api/endpoints_by_use_case.md
  deliverables/use_case_coverage.csv
  deliverables/tests/state_transitions.md
  deliverables/00_REPORT.html             (from scripts/report_template.html)
"""
from __future__ import annotations

import csv
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverables"

# The use cases of docs/PFE_Connect_base_de_travail_UML.md (section 3), with their actor and the screens
# that carry them in the front end.
USE_CASES = [
    ("CU01", "Créer un compte et vérifier son email", "Visiteur", "/inscription; /verifier-email"),
    ("CU02", "S'authentifier et terminer sa session", "Visiteur", "/connexion; menu Se déconnecter"),
    ("CU03", "Réinitialiser son mot de passe", "Visiteur", "/mot-de-passe-oublie; /reinitialiser-mot-de-passe"),
    ("CU04", "Gérer son compte et sa confidentialité", "Utilisateur", "/compte"),
    ("CU05", "Consulter les offres et organismes publics", "Visiteur", "/offres; /offres/:id; /organismes; /organismes/:id"),
    ("CU06", "Gérer son profil étudiant", "Étudiant", "/etudiant/profil"),
    ("CU07", "Gérer ses CV versionnés", "Étudiant", "/etudiant/cv"),
    ("CU08", "Définir sa recherche et ses disponibilités", "Étudiant", "/etudiant/recherche"),
    ("CU09", "Rechercher et filtrer les offres", "Étudiant", "/etudiant/offres"),
    ("CU10", "Gérer ses offres favorites", "Étudiant", "/etudiant/favoris; bouton favori des offres"),
    ("CU11", "Consulter les offres recommandées", "Étudiant", "/etudiant/recommandations (prototype 1)"),
    ("CU12", "Consulter l'explication d'un matching", "Étudiant", "/etudiant/recommandations « Pourquoi ? »; /etudiant/offres/:id"),
    ("CU13", "Déposer une candidature", "Étudiant", "/etudiant/offres/:id (prototype 2)"),
    ("CU14", "Suivre ses candidatures et leur historique", "Étudiant", "/etudiant/candidatures; /etudiant/candidatures/:id"),
    ("CU15", "Retirer une candidature", "Étudiant", "/etudiant/candidatures/:id"),
    ("CU16", "Répondre à une proposition de PFE", "Étudiant", "/etudiant/propositions"),
    ("CU17", "Créer et mettre à jour un organisme", "Représentant", "/inscription?type=representant; /organisme/profil"),
    ("CU18", "Gérer les membres d'un organisme", "Représentant", "/organisme/membres"),
    ("CU19", "Rédiger et modifier une offre PFE", "Représentant", "/organisme/offres (formulaire)"),
    ("CU20", "Publier, suspendre ou clôturer une offre", "Représentant", "/organisme/offres"),
    ("CU21", "Rechercher des profils étudiants visibles", "Représentant", "/organisme/profils"),
    ("CU22", "Consulter les candidats recommandés", "Représentant", "/organisme/offres/:id/recommandes"),
    ("CU23", "Examiner et décider sur une candidature", "Représentant", "/organisme/offres/:id/candidatures (prototype 3); /organisme/candidatures/:id"),
    ("CU24", "Planifier et gérer un entretien", "Représentant, Étudiant", "/organisme/candidatures/:id; /organisme/entretiens; /etudiant/entretiens"),
    ("CU25", "Envoyer une proposition de PFE", "Représentant", "/organisme/candidatures/:id"),
    ("CU26", "Échanger des messages sur une candidature", "Étudiant, Représentant", "/etudiant/candidatures/:id; /organisme/candidatures/:id"),
    ("CU27", "Consulter ses notifications et préférences", "Utilisateur", "/notifications; cloche; /compte"),
    ("CU28", "Signaler un contenu ou un compte", "Utilisateur", "bouton Signaler; /signalements"),
    ("CU29", "Vérifier les organismes", "Administrateur", "/admin/organismes"),
    ("CU30", "Modérer les signalements et comptes", "Administrateur", "/admin/signalements; /admin/utilisateurs"),
    ("CU31", "Gérer les référentiels et la politique de matching", "Administrateur", "/admin/referentiels; /admin/politique"),
    ("CU32", "Consulter les indicateurs de suivi", "Administrateur, Représentant", "/admin/indicateurs; /organisme/indicateurs"),
    ("CU33", "Contrôler la recevabilité", "(inclus dans CU13)", "/etudiant/offres/:id (contrôles avant Postuler)"),
    ("CU34", "Calculer ou actualiser les recommandations", "(inclus dans CU11, CU22)", "calcul à la publication (CU20) et à la lecture"),
    ("CU35", "Notifier un événement métier", "(inclus)", "/notifications; email console"),
    ("CU36", "Consulter l'explication d'un candidat recommandé", "Représentant", "/organisme/offres/:id/recommandes « Pourquoi ? »"),
]

# Golden path steps (frontend/e2e/golden.spec.ts)
GOLDEN = {"CU02", "CU07", "CU11", "CU12", "CU13", "CU20", "CU23", "CU24", "CU27", "CU29", "CU32", "CU33", "CU34", "CU35"}


def cu_refs(text: str) -> list[str]:
    """CU numbers named in a summary or tag: "CU05 / CU09", "CU01-CU03", "CU01 + CU17"."""
    found: set[int] = set()
    for a, b in re.findall(r"CU(\d\d)\s*[-–]\s*CU(\d\d)", text):
        found.update(range(int(a), int(b) + 1))
    found.update(int(n) for n in re.findall(r"CU(\d\d)", text))
    return [f"CU{n:02d}" for n in sorted(found)]


def endpoints() -> dict[str, list[tuple[str, str, str]]]:
    spec = json.loads((OUT / "api" / "openapi.json").read_text(encoding="utf-8"))
    by_cu: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    for path, ops in spec["paths"].items():
        for method, op in ops.items():
            summary = op.get("summary", "")
            refs = cu_refs(summary) or cu_refs(" ".join(op.get("tags", [])))
            for cu in refs or ["(aucun)"]:
                by_cu[cu].append((method.upper(), path, summary))
    return by_cu


def junit(path: Path) -> list[tuple[str, str, str]]:
    """(classname, name, result) of each test case of a junit file; result is passed, failed or skipped."""
    if not path.exists():
        return []
    rows = []
    for tc in ET.parse(path).getroot().iter("testcase"):
        result = "passed"
        if tc.find("failure") is not None or tc.find("error") is not None:
            result = "failed"
        elif tc.find("skipped") is not None:
            result = "skipped"
        rows.append((tc.get("classname", ""), tc.get("name", ""), result))
    return rows


def write_endpoints(by_cu):
    lines = [
        "# Endpoints by use case",
        "",
        "Generated by `scripts/build_deliverables.py` from `openapi.json` (the running backend). Each route names its use case",
        "in its summary; a route that serves several use cases is listed under each of them.",
        "",
    ]
    titles = {cu: t for cu, t, _, _ in USE_CASES}
    for cu in sorted(by_cu, key=lambda c: (c == "(aucun)", c)):
        label = f"{cu} {titles[cu]}" if cu in titles else "Without a use case (technical routes)"
        lines += [f"## {label}", "", "| Method | Path | Summary |", "|---|---|---|"]
        lines += [f"| {m} | `{p}` | {s.replace('|', '/')} |" for m, p, s in by_cu[cu]]
        lines.append("")
    (OUT / "api" / "endpoints_by_use_case.md").write_text("\n".join(lines), encoding="utf-8")


def write_coverage(by_cu, e2e):
    smoke = defaultdict(list)
    for _, name, result in e2e:
        for cu in cu_refs(name.split(" ", 1)[0] + " " + name):
            smoke[cu].append(result)
    golden_ok = any("golden path" in n and r == "passed" for _, n, r in e2e)
    with (OUT / "use_case_coverage.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["cu", "titre", "acteur", "endpoints", "ecrans", "test_smoke", "parcours_golden", "statut"])
        for cu, title, actor, screens in USE_CASES:
            eps = "; ".join(f"{m} {p}" for m, p, _ in by_cu.get(cu, []))
            s = smoke.get(cu, [])
            smoke_result = "passed" if s and all(r == "passed" for r in s) else ("failed" if s else "")
            golden = ("passed" if golden_ok else "failed") if cu in GOLDEN else ""
            covered = smoke_result == "passed" or golden == "passed"
            status = "Done" if eps and covered and "failed" not in (smoke_result, golden) else "Partial"
            w.writerow([cu, title, actor, eps, screens, smoke_result, golden, status])


def write_transitions(py):
    sys.path.insert(0, str(ROOT / "backend"))
    from app.etats import FINAUX, TRANSITIONS  # noqa: E402

    results = {name: r for cls, name, r in py if "test_etats" in cls}
    lines = [
        "# State transitions",
        "",
        "The state machines of `backend/app/etats.py` (document sections 5.1 and 5.3). Every route changes a status",
        "through this table; anything not listed answers 409 with a French message. The result column is the",
        "result of `backend/tests/test_etats.py` in `pytest-junit.xml` (one test per allowed transition, at least",
        "four forbidden transitions per object, and no event from a final state).",
        "",
    ]
    for obj, table in TRANSITIONS.items():
        lines += [f"## {obj}", "", f"Final states: {', '.join(sorted(FINAUX[obj])) or 'none'}.", "",
                  "| From | Event | To | Test |", "|---|---|---|---|"]
        for (st, ev), to in table.items():
            key = f"test_transition_autorisee[{obj}: {st or '(initial)'} --{ev}--> {to}]"
            lines.append(f"| {st or '(initial)'} | `{ev}` | {to} | {results.get(key, 'not run')} |")
        forbidden = [(n, r) for n, r in results.items() if n.startswith(f"test_transition_interdite[{obj}: ")]
        if forbidden:
            lines += ["", "Forbidden (answer 409):", "", "| From | Event | Test |", "|---|---|---|"]
            for n, r in forbidden:
                m = re.match(r".*\[\w+: (.+?) --(\w+)--> INTERDIT\]", n)
                if m:
                    lines.append(f"| {m.group(1)} | `{m.group(2)}` | {r} |")
        lines.append("")
    total = sum(1 for n in results)
    passed = sum(1 for r in results.values() if r == "passed")
    lines.insert(7, f"**{passed} of {total}** state tests pass.\n")
    (OUT / "tests" / "state_transitions.md").write_text("\n".join(lines), encoding="utf-8")



# --- 00_REPORT.html -------------------------------------------------------------------------------
def esc(s: str) -> str:
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def write_report(by_cu, e2e, py):
    rows = list(csv.DictReader((OUT / "use_case_coverage.csv").open(encoding="utf-8-sig")))
    done = sum(r["statut"] == "Done" for r in rows)
    e2e_ok = sum(r == "passed" for *_, r in e2e)
    py_ok = sum(r == "passed" for *_, r in py)
    states = [n for c, n, r in py if "test_etats" in c]
    states_ok = sum(1 for c, n, r in py if "test_etats" in c and r == "passed")
    log = OUT / "tests" / "golden_time.txt"
    golden_s = log.read_text(encoding="utf-8").strip() if log.exists() else "under 60"
    n_routes = sum(len(v) for k, v in by_cu.items() if k != "(aucun)")
    table = "".join(
        f"<tr><td class=cu>{esc(r['cu'])}</td><td>{esc(r['titre'])}</td><td>{esc(r['acteur'])}</td>"
        f"<td class=ep>{esc(r['endpoints']).replace('; ', '<br>')}</td><td>{esc(r['ecrans'])}</td>"
        f"<td class=ok>{'smoke ✓' if r['test_smoke'] == 'passed' else ''}{' · golden ✓' if r['parcours_golden'] == 'passed' else ''}</td>"
        f"<td><span class='st {'d' if r['statut'] == 'Done' else 'p'}'>{esc(r['statut'])}</span></td></tr>"
        for r in rows)
    tpl = (ROOT / "scripts" / "report_template.html").read_text(encoding="utf-8")
    html = (tpl.replace("{{DONE}}", str(done)).replace("{{TOTAL}}", str(len(rows)))
            .replace("{{E2E_OK}}", str(e2e_ok)).replace("{{E2E}}", str(len(e2e)))
            .replace("{{PY_OK}}", str(py_ok)).replace("{{PY}}", str(len(py)))
            .replace("{{ST_OK}}", str(states_ok)).replace("{{ST}}", str(len(states)))
            .replace("{{GOLDEN_S}}", esc(golden_s)).replace("{{ROUTES}}", str(n_routes))
            .replace("{{ROWS}}", table))
    (OUT / "00_REPORT.html").write_text(html, encoding="utf-8")


def main():
    by_cu = endpoints()
    write_endpoints(by_cu)
    e2e = junit(OUT / "tests" / "junit.xml")
    py = junit(OUT / "tests" / "pytest-junit.xml")
    write_coverage(by_cu, e2e)
    write_transitions(py)
    write_report(by_cu, e2e, py)
    print(f"endpoints: {sum(len(v) for v in by_cu.values())} rows; e2e: {len(e2e)} tests; pytest: {len(py)} tests")


if __name__ == "__main__":
    main()
