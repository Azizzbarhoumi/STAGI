"""Every business route of the API names its use case, and only numbers of the final diagram (CU01-CU52)."""
from __future__ import annotations

import re

from app.cas_utilisation import CAS, NUMEROS, titre
from app.main import app

CU = re.compile(r"\bCU(\d{2})\b")


def test_les_routes_ne_nomment_que_des_cas_de_la_liste():
    sans, inconnus = [], []
    for path, ops in app.openapi()["paths"].items():
        for method, op in ops.items():
            text = op.get("summary", "") + " " + " ".join(op.get("tags", []))
            found = {f"CU{n}" for n in CU.findall(text)}
            inconnus += [f"{method.upper()} {path}: {n}" for n in found - NUMEROS]
            if not found and not path.startswith(("/health", "/ia")):
                sans.append(f"{method.upper()} {path}")
    assert inconnus == [] and sans == []


def test_chaque_cas_dessine_a_au_moins_une_route():
    routes = " ".join(op.get("summary", "") + " " + " ".join(op.get("tags", []))
                      for ops in app.openapi()["paths"].values() for op in ops.values())
    nommes = {f"CU{n}" for n in CU.findall(routes)}
    dessines = {n for n, (_, _, d) in CAS.items() if d}
    assert sorted(dessines - nommes) == []


def test_titres_fr_en():
    assert titre("CU40") == "Choisir un créneau d'entretien" and titre("CU40", "en")
