"""Endpoint tests with the fake provider injected in place of Mistral."""
import json

import pytest
from fastapi.testclient import TestClient

import app.providers as providers
from app.main import app
from tests.conftest import FakeProvider

from pathlib import Path

from app.ats_engine.weights import weights_hash

VARIANTS = Path(__file__).resolve().parent.parent / "data" / "cvs" / "variants"


def _router(messages):
    system = messages[0]["content"]
    if "applicant tracking system searched for" in system:
        return json.dumps({"near_misses": []})
    if "You check a CV for an applicant tracking system" in system:
        return json.dumps({"projects": [], "profile_target": {"ok": False, "quote": ""}, "spelling_errors": []})
    if "closed list" in system:
        return json.dumps({"skills": []})
    return json.dumps({"text": "Le candidat maîtrise **Python**. Il manque Docker. Question : comment ?"})


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    fake = FakeProvider(_router)
    monkeypatch.setattr(providers, "get_provider", lambda: fake)
    return TestClient(app)


def test_health(client: TestClient) -> None:
    body = client.get("/ai/health").json()
    assert body["mode"] == "live" and body["chat_model"] and body["embed_model"]
    assert body["ats_weights_hash"] == weights_hash() and len(body["ats_weights_hash"]) == 12


def test_analyse_valid_pdf(client: TestClient, sami_pdf: bytes) -> None:
    r = client.post("/ai/cv/analyse", files={"file": ("cv.pdf", sami_pdf, "application/pdf")})
    assert r.status_code == 200
    body = r.json()
    assert "RAG" in body["skills"] and body["text"]
    analysis = body["analysis"]
    assert analysis["mode"] == "generic" and analysis["label"] in ("poor", "needs_work", "good", "strong")
    assert analysis["score_ats"] == round(sum(b["earned"] for b in analysis["blocks"].values()))
    assert analysis["subscores"] == {b: v["earned"] for b, v in analysis["blocks"].items()}
    item = analysis["items"][0]
    assert set(item) == {"block", "id", "label", "earned", "max", "how_checked", "evidence", "fix"}
    assert set(analysis["criteres"]) == {"structure", "clarte", "mots_cles", "impact", "completude"}
    assert analysis["issues"] == analysis["parsing_issues"] and len(analysis["suggestions"]) <= 5
    assert analysis["ats_view"]["name"] == "Sami Ben Salah"


def test_analyse_with_offer(client: TestClient, sami_pdf: bytes, offers) -> None:
    r = client.post("/ai/cv/analyse", files={"file": ("cv.pdf", sami_pdf, "application/pdf")},
                    data={"offer": offers[0].model_dump_json()}, params={"lang": "en"})
    assert r.status_code == 200
    analysis = r.json()["analysis"]
    assert analysis["mode"] == "offer" and set(analysis["subscores"]) == {"parsing", "content", "skills"}
    assert {h["skill"] for h in analysis["keyword_hits"]} == set(offers[0].required_skills)


def test_analyse_bad_offer_json_returns_422(client: TestClient, sami_pdf: bytes) -> None:
    r = client.post("/ai/cv/analyse", files={"file": ("cv.pdf", sami_pdf, "application/pdf")},
                    data={"offer": '{"id": 1}'})
    assert r.status_code == 422 and "Invalid offer" in r.json()["detail"]


def test_scanned_pdf_gets_a_capped_report(client: TestClient) -> None:
    scanned = (VARIANTS / "scanned.pdf").read_bytes()
    r = client.post("/ai/cv/analyse", files={"file": ("cv.pdf", scanned, "application/pdf")})
    assert r.status_code == 200
    body = r.json()
    assert body["skills"] == [] and body["analysis"]["score_ats"] <= 10
    assert body["analysis"]["parsing_issues"][0]["severity"] == "critical"


def test_analyse_invalid_pdf_returns_422(client: TestClient) -> None:
    r = client.post("/ai/cv/analyse", files={"file": ("cv.pdf", b"not a pdf", "application/pdf")})
    assert r.status_code == 422
    assert "cannot be opened" in r.json()["detail"]


def test_match_recommend_explain(client: TestClient, offers) -> None:
    payload = {"cv_text": "Python RAG LLM FastAPI", "cv_skills": ["Python", "RAG"]}
    offer = offers[0].model_dump()
    m = client.post("/ai/match", json=payload | {"offer": offer})
    assert m.status_code == 200 and m.json()["matching_skills"] == ["Python", "RAG"]
    recs = client.post("/ai/recommendations", json=payload | {"offers": [o.model_dump() for o in offers]}).json()
    assert [r["score"] for r in recs] == sorted((r["score"] for r in recs), reverse=True)
    for audience in ("company", "student"):
        e = client.post("/ai/explain", json={"match": m.json(), "cv_text": payload["cv_text"], "offer": offer,
                                            "audience": audience, "lang": "fr"})
        assert e.status_code == 200
        assert "**" not in e.json()["text"]  # markdown stripped


def test_replay_miss_returns_503(monkeypatch: pytest.MonkeyPatch, offers) -> None:
    monkeypatch.setenv("AI_MODE", "replay")
    client = TestClient(app)
    r = client.post("/ai/match", json={"cv_text": "x", "cv_skills": [], "offer": offers[0].model_dump()})
    assert r.status_code == 503 and r.json()["error"] == "cache_miss"
