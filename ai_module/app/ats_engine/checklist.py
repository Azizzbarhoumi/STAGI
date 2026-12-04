"""The evidence-based ATS checklist: every point is earned by one check, measured in code
whenever possible. Points, bands and word lists come from ``config/ats_checklist.yaml``."""
from __future__ import annotations

import re
from typing import Any

from app.ats_engine import texts
from app.ats_engine.layout import Layout, date_precision, fold
from app.schemas import ChecklistItem

_LINK = re.compile(r"(linkedin\.com/in/|github\.com/|\blinkedin\s*:\s*\S+|\bgithub\s*:\s*\S+)", re.I)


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


# ---- A. Parsing and format ---------------------------------------------------------------------
def parsing_items(lay: Layout, cfg: dict, lang: str) -> list[ChecklistItem]:
    pts = cfg["items"]
    names = texts.SECTION_NAMES[lang]
    out: list[ChecklistItem] = []
    add = out.append

    add(make_item("parsing", "single_column", pts["single_column"] if lay.columns == 1 else 0,
                  pts["single_column"], lang, f"{lay.columns} column(s) detected"))

    from app.ats_engine.layout import has_date
    from app.skills import match_skills

    content_tables = [t for t in lay.table_texts if match_skills(t) or has_date(t) or len(t.split()) >= 12]
    add(make_item("parsing", "no_tables", 0 if content_tables else pts["no_tables"], pts["no_tables"], lang,
                  f"table: {content_tables[0][:80]}" if content_tables else f"{lay.tables} table(s), none with CV content"))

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
