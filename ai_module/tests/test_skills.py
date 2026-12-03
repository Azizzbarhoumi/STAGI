import json

import pytest

from app.skills import extract_skills, match_skills, normalize_label, reference_labels
from tests.conftest import FakeProvider

NO_EXTRA = json.dumps({"skills": []})


def test_reference_list_has_60_unique_skills() -> None:
    labels = reference_labels()
    assert len(labels) == 60 and len(set(labels)) == 60


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Projet en apprentissage automatique", "Machine learning"),
        ("Modèles ML supervisés", "Machine learning"),
        ("sklearn et Postgres", "Scikit-learn"),
        ("sklearn et Postgres", "PostgreSQL"),
        ("traitement du langage naturel", "NLP"),
        ("index FAISS", "Vector databases"),
        ("ReactJS front-end", "React"),
    ],
)
def test_aliases(text: str, expected: str) -> None:
    assert expected in match_skills(text)


@pytest.mark.parametrize(
    ("text", "absent"),
    [
        ("Docker and Kubernetes", "C"),        # C inside Docker
        ("C++ developer", "C"),                 # C is not C++
        ("C# and Objective-C", "C"),
        ("C'est un projet", "C"),               # French elision
        ("JavaScript only", "Java"),
        ("able to react quickly", "React"),     # React is case-sensitive
        ("un tableau de bord", "Tableau"),      # the French word is not the BI tool
        ("CI/CD pipelines", "C"),
    ],
)
def test_word_boundaries(text: str, absent: str) -> None:
    assert absent not in match_skills(text)


def test_c_and_cpp_together() -> None:
    found = match_skills("Langages : C/C++, Python.")
    assert {"C", "C++", "Python"} <= set(found)


def test_normalize_label() -> None:
    assert normalize_label("machine learning") == "Machine learning"
    assert normalize_label("ML") == "Machine learning"
    assert normalize_label("Blockchain") is None


def test_llm_pass_adds_missed_skill_with_evidence() -> None:
    text = "Built a dashboard with Microsoft Power Query and DAX for the sales team. " * 5
    fake = FakeProvider([json.dumps({"skills": [{"label": "Power BI", "evidence": "Microsoft Power Query and DAX"}]})])
    assert "Power BI" in extract_skills(text, provider=fake)
    # the LLM is only offered labels that the regex pass missed
    assert "Power BI" in fake.chat_calls[0][1]["content"]


def test_llm_pass_rejects_labels_outside_the_list() -> None:
    text = "Experience with Python and blockchain smart contracts in Solidity. " * 5
    fake = FakeProvider([json.dumps({"skills": [
        {"label": "Blockchain", "evidence": "blockchain smart contracts"},
        {"label": "Solidity", "evidence": "in Solidity"},
    ]})])
    assert extract_skills(text, provider=fake) == ["Python"]


def test_llm_pass_rejects_evidence_not_in_text() -> None:
    text = "People counting with OpenCV on a Jetson Nano. " * 5
    fake = FakeProvider([json.dumps({"skills": [{"label": "TensorFlow", "evidence": "trained with TensorFlow"}]})])
    assert "TensorFlow" not in extract_skills(text, provider=fake)


def test_llm_pass_does_not_duplicate() -> None:
    fake = FakeProvider([json.dumps({"skills": [{"label": "Python", "evidence": "Python"}]})])
    assert extract_skills("Python, Python and Python", provider=fake).count("Python") == 1
