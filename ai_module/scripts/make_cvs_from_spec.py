"""Render the CVs of a dataset from its candidates.yaml (one page, single column, serif).

Layout (structure of a real student resume, no content reused): centered name in capitals,
contact line (city | phone | email), links line, then sections with a thin rule under each
title: profile, education (institution | degree, years right-aligned), technical skills
(``Category: a, b``), experience & projects (bold title – subtitle | italic tag, date
right-aligned, bullets), certifications / leadership / languages. No tables, no images.

Usage (from ai_module/):
    python scripts/make_cvs_from_spec.py --dataset extended-v1            # write cvs/*.pdf + check
    python scripts/make_cvs_from_spec.py --dataset extended-v1 --png out/  # also render page 1 to PNG
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import fitz  # PyMuPDF: checks and PNG preview
from reportlab import rl_config
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

sys.path.insert(0, str(Path(__file__).resolve().parent))
import datasets  # noqa: E402

rl_config.invariant = 1  # reproducible PDFs (no creation date, fixed id)

W, H = A4
MARGIN_X = 50
TOP = 64             # baseline of the name, from the top (contact line stays below the 8 % band)
BOTTOM = 40
BODY = 10
FONT, BOLD, ITALIC = "Times-Roman", "Times-Bold", "Times-Italic"
HEADER_BAND = 0.08   # the ATS ignores contact data in the top/bottom 8 % of the page

TEXT = ParagraphStyle("text", fontName=FONT, fontSize=BODY, leading=12.2, alignment=TA_JUSTIFY)
BULLET = ParagraphStyle("bullet", parent=TEXT, leftIndent=14, bulletIndent=4, alignment=0)
LINE = ParagraphStyle("line", parent=TEXT, alignment=0)

DEFAULT_HEADINGS = {
    "en": {"profile": "Professional Profile", "education": "Education", "skills": "Technical Skills",
           "entries": "Experience & Projects", "extras": "Certifications, Leadership & Languages"},
    "fr": {"profile": "Profil professionnel", "education": "Formation", "skills": "Compétences techniques",
           "entries": "Expériences & Projets", "extras": "Certifications, Engagement & Langues"},
}
EXTRA_LABELS = {
    "en": {"certifications": "Certifications", "leadership": "Leadership", "languages": "Languages"},
    "fr": {"certifications": "Certifications", "leadership": "Engagement", "languages": "Langues"},
}


class PageFull(RuntimeError):
    pass


class Writer:
    def __init__(self, path: Path, title: str):
        self.c = canvas.Canvas(str(path), pagesize=A4, pageCompression=1)
        self.c.setTitle(title)
        self.c.setAuthor(title)
        self.y = H - TOP
        self.width = W - 2 * MARGIN_X

    def need(self, h: float) -> None:
        if self.y - h < BOTTOM:
            raise PageFull("the CV does not fit on one page: shorten it in candidates.yaml")

    def centered(self, text: str, font: str, size: float, gap: float) -> None:
        self.need(size)
        self.c.setFont(font, size)
        self.c.drawCentredString(W / 2, self.y, text)
        self.y -= gap

    def links(self, links: list[list[str]], gap: float) -> None:
        if not links:
            return
        self.need(BODY)
        sep = " | "
        total = sum(self.c.stringWidth(label, FONT, BODY) for label, _ in links) \
            + self.c.stringWidth(sep, FONT, BODY) * (len(links) - 1)
        x = W / 2 - total / 2
        self.c.setFont(FONT, BODY)
        for i, (label, url) in enumerate(links):
            if i:
                self.c.setFillColorRGB(0, 0, 0)
                self.c.drawString(x, self.y, sep)
                x += self.c.stringWidth(sep, FONT, BODY)
            w = self.c.stringWidth(label, FONT, BODY)
            self.c.setFillColorRGB(0.1, 0.2, 0.75)
            self.c.drawString(x, self.y, label)
            self.c.linkURL(url, (x, self.y - 2, x + w, self.y + BODY), relative=0)
            x += w
        self.c.setFillColorRGB(0, 0, 0)
        self.y -= gap

    def heading(self, text: str) -> None:
        self.y -= 6
        self.need(BODY + 8)
        self.c.setFont(BOLD, 11)
        self.c.drawString(MARGIN_X, self.y, text)
        self.y -= 4
        self.c.setLineWidth(0.4)
        self.c.line(MARGIN_X, self.y, W - MARGIN_X, self.y)
        self.y -= 12

    def para(self, markup: str, style: ParagraphStyle = TEXT, bullet: str | None = None, right: str = "") -> None:
        reserve = self.c.stringWidth(right, FONT, BODY) + 12 if right else 0
        p = Paragraph(markup, style, bulletText=bullet)
        _, h = p.wrap(self.width - reserve, H)
        self.need(h)
        top = self.y + BODY  # the paragraph's first baseline sits at self.y
        p.drawOn(self.c, MARGIN_X, top - h + (style.leading - BODY) - 1.5)
        if right:
            self.c.setFont(FONT, BODY)
            self.c.drawRightString(W - MARGIN_X, self.y, right)
        self.y -= h

    def save(self) -> None:
        self.c.showPage()
        self.c.save()


def _e(text: str) -> str:
    return escape(str(text or ""))


def render(spec: dict, path: Path) -> None:
    lang = spec.get("lang", "en")
    heads = {**DEFAULT_HEADINGS[lang], **(spec.get("headings") or {})}
    w = Writer(path, spec["name"])
    w.centered(spec["name"].upper(), BOLD, 18, 22)
    ct = spec["contact"]
    w.centered(" | ".join(x for x in (ct["city"], ct["phone"], ct["email"]) if x), FONT, BODY, 13)
    w.links(spec.get("links") or [], 13)

    w.heading(heads["profile"])
    w.para(_e(" ".join(spec["profile"].split())))

    w.heading(heads["education"])
    for ed in spec["education"]:
        left = f"<b>{_e(ed['institution'])}</b>" + (f" | <i>{_e(ed['degree'])}</i>" if ed.get("degree") else "")
        w.para(left, LINE, right=ed.get("years") or "")

    w.heading(heads["skills"])
    for category, items in spec["skills"]:
        w.para(f"<b>{_e(category)}:</b> {_e(items)}", LINE)

    w.heading(heads["entries"])
    for en in spec["entries"]:
        title = f"<b>{_e(en['title'])}</b>"
        if en.get("subtitle"):
            title += f" – {_e(en['subtitle'])}"
        if en.get("tag"):
            title += f" | <i>{_e(en['tag'])}</i>"
        w.para(title, LINE, right=en.get("date") or "")
        for b in en.get("bullets", []):
            w.para(_e(b), BULLET, bullet="•")

    extras = spec.get("extras") or {}
    labels = EXTRA_LABELS[lang]
    lines = [(labels[k], extras.get(k)) for k in ("certifications", "leadership", "languages") if extras.get(k)]
    if lines:
        w.heading(heads["extras"])
        for label, value in lines:
            w.para(f"<b>{_e(label)}:</b> {_e(value)}", LINE)
    w.save()


def check(spec: dict, path: Path) -> list[str]:
    """Problems with a rendered CV: page count, text layer, contact inside the page body."""
    problems = []
    doc = fitz.open(path)
    if doc.page_count != 1:
        problems.append(f"{doc.page_count} pages")
    page = doc[0]
    text = page.get_text()
    if len(text.strip()) < 200:
        problems.append("no usable text layer")
    band = page.rect.height * HEADER_BAND
    for what in ("email", "phone"):
        value = spec["contact"][what]
        hits = page.search_for(value)
        if not hits:
            problems.append(f"{what} not found in the text")
        elif all(r.y0 < band or r.y1 > page.rect.height - band for r in hits):
            problems.append(f"{what} only in the header/footer band")
    if spec["name"].upper() not in text:
        problems.append("name not found")
    if page.find_tables().tables:
        problems.append("a table was detected")
    if page.get_images():
        problems.append("the page has an image")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", default="extended-v1")
    ap.add_argument("--png", type=Path, help="also render page 1 of each CV to PNG in this folder")
    args = ap.parse_args()
    ds = datasets.load(args.dataset)
    if ds.candidates_path is None:
        raise SystemExit(f"{ds.name} has no candidates.yaml (its CVs are made by make_test_cvs.py)")
    ds.cvs_dir.mkdir(parents=True, exist_ok=True)
    bad = 0
    for spec in ds.candidates():
        out = ds.cvs_dir / spec["file"]
        render(spec, out)
        problems = check(spec, out)
        bad += bool(problems)
        doc = fitz.open(out)
        print(f"{spec['id']} {spec['file']:<22} pages={doc.page_count} chars={len(doc[0].get_text()):>5} "
              f"{'OK' if not problems else 'PROBLEMS: ' + '; '.join(problems)}")
        if args.png:
            args.png.mkdir(parents=True, exist_ok=True)
            doc[0].get_pixmap(dpi=110).save(args.png / f"{Path(spec['file']).stem}.png")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
