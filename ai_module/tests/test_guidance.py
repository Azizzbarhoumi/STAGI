"""Skill gaps and the CV improvement plan: numbers from code, LLM text checked, offline."""
import json

import pytest
from fastapi.testclient import TestClient

import app.providers as providers
from app.ats import analyse_cv
from app.ats_engine.weights import load_weights
from app.guidance import compute_plan, improvement_plan, skill_gaps
from app.guidance_llm import check_action, check_example, invented_numbers, names_a_resource
from app.main import app
from app.pdf import extract_text
from app.providers.cache import CacheMissError
from app.schemas import BulletExample, Offer
from tests.ats_pdfs import SECTIONS, cv_pdf, replace_section
from tests.conftest import FakeProvider
from tests.test_ats import HONEST, router as ats_router

CV_TEXT = "Student with Python projects: data cleaning scripts and a small web scraper."


def offer(i: int, skills: list[str]) -> Offer:
    return Offer(id=i, title=f"Offer {i}", description="Internship.", duration_months=6, city="Tunis",
                 required_skills=skills)


OFFERS = [offer(1, ["Python", "Docker"]), offer(2, ["Docker", "SQL", "Python", "Git"]), offer(3, ["Java"])]


def tips(*pairs) -> str:
    return json.dumps({"skills": [{"skill": s, "how_to_learn": t} for s, t in pairs]})


def guide_router(learn: str | None = None, plan: str | None = None, fail: set[str] = frozenset()):
    """Fake LLM for the two guidance prompts, plus the ATS prompts (for analyse_cv)."""
    ats = ats_router()

    def reply(messages):
        system = messages[0]["content"]
        if "wants to learn skills" in system:
            if "learn" in fail:
                raise CacheMissError("learn")
            return learn if learn is not None else tips()
        if "improve their CV for applicant tracking systems" in system:
            if "plan" in fail:
                raise CacheMissError("plan")
            return plan if plan is not None else json.dumps({"steps": []})
        if "closed list" in system:  # skill pass 2 of /ai/cv/analyse
            return json.dumps({"skills": []})
        return ats(messages)
    return reply


def gaps(**kw):
    learn = kw.pop("learn", None)
    fail = kw.pop("fail", frozenset())
    return skill_gaps(CV_TEXT, kw.pop("cv_skills", ["Python"]), kw.pop("offers", OFFERS), kw.pop("top_n", 3),
                      lang=kw.pop("lang", "en"), provider=FakeProvider(guide_router(learn=learn, fail=fail)))


# ---- skill gaps ---------------------------------------------------------------------------------
def test_gap_numbers_are_computed_in_code() -> None:
    r = gaps()
    assert sorted(r.offers_considered) == [1, 2, 3]
    by = {g.skill: g for g in r.gaps}
    assert set(by) == {"Docker", "SQL", "Git", "Java"}
    assert by["Docker"].offers_affected == 2 and sorted(by["Docker"].offer_ids) == [1, 2]
    # w_comp 0.4: one more skill of 2 = +20, of 4 = +10 (scores are rounded to 0.1)
    assert by["Docker"].score_gain == pytest.approx(15, abs=0.1)
    assert by["Java"].score_gain == pytest.approx(40, abs=0.1)
    assert by["SQL"].score_gain == pytest.approx(10, abs=0.1)


def test_gap_priority_offers_then_gain() -> None:
    r = gaps()
    assert [g.skill for g in r.gaps][:2] == ["Docker", "Java"]  # 2 offers first, then the biggest gain
    assert [g.priority for g in r.gaps] == list(range(1, len(r.gaps) + 1))


def test_existing_skills_never_appear_in_gaps() -> None:
    r = gaps(cv_skills=["python", "docker"])  # case and alias tolerant
    assert not {"Python", "Docker"} & {g.skill for g in r.gaps}


def test_at_most_eight_gaps() -> None:
    many = [offer(9, ["Java", "C", "C++", "Docker", "Git", "Linux", "SQL", "React", "Node.js", "Excel", "Pandas"])]
    assert len(gaps(offers=many).gaps) == 8


def test_top_n_limits_the_offers() -> None:
    r = gaps(top_n=1)
    assert len(r.offers_considered) == 1


def test_learning_tips_are_checked() -> None:
    learn = tips(("Docker", "Learn images, containers and volumes. Containerise one of your Python scripts. Extra."),
                 ("Java", "Take the Coursera course on Java."),
                 ("SQL", "Read https://example.org/sql and practise joins."),
                 ("Kubernetes", "Not asked for."))
    r = gaps(learn=learn)
    by = {g.skill: g for g in r.gaps}
    assert by["Docker"].how_to_learn == "Learn images, containers and volumes. Containerise one of your Python scripts."
    assert by["Java"].how_to_learn is None and by["SQL"].how_to_learn is None  # platform, URL: dropped
    assert by["Git"].how_to_learn is None  # the model said nothing about it
    assert r.notes == ["2 learning tip(s) dropped: they named a course, a platform or a link."]


def test_replay_miss_keeps_the_gap_numbers() -> None:
    ok, miss = gaps(), gaps(fail={"learn"})
    assert [(g.skill, g.score_gain) for g in miss.gaps] == [(g.skill, g.score_gain) for g in ok.gaps]
    assert all(g.how_to_learn is None for g in miss.gaps)
    assert miss.notes == ["Learning tips not in the cache (AI_MODE=replay): skills and numbers only."]


def test_resource_detection() -> None:
    assert names_a_resource("follow a Udemy course") and names_a_resource("see fast.ai")
    assert not names_a_resource("Build a small API with FastAPI and pandas.")


# ---- improvement plan ---------------------------------------------------------------------------
WEAK = replace_section(SECTIONS, "Expérience", new_lines=[
    "<b>07/2025 – 08/2025</b> · Stagiaire data science, banque, Tunis",
    "- Participation au reporting en Python pour l'équipe data de la banque.",
    "- Automatisé le reporting en Python, de 6 h à 30 min par semaine."])
WEAK = replace_section(WEAK, "Projets", new_lines=[
    "<b>Assistant documentaire (2025)</b>", "- Conçu un pipeline RAG avec LangChain et FAISS pour l'équipe.",
    "- Déployé une API FastAPI pour interroger la documentation interne."])
WEAK_PDF = cv_pdf(WEAK)
WEAK_TEXT = extract_text(WEAK_PDF).text
REAL_BULLET = "Automatisé le reporting en Python, de 6 h à 30 min par semaine."


def report(pdf=WEAK_PDF, lang="en"):
    return analyse_cv(pdf, lang=lang, provider=FakeProvider(ats_router(check=HONEST)))


def plan_answer(**steps) -> str:
    return json.dumps({"steps": [{"item_id": k, **v} for k, v in steps.items()]})


def test_plan_points_order_and_potential() -> None:
    r = report()
    plan = compute_plan(r, "en")
    items = {i.id: i for i in r.items}
    assert 1 <= len(plan.steps) <= 6
    for st in plan.steps:
        assert st.points_gain == pytest.approx(items[st.item_id].max - items[st.item_id].earned)
        assert st.action == items[st.item_id].fix
    gains = [st.points_gain for st in plan.steps]
    assert gains == sorted(gains, reverse=True)
    lost = sorted((i.max - i.earned for i in r.items if i.earned < i.max), reverse=True)
    assert gains == pytest.approx(lost[: len(gains)])  # the biggest losses, none skipped
    assert plan.potential_gain == pytest.approx(sum(gains))
    cap = load_weights()["improvement"]["potential_cap"]
    assert plan.potential_score == max(r.score_ats, min(round(r.score_ats + plan.potential_gain), cap))
    assert plan.potential_label == f"up to {plan.potential_score}" and "not a prediction" in plan.disclaimer


def test_potential_is_capped_by_the_yaml() -> None:
    r = report()
    capped = compute_plan(r.model_copy(update={"score_ats": 85}), "fr")
    assert capped.potential_score == load_weights()["improvement"]["potential_cap"] == 90
    assert capped.potential_label == "jusqu'à 90"
    above = compute_plan(r.model_copy(update={"score_ats": 95}), "en")
    assert above.potential_score == 95  # never below the current score


def test_quick_steps_first_on_ties() -> None:
    plan = compute_plan(report(), "en")
    for a, b in zip(plan.steps, plan.steps[1:]):
        if a.points_gain == b.points_gain:
            assert ["quick", "medium", "long"].index(a.effort) <= ["quick", "medium", "long"].index(b.effort)


def test_stuffing_is_a_step() -> None:
    from pathlib import Path

    pdf = (Path(__file__).resolve().parent.parent / "data" / "cvs" / "variants" / "keyword_stuffed.pdf").read_bytes()
    plan = compute_plan(report(pdf), "en")
    st = next(s for s in plan.steps if s.item_id == "stuffing")
    assert st.points_gain == 10 and st.effort == "quick"


def test_effort_comes_from_the_yaml() -> None:
    effort = load_weights()["improvement"]["effort"]
    assert all(st.effort == effort[st.item_id] for st in compute_plan(report(), "en").steps)


def plan_with(answer: str | None = None, fail=frozenset()):
    return improvement_plan(report(), WEAK_TEXT, lang="en",
                            provider=FakeProvider(guide_router(plan=answer, fail=fail)))


def test_verified_example_and_rephrased_action_are_kept() -> None:
    ans = plan_answer(quantified={"action": "Add a measurable result to your bullets.",
                                  "example": {"original": REAL_BULLET,
                                              "suggested": "Automatisé le reporting en Python : de 6 h à 30 min par "
                                                           "semaine, [N] rapports par mois."}})
    plan = plan_with(ans)
    st = next(s for s in plan.steps if s.item_id == "quantified")
    assert st.action == "Add a measurable result to your bullets."
    assert st.example and st.example.original == REAL_BULLET and "[N]" in st.example.suggested
    assert plan.notes == []


@pytest.mark.parametrize("example", [
    {"original": REAL_BULLET, "suggested": "Automatisé le reporting en Python, gain de 45 % (6 h à 30 min)."},
    {"original": "Réduit les coûts de 30 % grâce au cloud.", "suggested": "Réduit les coûts de [N] %."},
    {"original": REAL_BULLET, "suggested": "Automatisé le reporting avec Kubernetes, de 6 h à 30 min."},
])
def test_unverified_examples_are_dropped(example) -> None:
    plan = plan_with(plan_answer(quantified={"action": "", "example": example}))
    st = next(s for s in plan.steps if s.item_id == "quantified")
    assert st.example is None
    assert plan.notes == ["1 example(s) dropped: bullet not found in the CV, invented figure or skill the CV does "
                          "not show."]


def test_examples_only_for_bullet_items_and_actions_checked() -> None:
    plan0 = compute_plan(report(), "en")
    other = next(s.item_id for s in plan0.steps if s.item_id not in ("action_verbs", "quantified", "named_tech",
                                                                      "bullet_length"))
    ans = plan_answer(**{other: {"action": "Add Docker and 3 projects.",
                                 "example": {"original": REAL_BULLET, "suggested": "[N]"}}})
    plan = plan_with(ans)
    st = next(s for s in plan.steps if s.item_id == other)
    assert st.example is None  # not a bullet item: ignored
    assert st.action == next(s.action for s in plan0.steps if s.item_id == other)  # invented skill/figure: code text


def test_plan_cache_miss_returns_the_code_plan_with_a_note() -> None:
    miss, code = plan_with(fail={"plan"}), compute_plan(report(), "en")
    assert [(s.item_id, s.points_gain, s.action) for s in miss.steps] == [
        (s.item_id, s.points_gain, s.action) for s in code.steps]
    assert all(s.example is None for s in miss.steps)
    assert miss.notes == ["Plan wording not in the cache (AI_MODE=replay): checklist actions, no example."]


def test_plan_llm_error_never_crashes() -> None:
    plan = plan_with("not json")
    assert plan.steps and plan.notes == ["Plan wording unavailable (LLM error): checklist actions, no example."]


def test_number_and_action_checks() -> None:
    assert invented_numbers("de 6 h à 30 min, soit [N] %", "de 6 h à 30 min") == []
    assert invented_numbers("de 6 h à 20 min", "de 6 h à 30 min") == ["20"]
    assert invented_numbers("[3 000] pages, 3 000 docs", "sur 3 000 pages") == []
    assert check_example(BulletExample(original=REAL_BULLET, suggested=REAL_BULLET), WEAK_TEXT) is None  # no change
    assert check_action("If you used Docker, write it.", "If you have used Docker, write the exact term.")
    assert not check_action("Write that you used Kubernetes.", "If you have used Docker, write the exact term.")


# ---- API ----------------------------------------------------------------------------------------
@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    fake = FakeProvider(guide_router(learn=tips(("Docker", "Learn containers."))))
    monkeypatch.setattr(providers, "get_provider", lambda: fake)
    return TestClient(app)


def test_skill_gaps_endpoint(client: TestClient) -> None:
    body = {"cv_text": CV_TEXT, "cv_skills": ["Python"], "offers": [o.model_dump() for o in OFFERS], "lang": "en"}
    r = client.post("/ai/skill-gaps", json=body)
    assert r.status_code == 200
    gaps_ = r.json()["gaps"]
    assert gaps_[0]["skill"] == "Docker" and gaps_[0]["how_to_learn"] == "Learn containers."
    assert set(gaps_[0]) == {"skill", "priority", "offers_affected", "offer_ids", "score_gain", "how_to_learn"}


def test_improvement_plan_endpoint(client: TestClient) -> None:
    rep = report()
    r = client.post("/ai/improvement-plan", json={"report": rep.model_dump(mode="json"), "cv_text": WEAK_TEXT,
                                                  "lang": "en"})
    assert r.status_code == 200
    assert r.json()["steps"][0]["points_gain"] == compute_plan(rep, "en").steps[0].points_gain


def test_analyse_with_plan_flag(client: TestClient) -> None:
    files = {"file": ("cv.pdf", WEAK_PDF, "application/pdf")}
    plain = client.post("/ai/cv/analyse", files=files).json()
    assert "plan" not in plain  # default: the previous response shape
    with_plan = client.post("/ai/cv/analyse", files=files, params={"with_plan": "true"}).json()
    assert with_plan["plan"]["score_ats"] == with_plan["analysis"]["score_ats"] and with_plan["plan"]["steps"]


# ---- language of the plan examples ---------------------------------------------------------------
EN_REWRITE = "Automatisé le reporting en Python, de 6 h à 30 min par semaine, saving [N] hours for the team."
FR_REWRITE = "Automatisé le reporting en Python, de 6 h à 30 min par semaine, soit [N] heures gagnées pour l'équipe."


def lang_router(first: str, retry: str | None):
    """First plan answer uses ``first``; the retry (its prompt has 'Correction:') uses ``retry``."""
    ats = guide_router()

    def reply(messages):
        system, user = messages[0]["content"], messages[1]["content"]
        if "improve their CV for applicant tracking systems" in system:
            text = retry if "Correction:" in user else first
            if text is None:
                raise CacheMissError("retry")
            return plan_answer(quantified={"action": "", "example": {"original": REAL_BULLET, "suggested": text}})
        return ats(messages)
    return reply


def plan_lang(first, retry):
    fake = FakeProvider(lang_router(first, retry))
    plan = improvement_plan(report(), WEAK_TEXT, lang="en", provider=fake)
    calls = sum("improve their CV" in c[0]["content"] for c in fake.chat_calls)
    return next(s for s in plan.steps if s.item_id == "quantified"), plan.notes, calls


def test_detect_language_with_stopwords() -> None:
    from app.guidance_llm import detect_lang, same_language

    assert detect_lang(REAL_BULLET) == "fr" and detect_lang("Built a pipeline for the team.") == "en"
    assert detect_lang("PyTorch OpenCV YOLO") is None
    assert not same_language(REAL_BULLET, EN_REWRITE)  # French bullet, English additions
    assert same_language(REAL_BULLET, FR_REWRITE)
    assert same_language("Built a tracking pipeline with OpenCV.", "Built a tracking pipeline with OpenCV for [N] users.")


def test_example_in_the_right_language_needs_no_retry() -> None:
    step, notes, calls = plan_lang(FR_REWRITE, None)
    assert step.example.suggested == FR_REWRITE and notes == [] and calls == 1


def test_wrong_language_is_retried_once() -> None:
    step, notes, calls = plan_lang(EN_REWRITE, FR_REWRITE)
    assert step.example.suggested == FR_REWRITE and notes == [] and calls == 2


def test_wrong_language_twice_omits_the_example_with_a_note() -> None:
    step, notes, calls = plan_lang(EN_REWRITE, EN_REWRITE)
    assert step.example is None and calls == 2
    assert notes == ["1 example(s) omitted: the rewrite was not in the language of the original bullet."]
    step, notes, _ = plan_lang(EN_REWRITE, None)  # retry not in the cache: same outcome, no crash
    assert step.example is None and notes[0].startswith("1 example(s) omitted")
