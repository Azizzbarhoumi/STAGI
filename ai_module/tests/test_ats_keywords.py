"""Block C: literal keyword matching, skills in context, title words, stuffing."""
from pathlib import Path

from app.ats_engine.keywords import count_skill, match_offer, stuffing_penalty
from app.ats_engine.layout import parse_layout
from app.ats_engine.weights import load_weights
from app.schemas import Offer
from tests.ats_pdfs import SECTIONS, cv_pdf, replace_section

VARIANTS = Path(__file__).resolve().parent.parent / "data" / "cvs" / "variants"
OFFER = Offer(id=1, title="Commercial AI agent (RAG)", description="RAG agent.", duration_months=6, city="Tunis",
              required_skills=["Python", "RAG", "LLM", "FastAPI", "Vector databases"])
MAX_REPEATS = load_weights()["stuffing"]["max_repeats"]


def test_alias_counts_as_literal_hit() -> None:
    assert count_skill("Embeddings stored in FAISS.", "Vector databases") == 1
    assert count_skill("built with large language models", "LLM") == 1
    assert count_skill("Python, python et PYTHON", "Python") == 3


def test_short_acronym_word_boundaries() -> None:
    assert count_skill("Docker, Docker Compose", "C") == 0
    assert count_skill("Programmation en langage C et C++", "C") == 1
    assert count_skill("Développement C, Python", "C") == 1


def test_synonym_is_not_a_literal_hit() -> None:
    assert count_skill("Built a retrieval-based chatbot over company documents", "RAG") == 0


def test_match_offer_hits_and_missing() -> None:
    res = match_offer(parse_layout(cv_pdf()), OFFER, MAX_REPEATS)
    assert [h.skill for h in res.hits] == ["Python", "RAG", "LLM", "FastAPI", "Vector databases"]
    assert res.missing == [] and res.hard_share == 1.0
    assert all(h.in_context for h in res.hits if h.skill != "LLM")  # LLM is only in the skills list
    assert next(h for h in res.hits if h.skill == "LLM").in_context is False


def test_skill_only_in_skills_list_is_not_in_context() -> None:
    sections = replace_section(SECTIONS, "Projets", new_lines=["- Conçu un assistant documentaire."])
    res = match_offer(parse_layout(cv_pdf(sections)), OFFER, MAX_REPEATS)
    assert next(h for h in res.hits if h.skill == "RAG").in_context is False


def test_title_words_match_literally() -> None:
    lay = parse_layout(cv_pdf())
    assert match_offer(lay, OFFER, MAX_REPEATS).title_share == 0  # "IA" is not "AI", no synonym map
    titled = OFFER.model_copy(update={"title": "Stagiaire IA générative"})
    assert match_offer(lay, titled, MAX_REPEATS).title_share == 1.0  # "stagiaire" is a stop word


def test_keyword_stuffing_is_penalised() -> None:
    w = load_weights()
    clean = match_offer(parse_layout((VARIANTS / "clean.pdf").read_bytes()), OFFER, MAX_REPEATS)
    stuffed = match_offer(parse_layout((VARIANTS / "keyword_stuffed.pdf").read_bytes()), OFFER, MAX_REPEATS)
    assert clean.stuffed == [] and stuffing_penalty(clean, w["stuffing"]) == 0
    assert {"Python", "RAG", "LLM", "FastAPI"} <= set(stuffed.stuffed)
    assert stuffing_penalty(stuffed, w["stuffing"]) == w["stuffing"]["max_penalty"]
