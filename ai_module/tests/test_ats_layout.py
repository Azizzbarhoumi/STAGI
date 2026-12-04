"""Block 1: deterministic parsing checks on purpose-built PDFs."""
from pathlib import Path

import pytest

from app.ats_engine.layout import has_date, parse_layout
from tests.ats_pdfs import CONTACT, SECTIONS, cv_pdf, replace_section

VARIANTS = Path(__file__).resolve().parent.parent / "data" / "cvs" / "variants"


def keys(layout) -> set[str]:
    return {i.key for i in layout.issues}


def test_clean_cv_has_no_issue() -> None:
    lay = parse_layout(cv_pdf())
    assert keys(lay) == set()
    assert lay.name == "Test Student"
    assert lay.email == "test.student@example.com" and lay.phone
    assert [c for _, c in lay.headings] == ["profile", "education", "experience", "projects", "skills", "languages"]
    assert lay.columns == 1 and lay.tables == 0


def test_original_sami_cv_is_clean(sami_pdf: bytes) -> None:
    assert keys(parse_layout(sami_pdf)) == set()


def test_multi_column_is_detected() -> None:
    lay = parse_layout((VARIANTS / "two_column.pdf").read_bytes())
    assert lay.columns == 2 and "multi_column" in keys(lay)
    assert lay.name == "Sami Ben Salah"  # found even though the sidebar comes first


def test_table_graphics_and_header_contact() -> None:
    lay = parse_layout((VARIANTS / "table_graphics.pdf").read_bytes())
    assert {"table", "graphics", "contact_in_header_footer"} <= keys(lay)
    assert lay.email is None and lay.contact_header_only  # the body has no contact details
    assert "missing_email" not in keys(lay)  # reported once, as a header problem


def test_contact_only_in_header() -> None:
    lay = parse_layout(cv_pdf(contact=None, header=CONTACT))
    assert "contact_in_header_footer" in keys(lay) and lay.email is None


def test_no_text_layer_is_critical() -> None:
    lay = parse_layout((VARIANTS / "scanned.pdf").read_bytes())
    assert not lay.has_text_layer
    assert [(i.key, i.severity) for i in lay.issues] == [("no_text_layer", "critical")]


def test_nonstandard_headings_and_missing_sections() -> None:
    sections = replace_section(replace_section(SECTIONS, "Formation", "Mon parcours"), "Compétences", "Outils")
    lay = parse_layout(cv_pdf(sections))
    bad = [i for i in lay.issues if i.key == "nonstandard_heading"]
    assert [(i.params["heading"], i.params["hint"]) for i in bad] == [("Mon parcours", "education"),
                                                                      ("Outils", "skills")]
    missing = {i.params["section"] for i in lay.issues if i.key == "missing_core_section"}
    assert missing == {"education", "skills"}


def test_unparseable_dates() -> None:
    sections = replace_section(SECTIONS, "Formation", new_lines=[
        "<b>Depuis un moment</b> · Cycle ingénieur, Tunis", "<b>Avant</b> · Classes préparatoires, Tunis"])
    issue = next(i for i in parse_layout(cv_pdf(sections)).issues if i.key == "undated_entries")
    assert issue.params["n"] == 2 and issue.params["total"] == 3


def test_missing_email_and_phone() -> None:
    assert {"missing_email", "missing_phone"} <= keys(parse_layout(cv_pdf(contact="Tunis")))


@pytest.mark.parametrize("text,ok", [("2024 – 2027", True), ("07/2025 – 08/2025", True), ("Juil. 2025", True),
                                     ("Sept 2024 - présent", True), ("Depuis un moment", False)])
def test_has_date(text: str, ok: bool) -> None:
    assert has_date(text) is ok


def test_bold_body_size_headings_and_combined_headings() -> None:
    """LaTeX/Word templates: bold headings in the body font size, "Experience & Projects"."""
    from reportlab.lib.styles import ParagraphStyle

    import tests.ats_pdfs as pdfs

    old = pdfs.H
    pdfs.H = ParagraphStyle("hb", parent=pdfs.P, fontName="Helvetica-Bold")
    try:
        sections = [(h, lines) for h, lines in SECTIONS if h not in ("Projets", "Langues")]
        sections = replace_section(sections, "Expérience", "Experience & Projects")
        sections = replace_section(sections, "Profil", "Professional Profile")
        sections.append(("Certifications, Leadership & Languages", ["Arabic, French, English"]))
        lay = parse_layout(cv_pdf(sections))
    finally:
        pdfs.H = old
    found = [c for _, c in lay.headings]
    assert found == ["profile", "education", "experience", "projects", "skills", "certifications", "languages"]
    assert keys(lay) == set()


def test_right_aligned_date_joins_its_entry() -> None:
    from app.ats_engine.layout import Line, _merge_dates

    row = [Line("ENSIT, Tunis | Engineering Degree", 10, True, (40, 200, 300, 212), 0, 842),
           Line("2024 – 2027", 10, False, (500, 200, 555, 212), 0, 842)]
    assert [ln.text for ln in _merge_dates(row)] == ["ENSIT, Tunis | Engineering Degree | 2024 – 2027"]
