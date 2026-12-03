"""Simulated ATS analysis: parse the PDF like an ATS, then match it against an offer.

Offer mode (an offer is given): parsing 30 + keyword match 50 + content 20.
Generic mode (no offer):         parsing 40 + structure/completeness 30 + content 30.
All points and penalties come from ``config/ats_weights.yaml``; the total is always computed
here from the subscores, never by the LLM. See ``app/ats_engine/`` for each block.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.ats_engine import texts
from app.ats_engine.content import ContentStats, content_stats
from app.ats_engine.keywords import KeywordResult, keyword_points, match_offer, stuffing, stuffing_penalty
from app.ats_engine.layout import Layout, parse_layout
from app.ats_engine.llm import judge_content, near_misses
from app.ats_engine.weights import load_weights
from app.providers.base import LLMProvider
from app.schemas import ATSReport, Issue, Offer, ParsedView
from app.skills import match_skills

_CORE = ("profile", "education", "experience_or_projects", "skills", "languages")


def analyse_cv(pdf_bytes: bytes, offer: Offer | None = None, lang: str = "fr",
               provider: LLMProvider | None = None) -> ATSReport:
    """Simulate how an ATS would read this CV (and rank it for ``offer`` if given)."""
    if lang not in ("fr", "en"):
        raise ValueError("lang must be 'fr' or 'en'")
    w = load_weights()
    pcfg = w["parsing"]
    layout = parse_layout(pdf_bytes, pcfg["min_text_chars"], pcfg["header_footer_band"], pcfg["max_pages_ok"])
    mode = "offer" if offer is not None else "generic"
    blocks = w["offer_mode" if offer else "generic_mode"]["blocks"]
    if provider is None and layout.has_text_layer:
        from app.providers import get_provider

        provider = get_provider()

    notes: list[str] = []
    issues = _issues(layout, blocks["parsing"], pcfg, lang)
    subscores = {"parsing": max(0.0, blocks["parsing"] - sum(i.penalty for i in issues))}
    candidates: list[tuple[float, str]] = [(i.penalty, i.fix) for i in issues if i.penalty > 0]

    kw: KeywordResult | None = None
    near: list[str] = []
    if offer is not None:
        kw = match_offer(layout, offer, w)
        subscores["keywords"] = keyword_points(kw, w["offer_mode"]["keywords"], blocks["keywords"],
                                               len(offer.required_skills), w["stuffing"])
        if layout.has_text_layer and kw.missing:
            near, note = near_misses(provider, layout.text, kw.missing)
            if note:
                notes.append(texts.NOTES[lang][note])
        candidates += _keyword_suggestions(kw, offer, near, w, lang)
    else:
        kw = KeywordResult()
        stuffing(layout, kw, w["stuffing"]["max_repeats"])
        subscores["structure"], extra = _structure(layout, kw, blocks["structure"], w, lang)
        candidates += extra

    stats = content_stats(layout, w["content"])
    subscores["content"], extra = _content(layout, stats, blocks["content"], w, provider, notes, lang)
    candidates += extra

    if not layout.has_text_layer:  # the ATS read nothing: no keyword, structure or content credit
        subscores = {k: 0.0 for k in subscores}
    total = sum(subscores.values())
    if not layout.has_text_layer:
        cap = pcfg["scanned_total_cap"]
        total = min(total, cap)
        notes.append(texts.NOTES[lang]["scanned_cap"].format(cap=cap))

    suggestions = [msg for _, msg in sorted(candidates, key=lambda c: -c[0])]
    return ATSReport(
        score_ats=int(round(max(0.0, min(100.0, total)))),
        mode=mode,
        subscores={k: round(v, 1) for k, v in subscores.items()},
        max_points={k: float(v) for k, v in blocks.items()},
        parsing_issues=issues,
        keyword_hits=kw.hits if offer else [],
        missing_keywords=kw.missing if offer else [],
        near_misses=near,
        ats_view=_view(layout),
        points_forts=_strengths(layout, issues, kw if offer else None, offer, stats, lang),
        suggestions=list(dict.fromkeys(suggestions))[:5],
        notes=notes,
        date_analyse=datetime.now(timezone.utc),
    )


# ---- block 1 ------------------------------------------------------------------------------------
def _issues(layout: Layout, block: float, pcfg: dict, lang: str) -> list[Issue]:
    pen = pcfg["penalties"]
    names = texts.SECTION_NAMES[lang]
    out: list[Issue] = []
    heading_budget = pen["nonstandard_heading_max"]
    for spec in layout.issues:
        frac = pen.get(spec.key, 0.0)
        if spec.key == "nonstandard_heading":
            frac = min(frac, heading_budget)
            heading_budget -= frac
        if spec.key == "undated_entries":
            frac = pen["undated_entries"] * spec.params["share"]
        params = dict(spec.params)
        params["hint_name"] = names.get(params.get("hint") or "", " / ".join(
            names[k] for k in ("education", "experience", "projects", "skills")))
        params["section_name"] = names.get(params.get("section", ""), params.get("section", ""))
        msg, fix = texts.ISSUES[lang][spec.key]
        out.append(Issue(severity=spec.severity, category=spec.category, message=msg.format(**params),
                         fix=fix.format(**params), penalty=round(frac * block, 2)))
    return out


# ---- block 2 (offer mode) ----------------------------------------------------------------------
def _keyword_suggestions(kw: KeywordResult, offer: Offer, near: list[str], w: dict,
                         lang: str) -> list[tuple[float, str]]:
    cfg = w["offer_mode"]["keywords"]
    t = texts.SUGGESTIONS[lang]
    n = max(1, len(offer.required_skills))
    per_skill = (cfg["hard_skills"] + cfg["evidence"]) / n
    out = []
    for skill in kw.missing:
        key = "near_miss" if skill in near else "missing_skill"
        # a near miss is the cheapest fix, so it ranks a little higher
        out.append((per_skill * (1.1 if key == "near_miss" else 1.0), t[key].format(skill=skill)))
    listed_only = [h.skill for h in kw.hits if not h.in_context]
    if listed_only:
        gain = cfg["evidence"] / n * (1 - cfg["evidence_partial"]) * len(listed_only)
        out.append((gain, t["evidence"].format(skills=", ".join(listed_only))))
    if kw.title_share < 1:
        out.append((cfg["title_relevance"] * (1 - kw.title_share), t["title"].format(title=offer.title)))
    if kw.edu_lang_missing:
        out.append((cfg["education_languages"] * (1 - kw.edu_lang_share),
                    t["edu_lang"].format(items=", ".join(kw.edu_lang_missing))))
    pen = stuffing_penalty(kw, w["stuffing"])
    if pen:
        out.append((pen, t["stuffing"].format(skills=", ".join(kw.stuffed) or "Compétences")))
    return out


# ---- block 2 (generic mode) --------------------------------------------------------------------
def _structure(layout: Layout, kw: KeywordResult, block: float, w: dict,
               lang: str) -> tuple[float, list[tuple[float, str]]]:
    c = w["generic_mode"]["structure"]
    t = texts.SUGGESTIONS[lang]
    found = {canon for _, canon in layout.headings if canon}
    has = {"profile": "profile" in found, "education": "education" in found,
           "experience_or_projects": bool({"experience", "projects"} & found),
           "skills": "skills" in found, "languages": "languages" in found}
    entries = [e for s in ("education", "experience") for e in layout.entries.get(s, [])]
    from app.ats_engine.layout import has_date

    dated = sum(has_date(e) for e in entries) / len(entries) if entries else 0.0
    n_skills = len(match_skills(layout.text))
    words = len(layout.text.split())
    parts = {
        "sections": c["sections"] * sum(has.values()) / len(has),
        "email": c["email"] * bool(layout.email),
        "phone": c["phone"] * bool(layout.phone),
        "dated": c["dated_entries"] * dated,
        "skills": c["skills"] * min(1.0, n_skills / c["skills_target"]),
        "length": c["length"] * min(1.0, words / c["words_target"]),
    }
    score = sum(parts.values()) * block / 30.0 - stuffing_penalty(kw, w["stuffing"])
    out = []
    if parts["skills"] < c["skills"]:
        out.append((c["skills"] - parts["skills"], t["skills_count"].format(n=n_skills)))
    if parts["length"] < c["length"] and layout.has_text_layer:
        out.append((c["length"] - parts["length"], t["length"].format(words=words)))
    pen = stuffing_penalty(kw, w["stuffing"])
    if pen:
        out.append((pen, t["stuffing"].format(skills=", ".join(kw.stuffed) or "-")))
    return max(0.0, min(block, score)), out


# ---- block 3 ---------------------------------------------------------------------------------
def _content(layout: Layout, stats: ContentStats, block: float, w: dict, provider: LLMProvider | None,
             notes: list[str], lang: str) -> tuple[float, list[tuple[float, str]]]:
    cfg = w["content"]
    share = stats.score
    if cfg.get("use_llm", True) and layout.bullets and provider is not None:
        judgment, note = judge_content(provider, [b for _, b in layout.bullets])
        if judgment is not None:
            llm = (judgment.clarity + judgment.impact) / 20.0
            share = cfg["heuristic_weight"] * stats.score + cfg["llm_weight"] * llm
        elif note:
            notes.append(texts.NOTES[lang][note])
    t = texts.SUGGESTIONS[lang]
    h = cfg["heuristics"]
    weight = cfg["heuristic_weight"] if cfg.get("use_llm", True) else 1.0
    out = []
    if stats.bullets:
        n_q = stats.bullets - round(stats.quantified_share * stats.bullets)
        if n_q:
            out.append((block * weight * h["quantified"] * (1 - stats.quantified_share),
                        t["quantify"].format(n=n_q, total=stats.bullets)))
        n_a = stats.bullets - round(stats.action_share * stats.bullets)
        if n_a:
            out.append((block * weight * h["action_verbs"] * (1 - stats.action_share),
                        t["action"].format(n=n_a, total=stats.bullets)))
    return block * share, out


# ---- report helpers -----------------------------------------------------------------------------
def _view(layout: Layout) -> ParsedView:
    return ParsedView(
        name=layout.name,
        email=layout.email,
        phone=layout.phone,
        sections_found=[c for _, c in layout.headings if c],
        education_entries=layout.entries.get("education", []),
        experience_count=len(layout.entries.get("experience", [])),
        project_count=len(layout.entries.get("projects", [])),
        skills=match_skills(layout.text) if layout.has_text_layer else [],
        pages=layout.pages,
        columns=layout.columns,
        text_chars=layout.chars,
    )


def _strengths(layout: Layout, issues: list[Issue], kw: KeywordResult | None, offer: Offer | None,
               stats: ContentStats, lang: str) -> list[str]:
    s = texts.STRENGTHS[lang]
    names = texts.SECTION_NAMES[lang]
    out = []
    if layout.has_text_layer and not any(i.severity in ("critical", "warning") for i in issues):
        out.append(s["clean_parse"])
    found = [c for _, c in layout.headings if c]
    if {"education", "skills"} <= set(found) and ({"experience", "projects"} & set(found)) \
            and not any(i.category == "headings" for i in issues):
        out.append(s["all_sections"].format(sections=", ".join(names[c] for c in found)))
    if kw is not None and offer is not None and offer.required_skills and kw.hits:
        if len(kw.hits) / len(offer.required_skills) >= 0.6:
            out.append(s["keywords"].format(k=len(kw.hits), n=len(offer.required_skills),
                                            skills=", ".join(h.skill for h in kw.hits)))
        in_ctx = sum(h.in_context for h in kw.hits)
        if in_ctx >= 2:
            out.append(s["evidence"].format(k=in_ctx))
    q = round(stats.quantified_share * stats.bullets)
    if q >= 2:
        out.append(s["quantified"].format(q=q, n=stats.bullets))
    if layout.email and layout.phone:
        out.append(s["contact"])
    return out[:4]
