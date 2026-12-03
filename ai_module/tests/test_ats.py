"""The ATS report: weights, totals, modes, scanned cap, LLM fallbacks, suggestions."""
import json
from datetime import datetime
from pathlib import Path

import pytest

from app.ats import analyse_cv
from app.ats_engine.weights import load_weights, weights_hash
from app.providers.cache import CacheMissError
from app.schemas import Offer
from tests.ats_pdfs import SECTIONS, cv_pdf, replace_section
from tests.conftest import FakeProvider

VARIANTS = Path(__file__).resolve().parent.parent / "data" / "cvs" / "variants"
OFFER = Offer(id=1, title="Commercial AI agent (RAG)", description="RAG agent.", duration_months=6, city="Tunis",
              required_skills=["Python", "RAG", "LLM", "FastAPI", "Docker"])
JUDGE = json.dumps({"clarity": 7, "impact": 6})
NO_NEAR = json.dumps({"near_misses": []})


def router(near: str = NO_NEAR, judge: str = JUDGE, fail: set[str] = frozenset()):
    """Fake LLM: answers the near-miss and the judgment prompts, or raises CacheMissError."""
    def answer(messages):
        system = messages[0]["content"]
        if "applicant tracking system searched for" in system:
            if "near" in fail:
                raise CacheMissError("near")
            return near
        if "rate the bullet points" in system:
            if "judge" in fail:
                raise CacheMissError("judge")
            return judge
        raise AssertionError(f"unexpected prompt: {system[:60]}")
    return answer


def test_mode_blocks_sum_to_100() -> None:
    w = load_weights()
    assert sum(w["offer_mode"]["blocks"].values()) == 100
    assert sum(w["generic_mode"]["blocks"].values()) == 100
    assert sum(w["content"]["heuristics"].values()) == pytest.approx(1.0)


def test_bad_weights_file_is_rejected(tmp_path, monkeypatch) -> None:
    w = load_weights()
    w["offer_mode"]["blocks"]["parsing"] = 40
    bad = tmp_path / "w.yaml"
    bad.write_text(json.dumps(w), encoding="utf-8")  # JSON is valid YAML
    monkeypatch.setenv("ATS_WEIGHTS_FILE", str(bad))
    with pytest.raises(ValueError, match="offer_mode blocks must sum to 100"):
        load_weights()
    assert len(weights_hash()) == 12


def test_offer_mode_total_is_computed_by_code() -> None:
    fake = FakeProvider(router())
    r = analyse_cv(cv_pdf(), OFFER, provider=fake)
    assert r.mode == "offer" and set(r.subscores) == {"parsing", "keywords", "content"}
    assert r.max_points == {"parsing": 30, "keywords": 50, "content": 20}
    assert r.score_ats == round(sum(r.subscores.values()))
    assert all(r.subscores[k] <= r.max_points[k] for k in r.subscores)
    assert r.missing_keywords == ["Docker"] and r.near_misses == []
    assert isinstance(r.date_analyse, datetime) and r.notes == []
    assert r.ats_view.email == "test.student@example.com" and "skills" in r.ats_view.sections_found


def test_generic_mode() -> None:
    r = analyse_cv(cv_pdf(), provider=FakeProvider(router()))
    assert r.mode == "generic" and set(r.subscores) == {"parsing", "structure", "content"}
    assert r.max_points == {"parsing": 40, "structure": 30, "content": 30}
    assert r.keyword_hits == [] and r.missing_keywords == []


def test_llm_never_sets_the_total() -> None:
    low = analyse_cv(cv_pdf(), OFFER, provider=FakeProvider(router(judge='{"clarity": 0, "impact": 0}')))
    high = analyse_cv(cv_pdf(), OFFER, provider=FakeProvider(router(judge='{"clarity": 10, "impact": 10}')))
    assert low.subscores["parsing"] == high.subscores["parsing"]
    assert low.subscores["keywords"] == high.subscores["keywords"]
    assert high.subscores["content"] - low.subscores["content"] == pytest.approx(20 * 0.4, abs=0.1)


def test_near_miss_is_listed_but_not_counted() -> None:
    sections = replace_section(SECTIONS, "Compétences", new_lines=["Python, LLM, LangChain, FastAPI, FAISS"])
    sections = replace_section(sections, "Projets", new_lines=[
        "- Conçu un chatbot retrieval-based sur la documentation interne avec LangChain."])
    pdf = cv_pdf(sections)
    near = json.dumps({"near_misses": [{"skill": "RAG", "evidence": "chatbot retrieval-based sur la documentation"},
                                       {"skill": "Docker", "evidence": "conteneurisé avec Docker Swarm"}]})
    with_near = analyse_cv(pdf, OFFER, provider=FakeProvider(router(near=near)))
    without = analyse_cv(pdf, OFFER, provider=FakeProvider(router()))
    assert "RAG" in with_near.missing_keywords
    assert with_near.near_misses == ["RAG"]  # Docker evidence is not in the CV: dropped
    assert with_near.subscores == without.subscores
    assert any("« RAG »" in s and "terme exact" in s for s in with_near.suggestions)


def test_replay_miss_on_judgment_falls_back_to_heuristics() -> None:
    r = analyse_cv(cv_pdf(), OFFER, provider=FakeProvider(router(fail={"judge"})))
    ok = analyse_cv(cv_pdf(), OFFER, provider=FakeProvider(router()))
    assert any("heuristiques" in n for n in r.notes)
    assert r.subscores["parsing"] == ok.subscores["parsing"] and r.subscores["keywords"] == ok.subscores["keywords"]
    assert 0 < r.subscores["content"] <= 20


def test_replay_miss_on_near_misses_returns_empty_list_and_note() -> None:
    r = analyse_cv(cv_pdf(), OFFER, lang="en", provider=FakeProvider(router(fail={"near"})))
    assert r.near_misses == [] and r.missing_keywords == ["Docker"]
    assert r.notes == ["Near-miss search unavailable (AI_MODE=replay, not in the cache)."]


def test_scanned_cv_is_capped_without_calling_the_llm() -> None:
    fake = FakeProvider(router())
    r = analyse_cv((VARIANTS / "scanned.pdf").read_bytes(), OFFER, provider=fake)
    assert r.score_ats <= load_weights()["parsing"]["scanned_total_cap"]
    assert r.parsing_issues[0].severity == "critical" and fake.chat_calls == []
    assert any("10" in n for n in r.notes)


def test_stuffed_cv_scores_below_clean() -> None:
    fake = FakeProvider(router())
    clean = analyse_cv((VARIANTS / "clean.pdf").read_bytes(), OFFER, provider=fake)
    stuffed = analyse_cv((VARIANTS / "keyword_stuffed.pdf").read_bytes(), OFFER, provider=fake)
    assert stuffed.subscores["keywords"] < clean.subscores["keywords"]
    assert any("bourrage" in s for s in stuffed.suggestions)


def test_suggestions_come_from_issues_and_are_capped() -> None:
    sections = replace_section(replace_section(SECTIONS, "Formation", "Mon parcours"), "Compétences", "Outils")
    r = analyse_cv(cv_pdf(sections, contact="Tunis"), OFFER, provider=FakeProvider(router()))
    assert 1 <= len(r.suggestions) <= 5 and len(set(r.suggestions)) == len(r.suggestions)
    assert r.suggestions[0] == "Ajoutez une adresse email sous votre nom."  # the largest penalty first
    assert {i.category for i in r.parsing_issues} >= {"contact", "headings"}
    assert all(i.fix for i in r.parsing_issues)


def test_english_texts() -> None:
    r = analyse_cv(cv_pdf(contact="Tunis"), OFFER, lang="en", provider=FakeProvider(router()))
    assert "No email address found." in [i.message for i in r.parsing_issues]
    with pytest.raises(ValueError):
        analyse_cv(cv_pdf(), lang="de", provider=FakeProvider(router()))
