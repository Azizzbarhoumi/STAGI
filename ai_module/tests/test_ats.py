"""The ATS checklist: code checks, quote verification, totals, modes, scanned cap, LLM fallbacks.

Every test is offline: the LLM is a FakeProvider that answers from a script.
"""
import json
from pathlib import Path

import pytest

from app.ats import analyse_cv
from app.ats_engine.checklist import banded
from app.ats_engine.content import is_action, is_quantified, numbers
from app.ats_engine.llm import line_break_artifact, normalize_quote, verified
from app.ats_engine.weights import load_weights, weights_hash
from app.providers.cache import CacheMissError
from app.schemas import Offer
from tests.ats_pdfs import CONTACT, SECTIONS, cv_pdf, replace_section
from tests.conftest import FakeProvider

VARIANTS = Path(__file__).resolve().parent.parent / "data" / "cvs" / "variants"
OFFER = Offer(id=1, title="Commercial AI agent (RAG)", description="RAG agent.", duration_months=6, city="Tunis",
              required_skills=["Python", "RAG", "LLM", "FastAPI", "Docker"])
NO_NEAR = json.dumps({"near_misses": []})
LLM_ITEMS = {"project_completeness", "specific_profile", "spelling"}


def answer(goal="Assistant documentaire", tech="pipeline RAG avec LangChain et FAISS",
           result="précision portée de 62 % à 81 %", target="orienté IA générative", errors=(), ok=True, **extra):
    """A checklist answer for the fixture CV. The default quotes are real substrings of it."""
    check = lambda q: {"ok": ok, "quote": q if ok else ""}  # noqa: E731
    return json.dumps({"projects": [{"name": "Assistant documentaire", "goal": check(goal),
                                     "technologies": check(tech), "result_or_role": check(result)}],
                       "profile_target": check(target),
                       "spelling_errors": [{"quote": q, "correction": c} for q, c in errors], **extra})


HONEST = answer()
NOTHING = answer(ok=False)
# Every check "passes" with invented quotes, plus scores the model has no business returning.
INFLATED = answer(goal="Led a team of 12 engineers to build a multi-agent platform",
                  tech="Kubernetes, Ray and PyTorch on 64 GPUs", result="cut costs by 90 % for 2 million users",
                  target="Senior machine learning engineer at a top AI lab",
                  score_ats=100, parsing=25, content=35, skills=40, total=100)


def router(check: str = HONEST, near: str = NO_NEAR, fail: set[str] = frozenset()):
    """Fake LLM: answers the checklist and near-miss prompts, or raises CacheMissError."""
    def reply(messages):
        system = messages[0]["content"]
        if "applicant tracking system searched for" in system:
            if "near" in fail:
                raise CacheMissError("near")
            return near
        if "You check a CV for an applicant tracking system" in system:
            if "check" in fail:
                raise CacheMissError("check")
            return check
        raise AssertionError(f"unexpected prompt: {system[:60]}")
    return reply


def run(pdf: bytes | None = None, offer: Offer | None = None, lang: str = "fr", **kw):
    return analyse_cv(pdf if pdf is not None else cv_pdf(), offer, lang=lang, provider=FakeProvider(router(**kw)))


def items(report) -> dict[str, float]:
    return {i.id: i.earned for i in report.items}


# ---- configuration ------------------------------------------------------------------------------
def test_weights_sum_to_100_and_items_to_their_block() -> None:
    w = load_weights()
    for mode in ("offer", "generic"):
        blocks = w["blocks"][mode]
        assert sum(blocks.values()) == 100
        assert sum(w["parsing"]["items"].values()) == blocks["parsing"]
        assert sum(w["content"]["items"].values()) == blocks["content"]
        assert sum(w["skills"][f"{mode}_items"].values()) == blocks["skills"]


def test_bad_checklist_file_is_rejected(tmp_path, monkeypatch) -> None:
    w = load_weights()
    w["parsing"]["items"]["single_column"] = 9
    bad = tmp_path / "c.yaml"
    bad.write_text(json.dumps(w), encoding="utf-8")  # JSON is valid YAML
    monkeypatch.setenv("ATS_CHECKLIST_FILE", str(bad))
    with pytest.raises(ValueError, match="parsing items must sum to 25"):
        load_weights()
    assert len(weights_hash()) == 12


# ---- A. parsing (code) --------------------------------------------------------------------------
def test_parsing_items_on_a_clean_cv() -> None:
    got = items(run())
    assert {k: got[k] for k in ("single_column", "no_tables", "email_in_body", "phone_in_body", "standard_headings",
                                "length", "clean_bullets")} == {
        "single_column": 4, "no_tables": 3, "email_in_body": 2, "phone_in_body": 2, "standard_headings": 5,
        "length": 2, "clean_bullets": 1}
    assert got["profile_link"] == 0
    assert got["dates"] == 1.5  # dated everywhere, but only 1 of 3 entries to the month


def test_dates_to_the_month_earn_full_points() -> None:
    sections = replace_section(SECTIONS, "Formation", new_lines=[
        "<b>09/2024 – 06/2027</b> · Cycle ingénieur, mathématiques appliquées, Tunis",
        "<b>09/2022 – 06/2024</b> · Classes préparatoires MP, Tunis"])
    assert items(run(cv_pdf(sections)))["dates"] == 3


def test_profile_link_written_in_the_text() -> None:
    r = run(cv_pdf(contact=CONTACT + " · linkedin.com/in/test-student"))
    item = next(i for i in r.items if i.id == "profile_link")
    assert item.earned == 3 and "linkedin.com/in/test-student" in item.evidence and item.fix is None


def test_contact_only_in_the_page_header_scores_zero() -> None:
    r = run(cv_pdf(contact=None, header=CONTACT))
    for key in ("email_in_body", "phone_in_body"):
        item = next(i for i in r.items if i.id == key)
        assert item.earned == 0 and item.evidence == "only in the page header/footer" and item.fix


def test_missing_standard_heading_costs_its_share() -> None:
    r = run(cv_pdf(replace_section(SECTIONS, "Formation", "Mon parcours")))
    item = next(i for i in r.items if i.id == "standard_headings")
    assert item.earned == 4 and "Formation" in item.fix


def test_columns_and_tables_from_the_layout() -> None:
    two = items(run((VARIANTS / "two_column.pdf").read_bytes()))
    table = items(run((VARIANTS / "table_graphics.pdf").read_bytes()))
    assert two["single_column"] == 0 and table["single_column"] == 4
    assert table["no_tables"] == 0 and two["no_tables"] == 3


# ---- B. content (code) --------------------------------------------------------------------------
def test_numbers_ignore_years_model_names_and_folds() -> None:
    assert numbers("Fine-tuned VGG16 and Qwen2.5-7B with 3-fold CV in 2025") == []
    assert numbers("précision portée de 62 % à 81 %") == ["62", "81"]
    assert numbers("découpage de 3 000 pages") == ["3 000"]
    assert is_quantified("Réduit le temps de 6 h à 30 min") and not is_quantified("Projet en 2024")


def test_action_verb_is_the_first_word() -> None:
    verbs = {"developpe", "built"}
    assert is_action("Développé un modèle", verbs) and is_action("Built an API", verbs)
    assert not is_action("Participation au développement", verbs)


def test_bands_are_applied_in_code() -> None:
    bands = [[0.70, 1], [0.40, 0.4]]
    assert [banded(s, bands) for s in (1.0, 0.7, 0.5, 0.39, 0.0)] == [1, 1, 0.4, 0, 0]


def test_content_items_on_strong_and_weak_bullets() -> None:
    strong = items(run())
    assert {k: strong[k] for k in ("action_verbs", "quantified", "named_tech", "bullet_length")} == {
        "action_verbs": 5, "quantified": 10, "named_tech": 5, "bullet_length": 3}
    weak = replace_section(SECTIONS, "Expérience", new_lines=[
        "<b>07/2025 – 08/2025</b> · Stagiaire data science, banque, Tunis",
        "- Participation à divers travaux de l'équipe data.", "- Aide sur des tâches variées."])
    weak = replace_section(weak, "Projets", new_lines=["<b>Assistant documentaire (2025)</b>",
                                                       "- Travail sur un assistant."])
    got = items(run(cv_pdf(weak)))
    assert got["action_verbs"] == 0 and got["quantified"] == 0 and got["named_tech"] == 0
    assert got["bullet_length"] == 0  # 3 bullets of 4 to 7 words


# ---- C. skills (code) ---------------------------------------------------------------------------
def test_offer_mode_skills_items() -> None:
    r = run(offer=OFFER)
    got = items(r)
    assert got["required_literal"] == 20  # 4 of 5: Docker is missing
    assert got["in_context"] == 6  # LLM is only in the skills list: 3 of 4 found skills in a bullet
    assert got["title_relevance"] == 0  # "IA" is not "AI": literal match only
    assert got["education_languages"] == 3  # the offer asks for neither
    fix = next(i.fix for i in r.items if i.id == "required_literal")
    assert fix.startswith("Si vous avez utilisé Docker")  # conditional: never "add Docker"
    assert r.missing_keywords == ["Docker"] and {h.skill for h in r.keyword_hits} == {"Python", "RAG", "LLM", "FastAPI"}


def test_generic_mode_skills_items() -> None:
    got = items(run())
    assert {k: got[k] for k in ("structured_section", "breadth", "two_entries", "education_complete", "extras",
                                "work_experience")} == {
        "structured_section": 0, "breadth": 5, "two_entries": 5, "education_complete": 0, "extras": 0,
        "work_experience": 5}
    assert got["in_context"] == pytest.approx(10 * 6 / 9, abs=0.01)
    sections = replace_section(SECTIONS, "Compétences", new_lines=[
        "Langages : Python, SQL", "IA : RAG, LLM, LangChain, FAISS", "Outils : FastAPI, Git"])
    sections = replace_section(sections, "Formation", new_lines=[
        "<b>09/2024 – 06/2027</b> · École Nationale d'Ingénieurs de Tunis, cycle ingénieur"])
    sections += [("Certifications", ["AWS Cloud Practitioner (2025)"])]
    got = items(run(cv_pdf(sections)))
    assert got["structured_section"] == 5 and got["education_complete"] == 5 and got["extras"] == 5


def test_keyword_stuffing_subtracts_from_skills() -> None:
    for offer in (None, OFFER):
        clean = run((VARIANTS / "clean.pdf").read_bytes(), offer)
        stuffed = run((VARIANTS / "keyword_stuffed.pdf").read_bytes(), offer)
        assert "stuffing" not in items(clean)
        pen = next(i for i in stuffed.items if i.id == "stuffing")
        assert pen.max == 0 and pen.earned == -load_weights()["stuffing"]["max_penalty"] and "Python" in pen.evidence
        assert stuffed.blocks["skills"]["earned"] < clean.blocks["skills"]["earned"]
        assert any("bourrage" in s for s in stuffed.suggestions)


# ---- LLM items: quote verification ------------------------------------------------------------
def test_quote_verification() -> None:
    source = "• Conçu un pipeline RAG avec\nLangChain – sur 3 000 pages.\nL’API est déployée."
    assert verified("pipeline RAG avec LangChain - sur 3 000 pages", source)  # line break, dash, bullet
    assert verified("L'API est déployée", source)  # typographic apostrophe
    assert not verified("pipeline RAG avec LlamaIndex", source)
    assert not verified("Pipeline rag avec LangChain", source)  # case kept
    assert not verified("de", source)  # too short to prove anything
    assert normalize_quote("  a  •  b\n c ") == "a b c"
    assert line_break_artifact("pre- diction") and not line_break_artifact("state-of-the-art")


def test_verified_quotes_earn_the_llm_items() -> None:
    r = run()
    got = items(r)
    assert got["project_completeness"] == 5 and got["specific_profile"] == 3 and got["spelling"] == 4
    assert all(i.how_checked == "llm+quote" for i in r.items if i.id in LLM_ITEMS)
    assert all(i.how_checked == "code" for i in r.items if i.id not in LLM_ITEMS)


def test_hallucinated_quotes_score_zero() -> None:
    r = run(check=INFLATED)
    got = items(r)
    assert got["project_completeness"] == 0 and got["specific_profile"] == 0
    prof = next(i for i in r.items if i.id == "specific_profile")
    assert "quote not in the first 3 lines" in prof.evidence


def test_only_verified_spelling_errors_cost_points() -> None:
    invented = run(check=answer(errors=[("recieved the award", "received the award")]))
    real = run(check=answer(errors=[("Automatisé le reporting", "Automatisé les rapports"),
                                    ("Conçu un pipeline RAG", "Conçu une chaîne RAG"),
                                    ("Déployé une API FastAPI", "Déployé l'API FastAPI"),
                                    ("Développé un modèle", "Développé des modèles")]))
    assert items(invented)["spelling"] == 4  # the quote is not in the CV: ignored
    assert items(real)["spelling"] == 0  # 4 verified errors: beyond the last band
    assert "Automatisé le reporting" in next(i.fix for i in real.items if i.id == "spelling")


def test_an_inflated_llm_does_not_move_code_items_or_the_total_logic() -> None:
    for offer in (None, OFFER):
        low, high = run(offer=offer, check=NOTHING), run(offer=offer, check=INFLATED)
        code_low = {i.id: i.earned for i in low.items if i.how_checked == "code"}
        code_high = {i.id: i.earned for i in high.items if i.how_checked == "code"}
        assert code_low == code_high
        assert high.blocks["parsing"] == low.blocks["parsing"] and high.blocks["skills"] == low.blocks["skills"]
        assert high.score_ats == low.score_ats  # invented quotes earn nothing, extra keys are ignored
        assert high.score_ats == round(sum(b["earned"] for b in high.blocks.values()))


def test_replay_miss_scores_llm_items_zero_with_a_note() -> None:
    ok = run(lang="en")
    miss = run(lang="en", fail={"check"})
    for i in miss.items:
        if i.id in LLM_ITEMS:
            assert i.earned == 0 and i.how_checked == "llm+quote" and "replay cache miss" in i.evidence
    assert {i.id: i.earned for i in miss.items if i.id not in LLM_ITEMS} == {
        i.id: i.earned for i in ok.items if i.id not in LLM_ITEMS}
    assert miss.blocks["content"]["earned"] == ok.blocks["content"]["earned"] - 12
    assert any("not in the cache" in n for n in miss.notes)


def test_replay_miss_on_near_misses_returns_empty_list_and_note() -> None:
    r = run(offer=OFFER, lang="en", fail={"near"})
    assert r.near_misses == [] and r.missing_keywords == ["Docker"]
    assert r.notes == ["Near-miss search unavailable (AI_MODE=replay, not in the cache)."]


def test_near_miss_is_listed_but_not_counted() -> None:
    sections = replace_section(SECTIONS, "Compétences", new_lines=["Python, LLM, LangChain, FastAPI, FAISS"])
    sections = replace_section(sections, "Projets", new_lines=[
        "<b>Assistant documentaire (2025)</b>",
        "- Conçu un chatbot retrieval-based sur la documentation interne avec LangChain."])
    pdf = cv_pdf(sections)
    near = json.dumps({"near_misses": [{"skill": "RAG", "evidence": "chatbot retrieval-based sur la documentation"},
                                       {"skill": "Docker", "evidence": "conteneurisé avec Docker Swarm"}]})
    with_near, without = run(pdf, OFFER, near=near), run(pdf, OFFER)
    assert "RAG" in with_near.missing_keywords
    assert with_near.near_misses == ["RAG"]  # the Docker evidence is not in the CV: dropped
    assert with_near.score_ats == without.score_ats and with_near.blocks == without.blocks
    assert with_near.suggestions[0].startswith("Votre CV décrit « RAG »")


# ---- report assembly -----------------------------------------------------------------------------
def test_total_is_the_sum_of_items_computed_in_code() -> None:
    for offer in (None, OFFER):
        r = run(offer=offer)
        assert r.mode == ("offer" if offer else "generic")
        for block, v in r.blocks.items():
            assert v["earned"] == pytest.approx(max(0, sum(i.earned for i in r.items if i.block == block)), abs=0.01)
            assert v["max"] == load_weights()["blocks"][r.mode][block]
        assert r.score_ats == round(sum(v["earned"] for v in r.blocks.values()))
        assert all((i.fix is None) == (i.earned >= i.max) for i in r.items if i.max > 0)
        assert all(i.how_checked in ("code", "llm+quote") for i in r.items)


def test_layout_multipliers_scale_blocks_b_and_c() -> None:
    lm = load_weights()["layout_multipliers"]
    cases = {"two_column": ["multi_column"], "table_graphics": ["content_table"],
             "bad_layout": ["multi_column", "content_table"], "clean": []}
    for name, expected in cases.items():
        r = run((VARIANTS / f"{name}.pdf").read_bytes())
        assert [m.id for m in r.multipliers] == expected
        factor = 1.0
        for m in r.multipliers:
            factor *= lm[m.id]
            assert m.blocks == ["content", "skills"] and m.evidence
        for block in ("content", "skills"):
            b = r.blocks[block]
            assert b["earned"] == pytest.approx(b["items_sum"] * factor, abs=0.01)
        assert r.blocks["parsing"]["earned"] == r.blocks["parsing"]["items_sum"]  # parsing is not scaled
        assert r.score_ats == round(sum(b["earned"] for b in r.blocks.values()))


def test_labels_follow_the_thresholds() -> None:
    from app.ats import _label

    labels = load_weights()["labels"]
    assert [_label(s, labels) for s in (0, 39, 40, 59, 60, 74, 75, 100)] == [
        "poor", "poor", "needs_work", "needs_work", "good", "good", "strong", "strong"]


def test_legacy_fields_are_filled() -> None:
    r = run(offer=OFFER)
    assert set(r.subscores) == set(r.max_points) == {"parsing", "content", "skills"}
    assert r.subscores == {b: v["earned"] for b, v in r.blocks.items()}
    assert r.parsing_issues == r.issues
    crit = r.criteres.model_dump()
    assert set(crit) == {"structure", "clarte", "mots_cles", "impact", "completude"}
    assert all(0 <= v <= 20 for v in crit.values()) and crit["impact"] == 20


def test_suggestions_are_ordered_by_points_lost_and_capped() -> None:
    r = run(cv_pdf(replace_section(SECTIONS, "Compétences", "Outils"), contact="Tunis"))
    assert 1 <= len(r.suggestions) <= 5 and len(set(r.suggestions)) == len(r.suggestions)
    lost = {i.fix: i.max - i.earned for i in r.items if i.fix}
    gains = [lost[s] for s in r.suggestions]
    assert gains == sorted(gains, reverse=True)
    assert {i.category for i in r.issues} >= {"contact", "headings"}
    email = next(i for i in r.issues if i.message.startswith("Aucune adresse email"))
    assert email.penalty == 2  # the points lost on the email item


def test_scanned_cv_is_capped_without_calling_the_llm() -> None:
    fake = FakeProvider(router())
    for offer in (None, OFFER):
        r = analyse_cv((VARIANTS / "scanned.pdf").read_bytes(), offer, provider=fake)
        assert r.score_ats <= load_weights()["gate"]["scanned_total_cap"] and r.label == "poor"
        assert all(i.earned == 0 for i in r.items) and r.issues[0].severity == "critical"
        assert any("10" in n for n in r.notes)
    assert fake.chat_calls == []


def test_english_texts() -> None:
    r = run(cv_pdf(contact="Tunis"), OFFER, lang="en")
    assert "No email address found." in [i.message for i in r.issues]
    assert next(i.fix for i in r.items if i.id == "required_literal").startswith("If you have used Docker")
    with pytest.raises(ValueError):
        run(lang="de")
