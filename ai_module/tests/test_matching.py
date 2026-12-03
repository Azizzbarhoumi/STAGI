import pytest

from app.matching import match, recommend, rescale_cosine, skill_overlap
from app.providers.base import LLMProvider
from app.schemas import Offer
from tests.conftest import FakeProvider


class FixedCosine(LLMProvider):
    """Embeddings whose cosine with the first text is a chosen value."""

    chat_model = embed_model = "fixed"

    def __init__(self, cos: float) -> None:
        self.cos = cos

    def chat_json(self, messages):  # pragma: no cover - not used
        raise AssertionError

    def embed(self, texts):
        other = [self.cos, (1 - self.cos**2) ** 0.5]
        return [[1.0, 0.0]] + [other for _ in texts[1:]]


def _offer(required: list[str], oid: int = 1) -> Offer:
    return Offer(id=oid, title="Stage", description="Description", duration_months=6, city="Tunis",
                 required_skills=required)


def test_c_comp_with_required_skills() -> None:
    c_comp, matching, missing = skill_overlap(["python", "ML", "Docker"], ["Python", "Machine learning", "SQL", "Airflow"])
    assert c_comp == 0.5
    assert matching == ["Python", "Machine learning"]
    assert missing == ["SQL", "Airflow"]


def test_c_comp_without_required_skills_is_zero() -> None:
    assert skill_overlap(["Python"], []) == (0.0, [], [])
    result = match("cv", ["Python"], _offer([]), provider=FixedCosine(0.8))
    assert result.c_comp == 0.0 and result.matching_skills == [] and result.missing_skills == []


@pytest.mark.parametrize("cos", [-1.0, 0.0, 0.3, 0.65, 0.75, 0.85, 0.99, 1.0])
@pytest.mark.parametrize("skills", [[], ["Python"], ["Python", "SQL"]])
def test_score_bounds(cos: float, skills: list[str]) -> None:
    r = match("cv", skills, _offer(["Python", "SQL"]), provider=FixedCosine(cos))
    assert 0 <= r.score <= 100 and 0 <= r.s_sem <= 1 and 0 <= r.c_comp <= 1


def test_extremes() -> None:
    assert match("cv", ["Python"], _offer(["Python"]), provider=FixedCosine(1.0)).score == 100.0
    assert match("cv", [], _offer(["Python"]), provider=FixedCosine(0.0)).score == 0.0


def test_formula_and_weights(monkeypatch: pytest.MonkeyPatch) -> None:
    cos = 0.75  # midpoint of the default band [0.65, 0.85] -> s_sem = 0.5
    r = match("cv", ["Python"], _offer(["Python", "SQL"]), provider=FixedCosine(cos))
    assert r.s_sem == pytest.approx(0.5)
    assert r.score == pytest.approx(100 * (0.6 * 0.5 + 0.4 * 0.5))
    monkeypatch.setenv("MATCH_W_SEM", "0.0")
    monkeypatch.setenv("MATCH_W_COMP", "1.0")
    assert match("cv", ["Python"], _offer(["Python", "SQL"]), provider=FixedCosine(cos)).score == 50.0


def test_rescale_is_clipped() -> None:
    assert rescale_cosine(0.1) == 0.0
    assert rescale_cosine(0.95) == 1.0


def test_recommend_sorted_desc(offers: list[Offer]) -> None:
    fake = FakeProvider()
    cv = "Python RAG LLM FastAPI LangChain vector database retrieval assistant"
    results = recommend(cv, ["Python", "RAG", "LLM", "FastAPI", "Vector databases"], offers, provider=fake)
    scores = [r.score for r in results]
    assert scores == sorted(scores, reverse=True)
    assert {r.offer_id for r in results} == {o.id for o in offers}
    assert results[0].offer_id == 1
    assert len(fake.embed_calls) == 1  # CV + all offers in one batch


def test_recommend_empty() -> None:
    assert recommend("cv", [], [], provider=FakeProvider()) == []
