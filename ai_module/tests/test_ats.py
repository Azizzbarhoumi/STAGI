import json
from datetime import date

import pytest

from app.ats import analyse_cv
from app.providers.base import LLMOutputError
from tests.conftest import FakeProvider

CV = "Sami Ben Salah. Formation, Expérience, Projets RAG avec LangChain et FastAPI. " * 5
CRIT = {"structure": 18, "clarte": 15, "mots_cles": 17, "impact": 16, "completude": 16}
VALID = json.dumps({
    "criteres": CRIT,
    "points_forts": ["Sections standard", "Résultats chiffrés"],
    "competences_manquantes": ["Docker"],
    "suggestions": ["Ajouter un chiffre au projet RAG"],
})


def test_valid_json() -> None:
    fake = FakeProvider([VALID])
    report = analyse_cv(CV, lang="fr", provider=fake)
    assert report.score_ats == 82  # sum of the five criteria, computed by code
    assert report.criteres.impact == 16
    assert report.date_analyse == date.today()
    assert len(fake.chat_calls) == 1
    assert "French" in fake.chat_calls[0][0]["content"]


def test_lang_en_changes_prompt() -> None:
    fake = FakeProvider([VALID])
    analyse_cv(CV, lang="en", provider=fake)
    assert "Write every text field in English" in fake.chat_calls[0][0]["content"]


def test_invalid_json_then_successful_retry() -> None:
    fake = FakeProvider(["this is not json {", VALID])
    report = analyse_cv(CV, provider=fake)
    assert report.score_ats == 82
    assert len(fake.chat_calls) == 2
    retry = fake.chat_calls[1]
    assert retry[-2] == {"role": "assistant", "content": "this is not json {"}
    assert "not valid" in retry[-1]["content"]


def test_schema_violation_triggers_retry() -> None:
    bad = json.dumps({"criteres": CRIT | {"impact": 35}, "points_forts": [], "competences_manquantes": [], "suggestions": ["x"]})
    fake = FakeProvider([bad, VALID])
    assert analyse_cv(CV, provider=fake).score_ats == 82


def test_invalid_twice_raises_clear_error() -> None:
    fake = FakeProvider(["nope", '{"criteres": {"structure": "high"}}'])
    with pytest.raises(LLMOutputError, match="invalid JSON for ATSLLMOutput twice"):
        analyse_cv(CV, provider=fake)
    assert len(fake.chat_calls) == 2


def test_code_fences_are_accepted() -> None:
    fake = FakeProvider([f"```json\n{VALID}\n```"])
    assert analyse_cv(CV, provider=fake).score_ats == 82


def test_suggestions_capped_at_five() -> None:
    payload = json.loads(VALID) | {"suggestions": [f"s{i}" for i in range(8)]}
    report = analyse_cv(CV, provider=FakeProvider([json.dumps(payload)]))
    assert report.suggestions == ["s0", "s1", "s2", "s3", "s4"]


def test_bad_lang_rejected() -> None:
    with pytest.raises(ValueError):
        analyse_cv(CV, lang="de", provider=FakeProvider([VALID]))
