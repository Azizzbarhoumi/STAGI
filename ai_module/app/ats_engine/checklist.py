"""The evidence-based ATS checklist: every point is earned by one check, measured in code
whenever possible. Points, bands and word lists come from ``config/ats_checklist.yaml``."""
from __future__ import annotations

import re
from typing import Any

from app.ats_engine import texts
from app.ats_engine.layout import Layout, date_precision, fold
from app.schemas import ChecklistItem

_LINK = re.compile(r"(linkedin\.com/in/[\w\-%]+|github\.com/[\w\-]+|\blinkedin\s*:\s*\S+|\bgithub\s*:\s*\S+)", re.I)


def make_item(block: str, item_id: str, earned: float, max_pts: float, lang: str, evidence: str | None,
              how: str = "code", label_args: dict | None = None, **fix_args: Any) -> ChecklistItem:
    label, fix = texts.ITEMS[lang][item_id]
    earned = round(max(min(earned, max_pts), 0.0) if max_pts > 0 else earned, 2)
    return ChecklistItem(block=block, id=item_id, label=label.format(**(label_args or {})), earned=earned,
                         max=float(max_pts), how_checked=how, evidence=evidence,
                         fix=fix.format(**fix_args) if earned < max_pts else None)


def banded(share: float, bands: list[list[float]]) -> float:
    """Fraction of an item's points for a measured share: the first band whose minimum is met."""
    for minimum, fraction in bands:
        if share >= minimum - 1e-9:
            return fraction
    return 0.0


def pct(x: float) -> str:
    return f"{round(100 * x)} %"


def content_tables(lay: Layout) -> list[str]:
    """Tables holding CV content (a skill, a date or 12+ words), not layout grids."""
    from app.ats_engine.layout import has_date
    from app.skills import match_skills

    return [t for t in lay.table_texts if match_skills(t) or has_date(t) or len(t.split()) >= 12]


# ---- A. Parsing and format ---------------------------------------------------------------------
def parsing_items(lay: Layout, cfg: dict, lang: str) -> list[ChecklistItem]:
    pts = cfg["items"]
    names = texts.SECTION_NAMES[lang]
    out: list[ChecklistItem] = []
    add = out.append

    add(make_item("parsing", "single_column", pts["single_column"] if lay.columns == 1 else 0,
                  pts["single_column"], lang, f"{lay.columns} column(s) detected"))

    tables = content_tables(lay)
    add(make_item("parsing", "no_tables", 0 if tables else pts["no_tables"], pts["no_tables"], lang,
                  f"table: {tables[0][:80]}" if tables else f"{lay.tables} table(s), none with CV content"))

    add(make_item("parsing", "email_in_body", pts["email_in_body"] if lay.email else 0, pts["email_in_body"], lang,
                  lay.email or ("only in the page header/footer" if lay.contact_header_only else "not found")))
    add(make_item("parsing", "phone_in_body", pts["phone_in_body"] if lay.phone else 0, pts["phone_in_body"], lang,
                  lay.phone or ("only in the page header/footer" if lay.contact_header_only else "not found")))

    link = next((u for u in lay.links if re.search(r"linkedin\.com|github\.com", u, re.I)), None)
    m = _LINK.search(lay.text)
    found = link or (m.group(0) if m else None)
    add(make_item("parsing", "profile_link", pts["profile_link"] if found else 0, pts["profile_link"], lang,
                  found or "no LinkedIn or GitHub URL, handle or hyperlink"))

    present = {c for _, c in lay.headings if c}
    groups = cfg["heading_groups"]
    ok = [g for g in groups if (bool({"experience", "projects"} & present) if g == "experience_or_projects"
                                else g in present)]
    missing = [names[g] for g in groups if g not in ok]
    add(make_item("parsing", "standard_headings", pts["standard_headings"] * len(ok) / len(groups),
                  pts["standard_headings"], lang, f"{len(ok)}/{len(groups)} found: " + ", ".join(names[g] for g in ok),
                  missing=", ".join(missing)))

    entries = [e for s in ("education", "experience") for e in lay.entries.get(s, [])]
    prec = [date_precision(e) for e in entries]
    if entries:
        dated = sum(p is not None for p in prec) / len(entries)
        month = sum(p == "month" for p in prec) / len(entries)
        frac = 1.0 if month >= cfg["dates_min_share"] else (
            cfg["dates_year_only_credit"] if dated >= cfg["dates_min_share"] else 0.0)
        ev = f"{len(entries)} entries: {pct(dated)} dated, {pct(month)} to the month"
    else:
        frac, ev = 0.0, "no education or experience entry found"
    add(make_item("parsing", "dates", pts["dates"] * frac, pts["dates"], lang, ev))

    add(make_item("parsing", "length", pts["length"] if lay.pages <= cfg["max_pages"] else 0, pts["length"], lang,
                  f"{lay.pages} page(s)"))
    add(make_item("parsing", "clean_bullets", 0 if lay.unusual_symbols else pts["clean_bullets"], pts["clean_bullets"],
                  lang, ("symbols: " + " ".join(lay.unusual_symbols)) if lay.unusual_symbols else "plain bullets only",
                  chars=" ".join(lay.unusual_symbols)))
    return out


# ---- B. Content quality (code part) -------------------------------------------------------------
def content_code_items(lay: Layout, cfg: dict, lang: str) -> list[ChecklistItem]:
    from app.ats_engine.content import context_bullets, is_action, is_quantified, names_tech, word_count

    pts, bands = cfg["items"], cfg["bands"]
    bullets = context_bullets(lay)
    n = len(bullets)
    verbs = {fold(v) for v in cfg["verbs"]["fr"] + cfg["verbs"]["en"]}
    lo, hi = cfg["bullet_words_min"], cfg["bullet_words_max"]
    checks = {
        "action_verbs": [is_action(b, verbs) for b in bullets],
        "quantified": [is_quantified(b) for b in bullets],
        "named_tech": [names_tech(b) for b in bullets],
        "bullet_length": [lo <= word_count(b) <= hi for b in bullets],
    }
    out = []
    for item_id, oks in checks.items():
        share = sum(oks) / n if n else 0.0
        bad = n - sum(oks)
        example = next((b for b, ok in zip(bullets, oks) if not ok), None)
        ev = f"{sum(oks)}/{n} bullets ({pct(share)})" if n else "no bullet in Experience or Projects"
        if example:
            ev += f"; e.g. not met: \"{example[:70]}\""
        out.append(make_item("content", item_id, pts[item_id] * banded(share, bands[item_id]), pts[item_id], lang,
                             ev, bad=bad, n=n))
    return out


# ---- C. Skills and keywords ---------------------------------------------------------------------
def _has_word(folded: str, words: list[str]) -> str | None:
    for w in words:
        if re.search(rf"(?<![\w]){re.escape(fold(w))}(?![\w])", folded):
            return w
    return None


def skills_items(lay: Layout, offer, w: dict, lang: str) -> tuple[list[ChecklistItem], dict]:
    """Block C items, plus the keyword facts reported elsewhere (hits, missing, stuffing)."""
    from app.ats_engine.content import context_bullets
    from app.ats_engine.keywords import KeywordResult, count_skill, match_offer, stuffing, stuffing_penalty
    from app.ats_engine.layout import has_date
    from app.schemas import KeywordHit
    from app.skills import match_skills

    scfg = w["skills"]
    bullets_text = "\n".join(context_bullets(lay))
    out: list[ChecklistItem] = []
    facts: dict = {"hits": [], "missing": [], "stuffed": []}
    if offer is not None:
        pts = scfg["offer_items"]
        kw = match_offer(lay, offer, w["stuffing"]["max_repeats"])
        found = [h.skill for h in kw.hits]
        req = offer.required_skills
        share = len(found) / len(req) if req else 1.0
        out.append(make_item("skills", "required_literal", pts["required_literal"] * share, pts["required_literal"],
                             lang, f"{len(found)}/{len(req)} found: " + (", ".join(found) or "none"),
                             missing=", ".join(kw.missing)))
        in_ctx = [s for s in found if count_skill(bullets_text, s)]
        listed_only = [s for s in found if s not in in_ctx]
        share = len(in_ctx) / len(found) if found else 0.0
        out.append(make_item("skills", "in_context", pts["in_context"] * share, pts["in_context"], lang,
                             f"{len(in_ctx)}/{len(found)} found skills used in a bullet"
                             + (f"; only listed: {', '.join(listed_only)}" if listed_only else ""),
                             skills=", ".join(listed_only) or "-"))
        out.append(make_item("skills", "title_relevance", pts["title_relevance"] * kw.title_share,
                             pts["title_relevance"], lang, f"{pct(kw.title_share)} of the title words found",
                             title=offer.title))
        out.append(make_item("skills", "education_languages", pts["education_languages"] * kw.edu_lang_share,
                             pts["education_languages"], lang,
                             "not required by the offer" if not (offer.required_education_level or offer.required_languages)
                             else ("missing: " + ", ".join(kw.edu_lang_missing) if kw.edu_lang_missing else "all met"),
                             items=", ".join(kw.edu_lang_missing)))
        facts["hits"] = [KeywordHit(skill=h.skill, count=h.count, in_context=h.skill in in_ctx) for h in kw.hits]
        facts["missing"] = kw.missing
    else:
        pts = scfg["generic_items"]
        kw = KeywordResult()
        stuffing(lay, kw, w["stuffing"]["max_repeats"])
        skills_lines = lay.sections.get("skills", [])
        groups = [ln for ln in skills_lines if re.match(r"^[^:]{2,40}:\s*\S", ln)]
        ok = len(groups) >= scfg["structured_min_groups"]
        out.append(make_item("skills", "structured_section", pts["structured_section"] if ok else 0,
                             pts["structured_section"], lang,
                             f"{len(groups)} categorised line(s) in the skills section" if skills_lines
                             else "no skills section recognised"))
        detected = match_skills(lay.text)
        out.append(make_item("skills", "breadth", pts["breadth"] if len(detected) >= scfg["breadth_min"] else 0,
                             pts["breadth"], lang, f"{len(detected)} skills: " + ", ".join(detected[:12]),
                             label_args={"min": scfg["breadth_min"]}, n=len(detected)))
        in_ctx = [s for s in detected if count_skill(bullets_text, s)]
        share = len(in_ctx) / len(detected) if detected else 0.0
        listed_only = [s for s in detected if s not in in_ctx]
        out.append(make_item("skills", "in_context", pts["in_context"] * share, pts["in_context"], lang,
                             f"{len(in_ctx)}/{len(detected)} skills used in a bullet",
                             skills=", ".join(listed_only[:4]) or "-"))
        work_entries = [e for s in ("experience", "projects") for e in lay.entries.get(s, [])]
        dated = [e for e in work_entries if has_date(e)]
        out.append(make_item("skills", "two_entries", pts["two_entries"] if len(dated) >= 2 else 0, pts["two_entries"],
                             lang, f"{len(dated)} dated project/experience entries", n=len(dated)))
        edu_ok = next((e for e in lay.entries.get("education", [])
                       if has_date(e) and _has_word(fold(e), scfg["degree_words"])
                       and (_has_word(fold(e), scfg["institution_words"]) or re.search(r"\b[A-Z]{3,}\b", e))), None)
        out.append(make_item("skills", "education_complete", pts["education_complete"] if edu_ok else 0,
                             pts["education_complete"], lang,
                             edu_ok[:90] if edu_ok else "no entry with institution, degree and dates"))
        present = {c for _, c in lay.headings if c}
        extra = next((h for h in scfg["extras_headings"] if h in present), None) or _has_word(fold(lay.text),
                                                                                         scfg["extras_words"])
        out.append(make_item("skills", "extras", pts["extras"] if extra else 0, pts["extras"], lang,
                             f"found: {extra}" if extra else "no certification, award or activity found"))
        exp_dated = [e for e in lay.entries.get("experience", []) if has_date(e)]
        work = exp_dated[0] if exp_dated else next(
            (e for e in work_entries if has_date(e) and _has_word(fold(e), scfg["work_words"])), None)
        out.append(make_item("skills", "work_experience", pts["work_experience"] if work else 0,
                             pts["work_experience"], lang, work[:90] if work else "no dated work or internship entry"))
    pen = stuffing_penalty(kw, w["stuffing"])
    facts["stuffed"] = kw.stuffed
    if pen:
        why = ", ".join(kw.stuffed) if kw.stuffed else f"skills section = {pct(kw.skills_section_share)} of the text"
        out.append(make_item("skills", "stuffing", -pen, 0, lang, why, skills=why))
    return out, facts


# ---- B. Content quality (LLM + verified quote) ----------------------------------------------------
NL = chr(10)


def llm_items(lay: Layout, provider, cfg: dict, lang: str, notes: list[str]) -> list[ChecklistItem]:
    """Project completeness, targeted summary and spelling. The LLM answers yes/no with a quote;
    code keeps only quotes found in the CV and computes the points."""
    from app.ats_engine.llm import checklist_checks, line_break_artifact, normalize_quote, verified

    pts = cfg["items"]
    proj_section = "projects" if lay.sections.get("projects") else "experience"
    projects_text = NL.join(lay.sections.get(proj_section, []))
    code_projects = lay.entries.get(proj_section, [])
    summary_lines = lay.sections.get("profile", [])
    first_lines = NL.join(summary_lines[: cfg["profile_max_lines"]])

    out, note = (None, None)
    if provider is not None and lay.text.strip():
        out, note = checklist_checks(provider, projects_text, NL.join(summary_lines), lay.text)
    if note:
        notes.append(texts.CHECKLIST_NOTES[lang][note])
    skipped = "not checked (" + ("replay cache miss" if note == "checklist_cache_miss" else "LLM unavailable") + ")"

    # project completeness
    if not projects_text:
        proj = make_item("content", "project_completeness", 0, pts["project_completeness"], lang,
                         "no Projects or Experience section", how="llm+quote", detail="")
    elif out is None:
        proj = make_item("content", "project_completeness", 0, pts["project_completeness"], lang, skipped,
                         how="llm+quote", detail="")
    else:
        n = max(len(code_projects), len(out.projects)) or 1
        complete, gaps, example = 0, [], None
        for p in out.projects:
            parts = {"goal": p.goal, "technologies": p.technologies, "result_or_role": p.result_or_role}
            lacking = [k for k, c in parts.items() if not (c.ok and verified(c.quote, projects_text))]
            if lacking:
                gaps.append(f"{(p.name or '?')[:40]}: no {'/'.join(lacking)}")
            else:
                complete += 1
                example = example or p.result_or_role.quote
        share = complete / n
        frac = 1.0 if complete >= n else (0.5 if share > cfg["project_completeness_half_share"] else 0.0)
        ev = f"{complete}/{n} projects state goal, technologies and result/role"
        if gaps:
            ev += "; " + "; ".join(gaps[:3])
        elif example:
            ev += f'; e.g. "{normalize_quote(example)[:60]}"'
        proj = make_item("content", "project_completeness", pts["project_completeness"] * frac,
                         pts["project_completeness"], lang, ev, how="llm+quote",
                         detail=("Incomplete: " + "; ".join(gaps[:3]) + ".") if gaps else "")

    # targeted summary
    if not summary_lines:
        prof = make_item("content", "specific_profile", 0, pts["specific_profile"], lang, "no summary section",
                         how="llm+quote")
    elif out is None:
        prof = make_item("content", "specific_profile", 0, pts["specific_profile"], lang, skipped, how="llm+quote")
    else:
        t = out.profile_target
        ok = t.ok and verified(t.quote, first_lines)
        ev = (f'"{normalize_quote(t.quote)[:80]}"' if ok else
              (f'quote not in the first {cfg["profile_max_lines"]} lines: "{normalize_quote(t.quote)[:60]}"'
               if t.ok and t.quote else "no target role or domain named"))
        prof = make_item("content", "specific_profile", pts["specific_profile"] if ok else 0, pts["specific_profile"],
                         lang, ev, how="llm+quote")

    # spelling and grammar
    if out is None:
        spell = make_item("content", "spelling", 0, pts["spelling"], lang, skipped, how="llm+quote", errors="-")
    else:
        errs = [e for e in out.spelling_errors
                if verified(e.quote, lay.text) and not line_break_artifact(e.quote)
                and normalize_quote(e.quote) != normalize_quote(e.correction)]
        n_err = len(errs)
        frac = next((f for limit, f in cfg["spelling_bands"] if n_err <= limit), 0.0)
        listed = "; ".join(f'"{e.quote}" -> "{e.correction}"' for e in errs[:4])
        spell = make_item("content", "spelling", pts["spelling"] * frac, pts["spelling"], lang,
                          f"{n_err} verified error(s)" + (f": {listed}" if listed else ""), how="llm+quote",
                          errors=listed or "-")
    return [proj, prof, spell]
