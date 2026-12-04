"""Evidence-based ATS checklist.

The score starts at 0 and every point is earned by one check reported in ``items``:
A. parsing and format (25, code), B. content quality (35, code + LLM answers backed by quotes
that code verifies), C. skills and keywords (40, code; offer mode or generic mode).
Points, bands and word lists come from ``config/ats_checklist.yaml``. The LLM never returns a
score, a block total or the overall total: those are sums computed here.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.ats_engine import texts
from app.ats_engine.checklist import (content_code_items, content_tables, llm_items, make_item, parsing_items,
                                      skills_items)
from app.ats_engine.layout import Layout, parse_layout
from app.ats_engine.llm import near_misses
from app.ats_engine.weights import load_weights
from app.providers.base import LLMProvider
from app.schemas import ATSCriteria, ATSReport, ChecklistItem, Issue, LayoutMultiplier, Offer, ParsedView
from app.skills import match_skills

# Layout issue -> checklist items whose lost points it explains.
_ISSUE_ITEM = {
    "multi_column": ["single_column"], "table": ["no_tables"],
    "contact_in_header_footer": ["email_in_body", "phone_in_body"],
    "missing_email": ["email_in_body"], "missing_phone": ["phone_in_body"],
    "missing_core_section": ["standard_headings"], "undated_entries": ["dates"],
    "unusual_symbols": ["clean_bullets"], "too_long": ["length"],
}
# Legacy 0-20 criteria: each one is 20 x the earned share of a fixed group of items.
_CRITERIA = {
    "structure": ["single_column", "no_tables", "standard_headings", "dates", "length", "clean_bullets"],
    "clarte": ["action_verbs", "bullet_length", "specific_profile", "spelling"],
    "impact": ["quantified", "named_tech", "project_completeness"],
    "mots_cles": ["required_literal", "in_context", "title_relevance", "structured_section", "breadth", "stuffing"],
    "completude": ["email_in_body", "phone_in_body", "profile_link", "education_languages", "two_entries",
                   "education_complete", "extras", "work_experience"],
}
_LLM_ITEMS = {"project_completeness", "specific_profile", "spelling"}


def analyse_cv(pdf_bytes: bytes, offer: Offer | None = None, lang: str = "fr",
               provider: LLMProvider | None = None) -> ATSReport:
    """Run the checklist on a PDF CV, against ``offer`` if given (offer mode), else generic mode."""
    if lang not in ("fr", "en"):
        raise ValueError("lang must be 'fr' or 'en'")
    w = load_weights()
    mode = "offer" if offer is not None else "generic"
    blocks_max = w["blocks"][mode]
    pcfg = w["parsing"]
    lay = parse_layout(pdf_bytes, w["gate"]["min_text_chars"], pcfg["header_footer_band"], pcfg["max_pages"])
    notes: list[str] = []
    near: list[str] = []
    facts: dict = {"hits": [], "missing": [], "stuffed": []}

    if lay.has_text_layer:
        if provider is None:
            from app.providers import get_provider

            provider = get_provider()
        items = parsing_items(lay, pcfg, lang) + content_code_items(lay, w["content"], lang)
        items += llm_items(lay, provider, w["content"], lang, notes)
        skill_items, facts = skills_items(lay, offer, w, lang)
        items += skill_items
        if offer is not None and facts["missing"]:
            near, note = near_misses(provider, lay.text, facts["missing"])
            if note:
                notes.append(texts.NOTES[lang][note])
    else:
        items = _empty_items(w, mode, lang, lay.chars)

    multipliers = _multipliers(lay, w["layout_multipliers"]) if lay.has_text_layer else []
    blocks = {}
    for b, m in blocks_max.items():
        raw = max(0.0, sum(i.earned for i in items if i.block == b))
        factor = 1.0
        for mult in multipliers:
            if b in mult.blocks:
                factor *= mult.factor
        blocks[b] = {"earned": round(raw * factor, 2), "max": float(m), "items_sum": round(raw, 2)}
    total = sum(b["earned"] for b in blocks.values())
    if not lay.has_text_layer:
        cap = w["gate"]["scanned_total_cap"]
        total = min(total, cap)
        notes.append(texts.NOTES[lang]["scanned_cap"].format(cap=cap))
    score = int(round(max(0.0, min(100.0, total))))
    issues = _issues(lay, items, lang)
    return ATSReport(
        score_ats=score,
        label=_label(score, w["labels"]),
        mode=mode,
        blocks=blocks,
        items=items,
        multipliers=multipliers,
        issues=issues,
        near_misses=near,
        points_forts=_strengths(items),
        suggestions=_suggestions(items, near, lang),
        notes=notes,
        date_analyse=datetime.now(timezone.utc),
        criteres=_criteria(items),
        subscores={b: v["earned"] for b, v in blocks.items()},
        max_points={b: v["max"] for b, v in blocks.items()},
        parsing_issues=issues,
        keyword_hits=facts["hits"],
        missing_keywords=facts["missing"],
        ats_view=_view(lay),
    )


def _empty_items(w: dict, mode: str, lang: str, chars: int) -> list[ChecklistItem]:
    """No text layer: the ATS read nothing, so every item is reported with 0 points."""
    ev = f"no extractable text ({chars} characters): image-only PDF"
    groups = [("parsing", w["parsing"]["items"]), ("content", w["content"]["items"]),
              ("skills", w["skills"][f"{mode}_items"])]
    fix_args = {k: "-" for k in ("missing", "chars", "bad", "n", "detail", "errors", "skills", "title", "items")}
    return [make_item(block, item_id, 0, pts, lang, ev, how="llm+quote" if item_id in _LLM_ITEMS else "code",
                      label_args={"min": w["skills"]["breadth_min"]}, **fix_args)
            for block, group in groups for item_id, pts in group.items()]


def _multipliers(lay: Layout, cfg: dict) -> list[LayoutMultiplier]:
    """Layout reliability factors (YAML) for blocks B and C."""
    out = []
    if lay.columns > 1:
        out.append(LayoutMultiplier(id="multi_column", factor=cfg["multi_column"], blocks=cfg["blocks"],
                                    evidence=f"{lay.columns} text columns"))
    tables = content_tables(lay)
    if tables:
        out.append(LayoutMultiplier(id="content_table", factor=cfg["content_table"], blocks=cfg["blocks"],
                                    evidence=f"table: {tables[0][:80]}"))
    return out


def _label(score: int, labels: dict) -> str:
    best = "poor"
    for name, lower in sorted(labels.items(), key=lambda kv: kv[1]):
        if score >= lower:
            best = name
    return best


def _issues(lay: Layout, items: list[ChecklistItem], lang: str) -> list[Issue]:
    """Parser problems (existing structure); ``penalty`` = points lost on the related items."""
    lost = {i.id: i.max - i.earned for i in items if i.max > 0}
    names = texts.SECTION_NAMES[lang]
    out = []
    for spec in lay.issues:
        params = dict(spec.params)
        params["hint_name"] = names.get(params.get("hint") or "", " / ".join(
            names[k] for k in ("education", "experience", "projects", "skills")))
        params["section_name"] = names.get(params.get("section", ""), params.get("section", ""))
        msg, fix = texts.ISSUES[lang][spec.key]
        penalty = sum(lost.values()) if spec.key == "no_text_layer" else sum(
            lost.get(k, 0.0) for k in _ISSUE_ITEM.get(spec.key, []))
        out.append(Issue(severity=spec.severity, category=spec.category, message=msg.format(**params),
                         fix=fix.format(**params), penalty=round(penalty, 2)))
    return out


def _suggestions(items: list[ChecklistItem], near: list[str], lang: str) -> list[str]:
    """At most 5: near misses first (the cheapest fix), then the items that lost the most points."""
    lost = [i for i in items if i.fix and (i.max - i.earned > 0 or i.earned < 0)]
    lost.sort(key=lambda i: -(i.max - i.earned))
    out = [texts.SUGGESTIONS[lang]["near_miss"].format(skill=s) for s in near]
    out += [i.fix for i in lost]
    return list(dict.fromkeys(out))[:5]


def _strengths(items: list[ChecklistItem]) -> list[str]:
    full = sorted((i for i in items if i.max >= 3 and i.earned >= i.max), key=lambda i: -i.max)
    return [f"{i.label} ({i.evidence.split('; e.g.')[0]})" if i.evidence else i.label for i in full[:4]]


def _criteria(items: list[ChecklistItem]) -> ATSCriteria:
    by_id = {i.id: i for i in items}
    vals = {}
    for name, ids in _CRITERIA.items():
        group = [by_id[k] for k in ids if k in by_id]
        mx = sum(i.max for i in group)
        vals[name] = int(round(20 * max(0.0, sum(i.earned for i in group)) / mx)) if mx else 0
    return ATSCriteria(**vals)


def _view(lay: Layout) -> ParsedView:
    return ParsedView(
        name=lay.name,
        email=lay.email,
        phone=lay.phone,
        sections_found=list(dict.fromkeys(c for _, c in lay.headings if c)),
        education_entries=lay.entries.get("education", []),
        experience_count=len(lay.entries.get("experience", [])),
        project_count=len(lay.entries.get("projects", [])),
        skills=match_skills(lay.text) if lay.has_text_layer else [],
        pages=lay.pages,
        columns=lay.columns,
        text_chars=lay.chars,
    )
