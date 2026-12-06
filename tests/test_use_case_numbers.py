"""The use case numbers named by the project are those of the final use case diagram (CU01 to CU52).

The list is ``backend/app/cas_utilisation.py`` (read by path: no backend package needed). This test fails when the
coverage page, the coverage CSV, a screen, an e2e test, a backend module, an API route of the generated OpenAPI
schema or a script names a number outside it, for example CU18, CU19 or CU20 which no longer exist.

Not checked: the group document (``docs/PFE_Connect_base_de_travail_UML.md``), the mapping table
(``docs/use_case_renumbering.md``) and the gap analysis written before the work (``deliverables/gap_analysis.md``),
which quote the first numbering on purpose.

    python -m pytest tests -q
"""
from __future__ import annotations

import csv
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CU = re.compile(r"\bCU(\d{2})\b")


def _liste():
    spec = importlib.util.spec_from_file_location("cas_utilisation", ROOT / "backend" / "app" / "cas_utilisation.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CAS = _liste()
NUMEROS: frozenset[str] = CAS.NUMEROS


def _inconnus(text: str) -> list[str]:
    return sorted({f"CU{n}" for n in CU.findall(text)} - NUMEROS)


def _fichiers() -> list[Path]:
    files = [ROOT / "docs" / "use_case_coverage.md", ROOT / "docs" / "login_flow.md", ROOT / "README.md",
             ROOT / "deliverables" / "README_demo.md", ROOT / "deliverables" / "use_case_coverage.csv",
             ROOT / "deliverables" / "api" / "endpoints_by_use_case.md", ROOT / "frontend" / "openapi.json",
             ROOT / "frontend" / "tour" / "tour.spec.ts"]
    for folder, patterns in ((ROOT / "frontend" / "src", ("*.ts", "*.tsx")), (ROOT / "frontend" / "e2e", ("*.ts",)),
                             (ROOT / "backend" / "app", ("*.py",)), (ROOT / "backend" / "tests", ("*.py",)),
                             (ROOT / "scripts", ("*.py", "*.html"))):
        for pattern in patterns:
            files += sorted(folder.rglob(pattern))
    return [f for f in files if f.exists()]


def test_la_liste_est_celle_du_diagramme_final():
    attendus = {f"CU{n:02d}" for n in range(1, 53)} - {"CU18", "CU19", "CU20"}
    assert NUMEROS == attendus
    assert {n for n, (_, _, dessine) in CAS.CAS.items() if not dessine} == {"CU33", "CU34", "CU35", "CU44"}


@pytest.mark.parametrize("path", _fichiers(), ids=lambda p: p.relative_to(ROOT).as_posix())
def test_aucun_numero_hors_liste(path: Path):
    assert _inconnus(path.read_text(encoding="utf-8")) == [], f"{path.relative_to(ROOT)} names a use case outside CU01-CU52"


def test_le_csv_de_couverture_liste_chaque_cas_une_fois():
    rows = list(csv.DictReader((ROOT / "deliverables" / "use_case_coverage.csv").open(encoding="utf-8-sig")))
    assert [r["cu"] for r in rows] == sorted(NUMEROS)
    assert all(r["titre"] == CAS.CAS[r["cu"]][0] for r in rows)


def test_chaque_route_metier_nomme_un_cas_de_la_liste():
    spec = json.loads((ROOT / "frontend" / "openapi.json").read_text(encoding="utf-8"))
    sans = []
    for path, ops in spec["paths"].items():
        for method, op in ops.items():
            text = op.get("summary", "") + " " + " ".join(op.get("tags", []))
            assert _inconnus(text) == [], f"{method.upper()} {path}: {text}"
            if not CU.search(text) and not path.startswith(("/health", "/ia")):
                sans.append(f"{method.upper()} {path}")
    assert sans == [], f"routes without a use case: {sans}"


def test_le_mapping_couvre_la_liste():
    mapping = (ROOT / "docs" / "use_case_renumbering.md").read_text(encoding="utf-8")
    finale = mapping.split("## The final list", 1)[1]
    assert {f"CU{n}" for n in CU.findall(finale)} >= NUMEROS
