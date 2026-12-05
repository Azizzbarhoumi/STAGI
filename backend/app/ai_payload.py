"""Build the exact JSON objects the AI module expects.

The AI replay cache answers only byte-identical inputs, so an offer must be sent with the same keys and
values as ``ai_module/data/offers.json`` (required skills in their stored order, city name).
"""
from __future__ import annotations

import hashlib
import json

from app.models import OffreStage


def offer_payload(offre: OffreStage) -> dict:
    return {
        "id": offre.id,
        "title": offre.titre,
        "description": offre.description,
        "duration_months": offre.duree,
        "city": offre.ville.nom if offre.ville else "",
        "required_skills": offre.libelles_competences,
    }


def offers_key(payloads: list[dict]) -> str:
    """Hash of an offer set (content included), to know when a cached result is stale."""
    ordered = sorted(payloads, key=lambda o: o["id"])
    return hashlib.sha256(json.dumps(ordered, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
