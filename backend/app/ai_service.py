"""AI results for the routes: call the AI module once, store the result, read it from the database after.

Failures never break a page: the result is stored as unavailable (CV analysis, application) or
not stored (recommendations, skill gaps, advice) and the route answers with
``ia.disponible = false`` and the message "AI analysis unavailable: <reason>".
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app import ai_client
from app.ai_client import AIInvalidFile, AIUnavailable
from app.ai_payload import offer_payload, offers_key
from app.config import get_settings
from app.models import CV, AnalyseCV, Candidature, Etudiant, OffreStage
from app.queries import visible_offers

__all__ = ["AIInvalidFile", "analyse_cv", "score_candidature", "recommandations", "lacunes", "conseil"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _lang() -> str:
    return get_settings().ai_lang


# --- CV analysis -------------------------------------------------------------------
def analyse_cv(db: Session, cv: CV, pdf: bytes) -> None:
    """ATS report + improvement plan in one call (/ai/cv/analyse?with_plan=true).

    Raises AIInvalidFile when the AI module says the PDF cannot be read.
    """
    a = cv.analyse or AnalyseCV(cv_id=cv.id)
    cv.analyse = a
    try:
        res = ai_client.analyse_cv(pdf, cv.nom_fichier, _lang(), with_plan=True)
    except AIUnavailable as e:
        a.statut_ia, a.erreur_ia, a.date_analyse = "indisponible", e.reason, _now()
        return
    report = res["analysis"]
    cv.texte_extrait = res["text"]          # stored exactly as returned: replay needs identical inputs
    cv.competences = res["skills"]
    a.statut_ia, a.erreur_ia = "ok", None
    a.score_ats, a.label = report["score_ats"], report["label"]
    a.rapport, a.plan = report, res.get("plan")
    a.recommandations = a.recommandations_cle = a.lacunes = a.lacunes_cle = None
    a.date_analyse = _now()


def _usable_cv(db: Session, cv: CV | None) -> tuple[CV | None, str | None]:
    """The CV if its text and skills are known; retries a failed analysis once."""
    if cv is None:
        return None, "upload a CV first"
    if cv.analyse is None or cv.analyse.statut_ia != "ok":
        pdf = (get_settings().upload_dir / cv.fichier_pdf).read_bytes()
        try:
            analyse_cv(db, cv, pdf)
        except AIInvalidFile as e:
            return None, f"the CV cannot be read ({e.detail})"
        db.commit()
        if cv.analyse.statut_ia != "ok":
            return None, cv.analyse.erreur_ia
    return cv, None


# --- recommendations ----------------------------------------------------------------
def recommandations(db: Session, etudiant: Etudiant, cv: CV | None) -> tuple[list[dict] | None, str | None]:
    """Match results for the published offers, best first, with the student advice for the top ones.

    Stored in analyse_cv.recommandations, keyed by the offer set (content included).
    """
    cv, err = _usable_cv(db, cv)
    if cv is None:
        return None, err
    offers = [offer_payload(o) for o in visible_offers(db)]
    key = offers_key(offers)
    a = cv.analyse
    if a.recommandations is not None and a.recommandations_cle == key:
        return a.recommandations, None
    try:
        results = ai_client.recommendations(cv.texte_extrait, cv.competences or [], offers)
    except AIUnavailable as e:
        return None, e.reason
    by_id = {o["id"]: o for o in offers}
    for r in results[: get_settings().ai_advice_top_n]:
        try:
            r["conseil"] = ai_client.explain(_match_only(r), cv.texte_extrait, by_id[r["offer_id"]], "student", _lang())
        except AIUnavailable:
            r["conseil"] = None  # the score is still shown; the advice can be fetched later per offer
    a.recommandations, a.recommandations_cle = results, key
    db.commit()
    return results, None


MATCH_FIELDS = ("offer_id", "score", "s_sem", "c_comp", "matching_skills", "missing_skills")


def _match_only(r: dict) -> dict:
    """The MatchResult exactly as the AI module returned it (without the keys the backend adds)."""
    return {k: r[k] for k in MATCH_FIELDS}


def conseil(db: Session, etudiant: Etudiant, cv: CV | None, offre: OffreStage) -> tuple[dict | None, str | None]:
    """Match + student advice for one offer, from the stored recommendations (computed if missing)."""
    results, err = recommandations(db, etudiant, cv)
    if results is None:
        return None, err
    r = next((r for r in results if r["offer_id"] == offre.id), None)
    if r is None:
        return None, "offer not in the recommendations"
    if r.get("conseil") is None:
        try:
            r["conseil"] = ai_client.explain(_match_only(r), cv.texte_extrait, offer_payload(offre), "student", _lang())
        except AIUnavailable as e:
            return {**r, "conseil": None}, e.reason
        flag_modified(cv.analyse, "recommandations")  # changed in place: tell SQLAlchemy to save it
        db.commit()
    return r, None


# --- skill gaps --------------------------------------------------------------------------
def lacunes(db: Session, etudiant: Etudiant, cv: CV | None) -> tuple[dict | None, str | None]:
    cv, err = _usable_cv(db, cv)
    if cv is None:
        return None, err
    s = get_settings()
    offers = [offer_payload(o) for o in visible_offers(db)]
    key = offers_key(offers + [{"id": -1, "top_n": s.ai_skill_gaps_top_n, "lang": _lang()}])
    a = cv.analyse
    if a.lacunes is not None and a.lacunes_cle == key:
        return a.lacunes, None
    try:
        report = ai_client.skill_gaps(cv.texte_extrait, cv.competences or [], offers, s.ai_skill_gaps_top_n, _lang())
    except AIUnavailable as e:
        return None, e.reason
    a.lacunes, a.lacunes_cle = report, key
    db.commit()
    return report, None


# --- applications ------------------------------------------------------------------------
def score_candidature(db: Session, cand: Candidature) -> None:
    """Match for this CV and offer + the company-facing explanation, stored in the application."""
    cv = cand.cv
    offer = offer_payload(cand.offre)
    if cv.analyse is None or cv.analyse.statut_ia != "ok":
        usable, err = _usable_cv(db, cv)
        if usable is None:
            cand.score_matching, cand.detail_matching = None, {"disponible": False, "erreur": err}
            return
    try:
        m = ai_client.match(cv.texte_extrait, cv.competences or [], offer)
    except AIUnavailable as e:
        cand.score_matching, cand.detail_matching = None, {"disponible": False, "erreur": e.reason}
        return
    detail = {"disponible": True, "match": m, "explication": None, "lang": _lang(), "date_calcul": _now().isoformat()}
    try:
        detail["explication"] = ai_client.explain(m, cv.texte_extrait, offer, "company", _lang())
    except AIUnavailable as e:
        detail["erreur_explication"] = e.reason
    cand.score_matching, cand.detail_matching = m["score"], detail
