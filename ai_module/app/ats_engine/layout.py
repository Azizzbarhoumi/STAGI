"""Block 1: simulate what an ATS parser sees in the PDF (deterministic, PyMuPDF).

``parse_layout`` returns the lines, the detected sections and a list of issue specs
(key, severity, category, params). Penalties are applied later from the YAML weights.
"""
from __future__ import annotations

import contextlib
import io
import re
import statistics
import unicodedata
from dataclasses import dataclass, field

import fitz

# ---- text helpers -------------------------------------------------------------------------


def fold(text: str) -> str:
    """Lower-case and strip accents ("Expérience" -> "experience")."""
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c)).lower()


# ---- section headings (EN/FR), folded --------------------------------------------------------
STANDARD_HEADINGS: dict[str, tuple[str, ...]] = {
    "profile": ("profil", "profile", "summary", "resume", "profil professionnel", "professional summary",
                "objectif", "objective", "about", "professional profile", "career objective", "personal profile"),
    "education": ("formation", "formations", "education", "etudes", "parcours academique",
                  "academic background", "diplomes"),
    "experience": ("experience", "experiences", "experience professionnelle", "experiences professionnelles",
                   "work experience", "professional experience", "stages", "stage", "internships",
                   "internship", "employment"),
    "projects": ("projets", "projects", "projets academiques", "academic projects", "projets personnels",
                 "personal projects", "projet"),
    "skills": ("competences", "competences techniques", "skills", "technical skills", "hard skills"),
    "languages": ("langues", "languages"),
    "contact": ("contact", "contacts", "coordonnees", "contact information", "contact details",
                "informations personnelles", "personal information", "personal details"),
    "certifications": ("certifications", "certificats", "certificates", "certification"),
    "interests": ("centres d'interet", "centres d’interet", "interests", "hobbies", "loisirs",
                  "activites", "activities", "vie associative"),
}
# Common non-standard headings and the standard heading to use instead.
NONSTANDARD_HINTS: dict[str, str] = {
    "parcours": "education", "mon parcours": "education", "cursus": "education",
    "ce que j'ai fait": "experience", "mes experiences": "experience", "my journey": "experience",
    "realisations": "projects", "mes projets": "projects", "what i built": "projects",
    "outils": "skills", "mes outils": "skills", "tools": "skills", "savoir-faire": "skills",
    "a propos de moi": "profile", "a propos": "profile", "about me": "profile", "qui suis-je": "profile",
    "divers": "languages", "autres": "languages", "misc": "languages",
}
CORE_SECTIONS = ("education", "experience_or_projects", "skills")

_BULLET_STD = "•-–*"
_DECORATIVE = set("➤►▶✓✔★☆❖◆◇■□●○◦→⇒✦✧❯➔➢✗✘♦")
_BULLET_RE = re.compile(r"^([•\-–*➤►▶✓✔★☆❖◆◇■□●○▪◦→⇒✦✧❯➔➢♦])\s*")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_PHONE = re.compile(r"(?<!\d)(\+\d{1,3}[\s.]?)?\(?\d{1,4}\)?([\s.-]?\d{2,4}){2,5}(?!\d)")
_YEAR = re.compile(r"\b(19|20)\d{2}\b")
_MONTHS = (r"janv?|janvier|fevr?|fevrier|feb|february|mars?|march|avr|avril|apr|april|mai|may|juin|june|jun|"
           r"juil|juillet|jul|july|aout|aug|august|sept?|septembre|september|oct|octobre|october|nov|"
           r"novembre|november|dec|decembre|december|january")
_DATE_PATTERNS = (
    re.compile(r"\b(0?[1-9]|1[0-2])\s*/\s*(19|20)\d{2}\b"),
    re.compile(rf"\b({_MONTHS})\.?\s+(19|20)\d{{2}}\b"),
    re.compile(r"\b(19|20)\d{2}\s*[-–—]\s*((19|20)\d{2}|present|aujourd'hui|now|current|en cours)\b"),
    re.compile(r"\b(19|20)\d{2}\b"),
)


def date_precision(text: str) -> str | None:
    """"month" (MM/YYYY or Month YYYY), "year" (a year or a year range) or None."""
    folded = fold(text)
    if any(p.search(folded) for p in _DATE_PATTERNS[:2]):
        return "month"
    if any(p.search(folded) for p in _DATE_PATTERNS[2:]):
        return "year"
    return None


def has_date(text: str) -> bool:
    """True if the line holds a date an ATS can parse (MM/YYYY, Month YYYY, YYYY-YYYY, YYYY)."""
    folded = fold(text)
    return any(p.search(folded) for p in _DATE_PATTERNS)


@dataclass
class Line:
    text: str
    size: float
    bold: bool
    bbox: tuple[float, float, float, float]
    page: int
    page_height: float


@dataclass
class IssueSpec:
    key: str
    severity: str
    category: str
    params: dict = field(default_factory=dict)


@dataclass
class Layout:
    pages: int
    text: str
    chars: int
    lines: list[Line]
    name: str | None = None
    email: str | None = None          # found in the page body (what the ATS keeps)
    phone: str | None = None
    contact_header_only: bool = False
    headings: list[tuple[str, str | None]] = field(default_factory=list)  # (text, canonical or None)
    sections: dict[str, list[str]] = field(default_factory=dict)          # canonical -> lines
    bullets: list[tuple[str, str]] = field(default_factory=list)          # (section, bullet text)
    entries: dict[str, list[str]] = field(default_factory=dict)           # section -> entry lines
    columns: int = 1
    tables: int = 0
    table_texts: list[str] = field(default_factory=list)   # text of each table found
    links: list[str] = field(default_factory=list)          # hyperlink targets (URIs)
    bars: int = 0
    small_images: int = 0
    unusual_symbols: list[str] = field(default_factory=list)
    issues: list[IssueSpec] = field(default_factory=list)

    @property
    def has_text_layer(self) -> bool:
        return not any(i.key == "no_text_layer" for i in self.issues)


# ---- extraction -------------------------------------------------------------------------------


def _lines(doc: fitz.Document) -> list[Line]:
    out: list[Line] = []
    for pno, page in enumerate(doc):
        h = page.rect.height
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                spans = [s for s in line["spans"] if s["text"].strip()]
                if not spans:
                    continue
                text = "".join(s["text"] for s in line["spans"]).strip()
                text = re.sub(r"\s+", " ", text)
                size = max(s["size"] for s in spans)
                bold = all((s["flags"] & 16) or "bold" in s["font"].lower() for s in spans)
                out.append(Line(text, size, bold, tuple(line["bbox"]), pno, h))
    return _merge_dates(out)


def _merge_dates(lines: list[Line]) -> list[Line]:
    """Join a short right-aligned date ("2024 – 2027") to the entry on the same row, as a
    text extractor reading the row left to right would."""
    out: list[Line] = []
    for ln in lines:
        row = next((o for o in reversed(out[-3:]) if o.page == ln.page and abs(o.bbox[1] - ln.bbox[1]) < 3
                    and o.bbox[2] < ln.bbox[0]), None)
        if row is not None and len(ln.text) <= 40 and has_date(ln.text):
            i = out.index(row)
            out[i] = Line(f"{row.text} | {ln.text}", row.size, row.bold,
                          (row.bbox[0], min(row.bbox[1], ln.bbox[1]), ln.bbox[2], max(row.bbox[3], ln.bbox[3])),
                          row.page, row.page_height)
            continue
        out.append(ln)
    return out


def _columns(doc: fitz.Document) -> int:
    """2 if some page has two text columns side by side over a large vertical span."""
    for page in doc:
        h = page.rect.height
        blocks = [b for b in page.get_text("blocks") if b[6] == 0 and b[4].strip()]
        edges = sorted({round(b[2]) for b in blocks})
        for g in edges:
            left = [b for b in blocks if b[2] <= g + 1]
            right = [b for b in blocks if b[0] >= g + 8]
            if sum(len(b[4]) for b in left) < 150 or sum(len(b[4]) for b in right) < 150:
                continue
            top = max(min(b[1] for b in left), min(b[1] for b in right))
            bottom = min(max(b[3] for b in left), max(b[3] for b in right))
            if bottom - top >= 0.15 * h:
                return 2
    return 1


def _tables(doc: fitz.Document) -> list[str]:
    """Text of every table (at least 2 rows and 2 columns) found by PyMuPDF."""
    out: list[str] = []
    for page in doc:
        if hasattr(page, "find_tables"):
            try:
                with contextlib.redirect_stdout(io.StringIO()):  # PyMuPDF prints an advert here
                    found = page.find_tables()
            except Exception:  # pragma: no cover - PyMuPDF table finder failure
                continue
            for t in found.tables:
                if t.row_count >= 2 and t.col_count >= 2:
                    cells = [c for row in t.extract() for c in row if c]
                    out.append(" | ".join(" ".join(str(c).split()) for c in cells))
    return out


def _graphics(doc: fitz.Document) -> tuple[int, int]:
    """(number of small filled bars, number of small images/icons)."""
    bars = icons = 0
    for page in doc:
        area = page.rect.width * page.rect.height
        for d in page.get_drawings():
            if d.get("fill") is None:
                continue
            r = d.get("rect")
            if r is not None and r.height <= 10 and r.width >= 8:
                bars += 1
        for info in page.get_image_info():
            x0, y0, x1, y1 = info["bbox"]
            if (x1 - x0) * (y1 - y0) < 0.02 * area:
                icons += 1
    return bars, icons


def _canonical(key: str) -> str | None:
    for canonical, variants in STANDARD_HEADINGS.items():
        if key in variants:
            return canonical
    return None


def _classify_all(text: str) -> list[str]:
    """Standard sections named by a heading. A combined heading ("Experience & Projects",
    "Certifications, Leadership & Languages") names each of its standard parts."""
    key = fold(text).strip(" :.-").replace("’", "'")
    one = _canonical(key)
    if one:
        return [one]
    parts = [p.strip() for p in re.split(r"\s*(?:&|,|/|\+|and|et)\s*", key) if p.strip()]
    if not 2 <= len(parts) <= 4:
        return []
    found = [c for c in (_canonical(p) for p in parts) if c]
    return list(dict.fromkeys(found))


def _classify_heading(text: str) -> str | None:
    found = _classify_all(text)
    return found[0] if found else None


def _is_heading(line: Line, body: float) -> bool:
    t = line.text.strip()
    words = t.split()
    if not t or len(t) > 40 or len(words) > 5 or any(c.isdigit() for c in t) or "@" in t:
        return False
    if _BULLET_RE.match(t):
        return False
    bigger = line.size >= body * 1.12
    caps = line.bold and t.isupper() and len(t) > 3
    # ATS recognise sections by their name: a line that is exactly a standard heading counts
    # even in the body font size (common in LaTeX and Word templates with bold headings).
    known = (line.bold or t.isupper() or t.istitle()) and bool(_classify_all(t))
    return bigger or caps or known


def parse_layout(pdf_bytes: bytes, min_text_chars: int = 200, band: float = 0.08,
                 max_pages_ok: int = 2) -> Layout:
    """Parse the PDF like an ATS would and list the problems it would have."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    with doc:
        lines = _lines(doc)
        text = "\n".join(ln.text for ln in lines)
        lay = Layout(pages=doc.page_count, text=text, chars=len(text.strip()), lines=lines)
        if lay.chars < min_text_chars:
            lay.issues.append(IssueSpec("no_text_layer", "critical", "text_layer", {"chars": lay.chars}))
            return lay
        lay.columns = _columns(doc)
        lay.table_texts = _tables(doc)
        lay.tables = len(lay.table_texts)
        lay.links = [lk["uri"] for page in doc for lk in page.get_links() if lk.get("uri")]
        lay.bars, lay.small_images = _graphics(doc)

    body = statistics.median([ln.size for ln in lines])
    _sections(lay, body)
    _contact(lay, band)
    _symbols(lay)

    if lay.columns > 1:
        lay.issues.append(IssueSpec("multi_column", "warning", "layout"))
    if lay.tables:
        lay.issues.append(IssueSpec("table", "warning", "tables", {"n": lay.tables}))
    if lay.bars >= 4:
        lay.issues.append(IssueSpec("graphics", "warning", "graphics", {"n": lay.bars}))
    if lay.small_images >= 3:
        lay.issues.append(IssueSpec("icons", "info", "graphics", {"n": lay.small_images}))
    if lay.pages > max_pages_ok:
        lay.issues.append(IssueSpec("too_long", "warning", "length", {"pages": lay.pages}))
    return lay


def _sections(lay: Layout, body: float) -> None:
    current = "top"
    lay.sections = {"top": []}
    max_size = max(ln.size for ln in lay.lines)
    bullet_x: float | None = None  # x of the last bullet, to join its wrapped lines
    for ln in lay.lines:
        # the name is the largest line of page 1 (not always the first: a sidebar may come first)
        if ln.size == max_size and lay.name is None and ln.page == 0 and _is_heading(ln, body) \
                and _classify_heading(ln.text) is None:
            lay.name = ln.text
            continue
        if _is_heading(ln, body):
            all_canon = _classify_all(ln.text)
            canonical = all_canon[0] if all_canon else None
            lay.headings.append((ln.text, canonical))
            lay.headings += [(ln.text, extra) for extra in all_canon[1:]]
            current = canonical or f"other:{ln.text}"
            lay.sections.setdefault(current, [])
            if canonical is None:
                hint = NONSTANDARD_HINTS.get(fold(ln.text).strip(" :.").replace("’", "'"))
                lay.issues.append(IssueSpec("nonstandard_heading", "warning", "headings",
                                            {"heading": ln.text, "hint": hint}))
            continue
        lay.sections.setdefault(current, []).append(ln.text)
        if ln.bold:
            bullet_x = None
        m = _BULLET_RE.match(ln.text)
        if m:
            lay.bullets.append((current, ln.text[m.end():].strip()))
            bullet_x = ln.bbox[0]
        elif lay.bullets and lay.bullets[-1][0] == current and (
                ln.text[:1].islower() or (not ln.bold and bullet_x is not None and ln.bbox[0] > bullet_x + 3)):
            sec, prev = lay.bullets[-1]
            lay.bullets[-1] = (sec, prev + " " + ln.text)  # wrapped bullet
        elif current in ("education", "experience", "projects") and len(ln.text.split()) >= 3 \
                and not ln.text[:1].islower():
            lay.entries.setdefault(current, []).append(ln.text)

    found = {c for _, c in lay.headings if c}
    core = {"education": "education" in found, "experience_or_projects": bool({"experience", "projects"} & found),
            "skills": "skills" in found}
    for name, ok in core.items():
        if not ok:
            lay.issues.append(IssueSpec("missing_core_section", "warning", "headings", {"section": name}))
    dated = [e for s in ("education", "experience") for e in lay.entries.get(s, [])]
    if dated:
        undated = [e for e in dated if not has_date(e)]
        if undated:
            lay.issues.append(IssueSpec("undated_entries", "warning", "dates",
                                        {"share": len(undated) / len(dated), "n": len(undated), "total": len(dated),
                                         "example": undated[0][:60]}))


def _contact(lay: Layout, band: float) -> None:
    body_email = body_phone = None
    edge_email = edge_phone = None
    # The text flow starts at the name: a line in the top band but below the name is body
    # text (a tight top margin), not a page header.
    first = [ln for ln in lay.lines if ln.page == 0]
    name_top = next((ln.bbox[1] for ln in first if ln.text == lay.name), None) if lay.name else None
    for ln in lay.lines:
        y0, y1 = ln.bbox[1], ln.bbox[3]
        top_edge = y1 <= band * ln.page_height and not (ln.page == 0 and name_top is not None and y0 >= name_top)
        in_edge = top_edge or y0 >= (1 - band) * ln.page_height
        email = _EMAIL.search(ln.text)
        phone = _PHONE.search(_EMAIL.sub(" ", _YEAR.sub(" ", ln.text)))
        phone_txt = phone.group(0).strip() if phone and sum(c.isdigit() for c in phone.group(0)) >= 8 else None
        if in_edge:
            edge_email = edge_email or (email.group(0) if email else None)
            edge_phone = edge_phone or phone_txt
        else:
            body_email = body_email or (email.group(0) if email else None)
            body_phone = body_phone or phone_txt
    lay.email, lay.phone = body_email, body_phone
    if (edge_email and not body_email) or (edge_phone and not body_phone):
        lay.contact_header_only = True
        lay.issues.append(IssueSpec("contact_in_header_footer", "warning", "header_footer"))
    if not body_email and not edge_email:
        lay.issues.append(IssueSpec("missing_email", "warning", "contact"))
    if not body_phone and not edge_phone:
        lay.issues.append(IssueSpec("missing_phone", "info", "contact"))


def _symbols(lay: Layout) -> None:
    odd = sorted({c for c in lay.text if c in _DECORATIVE or "" <= c <= ""})
    if odd:
        lay.unusual_symbols = odd
        lay.issues.append(IssueSpec("unusual_symbols", "info", "symbols", {"chars": " ".join(odd)}))
