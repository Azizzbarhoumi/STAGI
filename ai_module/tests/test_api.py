"""Endpoint tests with the fake provider injected in place of Mistral."""
import json

import pytest
from fastapi.testclient import TestClient

import app.providers as providers
from app.main import app
from tests.conftest import FakeProvider

ATS = json.dumps({"criteres": {"structure": 16, "clarte": 16, "mots_cles": 16, "impact": 16, "completude": 16}, "points_forts": ["a"], "competences_manquantes": [], "suggestions": ["b"]})


def _router(messages):
    system = messages[0]["content"]
    if "Applicant Tracking System" in system:
        return ATS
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


def test_analyse_valid_pdf(client: TestClient, sami_pdf: bytes) -> None:
    r = client.post("/ai/cv/analyse", files={"file": ("cv.pdf", sami_pdf, "application/pdf")})
    assert r.status_code == 200
    body = r.json()
    assert "RAG" in body["skills"] and body["text"]
    analysis = body["analysis"]
    assert analysis["score_ats"] == sum(analysis["criteres"].values()) <= 80  # caps can only lower it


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
