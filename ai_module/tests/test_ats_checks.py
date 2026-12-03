import json

from app.ats import analyse_cv
from app.ats_checks import measure
from tests.conftest import DATA, FakeProvider
from app.pdf import extract_text

WEAK = """Karim
karim@example.com
A propos de moi
Etudiant motivé et dynamique.
Ce que j'ai fait
• Participation à un projet de données avec SQL.
• Aide sur un site web en React.
Outils
SQL, React, Word
"""
GENEROUS = json.dumps({
    "criteres": {"structure": 18, "clarte": 18, "mots_cles": 18, "impact": 18, "completude": 18},
    "points_forts": ["a"], "competences_manquantes": [], "suggestions": ["b"],
})


def test_measures_weak_cv() -> None:
    f = measure(WEAK)
    assert f.has_email and not f.has_phone and not f.has_link
    assert f.sections == []
    assert f.bullets == 2 and f.quantified_bullets == 0 and f.vague_bullets == 2
    assert {"motivé", "dynamique"} <= set(f.fillers)
    assert set(f.caps) == {"structure", "clarte", "mots_cles", "impact", "completude"}


def test_quantified_bullets_ignore_years_and_join_wrapped_lines() -> None:
    f = measure("Projets\n• Projet réalisé en 2024 avec une équipe\nde 5 personnes\n• Projet de 2023")
    assert f.bullets == 2 and f.quantified_bullets == 1


def test_caps_lower_a_generous_llm_score() -> None:
    report = analyse_cv(WEAK, provider=FakeProvider([GENEROUS]))
    assert report.score_ats < 40
    assert report.score_ats == sum(report.criteres.model_dump().values())
    assert report.controles  # the reasons are reported
    assert all(3 <= v <= 18 for v in report.criteres.model_dump().values())


def test_measured_facts_reach_the_prompt() -> None:
    fake = FakeProvider([GENEROUS])
    analyse_cv(WEAK, provider=fake)
    assert "Measured facts" in fake.chat_calls[0][1]["content"]


def test_test_cvs_rank_by_quality() -> None:
    caps = {}
    for name in ("sami_ben_salah", "yasmine_trabelsi", "karim_mansour"):
        f = measure(extract_text((DATA / "cvs" / f"{name}.pdf").read_bytes()).text)
        caps[name] = sum(f.caps.get(k, 20) for k in ("structure", "clarte", "mots_cles", "impact", "completude"))
    assert caps["sami_ben_salah"] > caps["yasmine_trabelsi"] > caps["karim_mansour"]
