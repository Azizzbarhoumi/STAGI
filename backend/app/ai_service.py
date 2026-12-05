"""AI results for the routes: call the AI module once, store the result, read it from the database after.

Failures never break a page: the result is stored as unavailable (CV analysis, application) or not
stored (recommendations, skill gaps, advice), and the route answers ``ia.disponible = false`` with
the message "Analyse IA indisponible : <raison>". No AI call here is new: same endpoints and inputs as
before, so the replay cache keeps answering the demo data.

Languages: the stored results are written in AI_LANG (French). When a request asks for the other language
(X-Lang: en), the texts the AI module writes (ATS report and plan, advice, explanations, skill gaps) are
fetched once in that language and stored next to them; scores and skills do not depend on the language.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app import ai_client
from app.ai_client import AUDIENCE_ETUDIANT, AUDIENCE_ORGANISME, AIInvalidFile, AIUnavailable
from app.ai_payload import offer_payload, offers_key
from app.config import get_settings
from app.langue import definir_langue, langue, langue_defaut
from app.models import CV, AnalyseCV, Candidature, Competence, Etudiant, OffreStage, ScoreMatching
from app.queries import visible_offers
from app.regles import politique

__all__ = ["AIInvalidFile", "analyse_cv", "score_candidature", "recommandations", "lacunes", "conseil",
           "recalculer_recommandations", "explication_organisme", "traduire_analyse", "traduire_explication"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _lang() -> str:
    """The language of the request (X-Lang), French by default."""
    return langue()


def _traduction(a: AnalyseCV, lang: str) -> dict:
    return dict((a.traductions or {}).get(lang) or {})


def _garder_traduction(a: AnalyseCV, lang: str, valeurs: dict) -> None:
    tr = dict(a.traductions or {})
    tr[lang] = {**(tr.get(lang) or {}), **valeurs}
    a.traductions = tr


def _competences(db: Session, labels: list[str]) -> list[Competence]:
    out = []
    for label in labels:
        comp = db.scalar(select(Competence).where(Competence.libelle == label))
        if comp is None:
            comp = Competence(libelle=label)
            db.add(comp)
            db.flush()
        if comp not in out:
            out.append(comp)
    return out


# --- CV analysis (CU07: extraireTexte) ------------------------------------------------------------
def analyse_cv(db: Session, cv: CV, pdf: bytes) -> None:
    """Text, skills and ATS report in one call (/ai/cv/analyse?with_plan=true).

    Raises AIInvalidFile when the AI module says the PDF cannot be read.
    """
    a = cv.analyse or AnalyseCV()
    cv.analyse = a
    try:
        res = ai_client.analyse_cv(pdf, cv.nom_fichier, langue_defaut(), with_plan=True)
    except AIUnavailable as e:
        a.statut_ia, a.erreur_ia, a.date_analyse = "INDISPONIBLE", e.reason, _now()
        return
    report = res["analysis"]
    cv.extraireTexte(res["text"], _competences(db, res["skills"]))  # stored exactly as returned (replay)
    a.statut_ia, a.erreur_ia = "OK", None
    a.score_ats, a.label = report["score_ats"], report["label"]
    a.rapport, a.plan = report, res.get("plan")
    a.recommandations = a.recommandations_cle = a.lacunes = a.lacunes_cle = None
    a.explications_organisme = a.traductions = None
    a.date_analyse = _now()


def traduire_analyse(db: Session, cv: CV) -> None:
    """The ATS report and plan in the request's language, if it is not AI_LANG (asked once, then stored).
    Without the AI module the report stays in AI_LANG."""
    lang, a = _lang(), cv.analyse
    if lang == langue_defaut() or a is None or a.statut_ia != "OK" or _traduction(a, lang).get("rapport"):
        return
    try:
        pdf = (get_settings().upload_dir / cv.fichier_pdf).read_bytes()
        res = ai_client.analyse_cv(pdf, cv.nom_fichier, lang, with_plan=True)
    except (OSError, AIUnavailable, AIInvalidFile):
        return
    _garder_traduction(a, lang, {"rapport": res["analysis"], "plan": res.get("plan")})
    db.commit()


def cv_utilisable(db: Session, cv: CV | None) -> tuple[CV | None, str | None]:
    """The CV if its text and skills are known; retries a failed analysis once."""
    if cv is None:
        return None, "importez d'abord un CV"
    if cv.analyse is None or cv.analyse.statut_ia != "OK":
        pdf = (get_settings().upload_dir / cv.fichier_pdf).read_bytes()
        try:
            analyse_cv(db, cv, pdf)
        except AIInvalidFile as e:
            return None, f"le CV est illisible ({e.detail})"
        db.commit()
        if cv.analyse.statut_ia != "OK":
            return None, cv.analyse.erreur_ia
    return cv, None


# --- CU34 Calculer ou actualiser les recommandations --------------------------------------------------
MATCH_FIELDS = ("offer_id", "score", "s_sem", "c_comp", "matching_skills", "missing_skills")


def _match_only(r: dict) -> dict:
    """The MatchResult exactly as the AI module returned it (without the keys the backend adds)."""
    return {k: r[k] for k in MATCH_FIELDS}


def recommandations(db: Session, etudiant: Etudiant, cv: CV | None = None,
                    avec_conseils: bool = True) -> tuple[list[dict] | None, str | None]:
    """Match results for the published offers, best first by the AI score, with the student advice
    for the top ones. Stored in analyse_cv.recommandations, keyed by the offer set (content included)."""
    cv, err = cv_utilisable(db, cv or etudiant.cv_actif)
    if cv is None:
        return None, err
    offers = [offer_payload(o) for o in visible_offers(db)]
    key = offers_key(offers)
    a = cv.analyse
    lang = _lang()
    by_id = {o["id"]: o for o in offers}
    texte = cv.texte_extrait

    def conseils(rs: list[dict], en: str) -> list[str | None]:
        def un(r: dict) -> str | None:
            try:
                return ai_client.explain(_match_only(r), texte, by_id[r["offer_id"]], AUDIENCE_ETUDIANT, en)
            except AIUnavailable:
                return None  # the score is still shown; the advice is fetched later per offer
        with ThreadPoolExecutor(max_workers=4) as pool:  # the explanations are independent: ask in parallel
            return list(pool.map(un, rs))

    if a.recommandations is not None and a.recommandations_cle == key:
        results = a.recommandations
    else:
        try:
            results = ai_client.recommendations(cv.texte_extrait, cv.libelles_competences, offers)
        except AIUnavailable as e:
            return None, e.reason
        if avec_conseils:
            top = results[: get_settings().ai_advice_top_n]
            for r, text in zip(top, conseils(top, langue_defaut())):
                r["conseil"] = text
        a.recommandations, a.recommandations_cle = results, key
        db.commit()
    if avec_conseils and lang != langue_defaut():
        manquants = [r for r in results[: get_settings().ai_advice_top_n]
                     if _conseil(r, lang) is None and r["offer_id"] in by_id]
        if manquants:
            for r, text in zip(manquants, conseils(manquants, lang)):
                if text is not None:
                    r["conseils"] = {**(r.get("conseils") or {}), lang: text}
            flag_modified(a, "recommandations")
            db.commit()
    return [_dans_la_langue(r, lang) for r in results], None


def _conseil(r: dict, lang: str) -> str | None:
    """The student advice of a stored recommendation in this language (None if not asked yet)."""
    return r.get("conseil") if lang == langue_defaut() else (r.get("conseils") or {}).get(lang)


def _dans_la_langue(r: dict, lang: str) -> dict:
    out = {k: v for k, v in r.items() if k != "conseils"}
    out["conseil"] = _conseil(r, lang)
    return out


def recalculer_recommandations(session_factory) -> int:
    """Background job after a publication (CU20 → CU34): refresh every student's recommendations.
    Returns the number of students refreshed. Uses its own session (the request's one is closed)."""
    n = 0
    definir_langue(langue_defaut())  # stored texts in AI_LANG; the other language is asked when read
    with session_factory() as db:
        for et in db.scalars(select(Etudiant)):
            if et.cv_actif is None:
                continue
            res, _ = recommandations(db, et)
            n += res is not None
    return n


def conseil(db: Session, etudiant: Etudiant, offre: OffreStage) -> tuple[dict | None, str | None]:
    """CU12: match + student advice for one offer, from the stored recommendations (computed if missing)."""
    results, err = recommandations(db, etudiant)
    if results is None:
        return None, err
    cv = etudiant.cv_actif
    r = next((r for r in cv.analyse.recommandations or [] if r["offer_id"] == offre.id), None)
    if r is None:
        return None, "offre absente des recommandations"
    lang = _lang()
    if _conseil(r, lang) is None:
        try:
            text = ai_client.explain(_match_only(r), cv.texte_extrait, offer_payload(offre), AUDIENCE_ETUDIANT, lang)
        except AIUnavailable as e:
            return {**_dans_la_langue(r, lang), "conseil": None}, e.reason
        if lang == langue_defaut():
            r["conseil"] = text
        else:
            r["conseils"] = {**(r.get("conseils") or {}), lang: text}
        flag_modified(cv.analyse, "recommandations")
        db.commit()
    return _dans_la_langue(r, lang), None


# --- CU22 / CU36: recommended candidates and their explanation --------------------------------------
def candidats_recommandes(db: Session, offre: OffreStage) -> list[tuple[Etudiant, dict]]:
    """Visible students whose stored recommendations contain this offer, best score first.
    Reads what CU34 stored: no AI call per student here."""
    out = []
    for et in db.scalars(select(Etudiant).where(Etudiant.profil_visible.is_(True))):
        cv = et.cv_actif
        a = cv.analyse if cv else None
        if a is None or a.statut_ia != "OK" or not a.recommandations:
            continue
        r = next((r for r in a.recommandations if r["offer_id"] == offre.id), None)
        if r is not None:
            out.append((et, r))
    return out


def explication_organisme(db: Session, etudiant: Etudiant, offre: OffreStage) -> tuple[str | None, str | None]:
    """CU36: the organisation-facing explanation of a recommended candidate (stored per offer)."""
    cv = etudiant.cv_actif
    a = cv.analyse if cv else None
    r = next((r for r in (a.recommandations or []) if r["offer_id"] == offre.id), None) if a else None
    if r is None:
        return None, "ce candidat n'a pas de recommandation pour cette offre"
    lang = _lang()
    cle = str(offre.id) if lang == langue_defaut() else f"{offre.id}:{lang}"
    cache = dict(a.explications_organisme or {})
    if cle in cache:
        return cache[cle], None
    try:
        texte = ai_client.explain(_match_only(r), cv.texte_extrait, offer_payload(offre), AUDIENCE_ORGANISME, lang)
    except AIUnavailable as e:
        return None, e.reason
    cache[cle] = texte
    a.explications_organisme = cache
    db.commit()
    return texte, None


# --- skill gaps (AI extras, behind FEATURE_AI_EXTRAS in the UI) ----------------------------------------
def lacunes(db: Session, etudiant: Etudiant) -> tuple[dict | None, str | None]:
    cv, err = cv_utilisable(db, etudiant.cv_actif)
    if cv is None:
        return None, err
    s = get_settings()
    offers = [offer_payload(o) for o in visible_offers(db)]
    lang = _lang()
    key = offers_key(offers + [{"id": -1, "top_n": s.ai_skill_gaps_top_n, "lang": lang}])
    a = cv.analyse
    defaut = lang == langue_defaut()
    stored, stored_key = (a.lacunes, a.lacunes_cle) if defaut else \
        (_traduction(a, lang).get("lacunes"), _traduction(a, lang).get("lacunes_cle"))
    if stored is not None and stored_key == key:
        return stored, None
    try:
        report = ai_client.skill_gaps(cv.texte_extrait, cv.libelles_competences, offers, s.ai_skill_gaps_top_n, lang)
    except AIUnavailable as e:
        return None, e.reason
    if defaut:
        a.lacunes, a.lacunes_cle = report, key
    else:
        _garder_traduction(a, lang, {"lacunes": report, "lacunes_cle": key})
    db.commit()
    return report, None


# --- CU13: ScoreMatching.calculer(cv, offre) ----------------------------------------------------------
def score_candidature(db: Session, cand: Candidature) -> ScoreMatching:
    """Match for this CV and offer + the organisation-facing explanation, stored in the ScoreMatching."""
    sm = cand.score or ScoreMatching()
    cand.score = sm
    sm.date_calcul = _now()
    cv = cand.cv
    offer = offer_payload(cand.offre)
    usable, err = cv_utilisable(db, cv)
    if usable is None:
        sm.valeur, sm.detail = None, {"disponible": False, "erreur": err}
        return sm
    try:
        m = ai_client.match(cv.texte_extrait, cv.libelles_competences, offer)
    except AIUnavailable as e:
        sm.valeur, sm.detail = None, {"disponible": False, "erreur": e.reason}
        return sm
    detail = {"disponible": True, "match": m, "explication": None, "lang": langue_defaut()}
    try:
        detail["explication"] = ai_client.explain(m, cv.texte_extrait, offer, AUDIENCE_ORGANISME, langue_defaut())
    except AIUnavailable as e:
        detail["erreur_explication"] = e.reason
    sm.detail = detail
    sm.calculer(politique(db, cand.offre))
    return sm


def traduire_explication(db: Session, cand: Candidature) -> None:
    """CU23: the organisation-facing explanation of an application in the request's language, if it is
    not AI_LANG (asked once, stored in the ScoreMatching detail under "explications")."""
    lang, sm = _lang(), cand.score
    dm = (sm.detail if sm else None) or {}
    if lang == langue_defaut() or not dm.get("match") or (dm.get("explications") or {}).get(lang):
        return
    try:
        texte = ai_client.explain(dm["match"], cand.cv.texte_extrait, offer_payload(cand.offre), AUDIENCE_ORGANISME, lang)
    except AIUnavailable:
        return
    sm.detail = {**dm, "explications": {**(dm.get("explications") or {}), lang: texte}}
    db.commit()
