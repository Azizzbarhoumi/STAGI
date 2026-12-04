"""Generate the 3 one-page test CVs as real PDFs in data/cvs/.

The CVs are fictional and deliberately differ in quality:
    sami_ben_salah.pdf    (FR) well structured, measurable results     -> high ATS score
    yasmine_trabelsi.pdf  (EN) correct structure, fewer numbers        -> medium ATS score
    karim_mansour.pdf     (FR) vague bullets, odd headings, messy dates -> low ATS score

It also writes six layout/content variants of Sami's CV in data/cvs/variants/, used by
scripts/evaluate.py to check that the simulated ATS ranks them in a sensible order:
    clean            the same CV as sami_ben_salah.pdf
    two_column       sidebar with contact, skills and languages next to the main column
    table_graphics   skills in a table with drawn level bars, contact only in the page header
    scanned          the clean CV rasterised to an image-only PDF (no text layer)
    keyword_stuffed  the clean CV plus a huge block of repeated offer keywords
    weak_content     same skills, but vague bullets, no numbers and three non-standard headings
    bad_layout       two columns, skills in a table, email and phone only in the page header
    bad_generic      another (weak) student: vague duties, no numbers, no dates, odd headings, no links

Usage: python scripts/make_test_cvs.py
"""
from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF, only for the scanned variant
from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, PageTemplate, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

rl_config.invariant = 1  # reproducible PDFs (no creation date / random id)

OUT = Path(__file__).resolve().parent.parent / "data" / "cvs"
VARIANTS = OUT / "variants"

_styles = getSampleStyleSheet()
NAME = ParagraphStyle("name", parent=_styles["Title"], fontSize=17, spaceAfter=2)
SUB = ParagraphStyle("sub", parent=_styles["Normal"], fontSize=9, alignment=1, spaceAfter=6)
H = ParagraphStyle("h", parent=_styles["Heading2"], fontSize=11.5, spaceBefore=7, spaceAfter=2)
P = ParagraphStyle("p", parent=_styles["Normal"], fontSize=9.3, leading=12)
B = ParagraphStyle("b", parent=P, leftIndent=10, bulletIndent=2)

# Each CV: (name, subtitle, [(heading, [lines])]); lines starting with "- " are bullets.
CVS: dict[str, tuple[str, str, list[tuple[str, list[str]]]]] = {
    "sami_ben_salah.pdf": (
        "Sami Ben Salah",
        "Élève ingénieur en mathématiques appliquées (3e année) · Tunis · sami.bensalah@example.com · +216 20 000 000",
        [
            ("Profil", [
                "Élève ingénieur en 3e année de mathématiques appliquées, orienté IA générative. "
                "Je conçois des assistants conversationnels fondés sur des LLM et le RAG, du prototype "
                "à l'API en production. Recherche un stage de fin d'études de 6 mois à partir de février 2027."
            ]),
            ("Formation", [
                "<b>2024 – 2027</b> · Cycle ingénieur, mathématiques appliquées et modélisation — École nationale d'ingénieurs, Tunis",
                "<b>2022 – 2024</b> · Classes préparatoires MP — IPEIT, Tunis (rang 45 / 1200 au concours national)",
            ]),
            ("Expérience", [
                "<b>Juil. 2025 – Août 2025</b> · Stagiaire data science — Banque régionale, Tunis",
                "- Développé un modèle de machine learning de détection d'anomalies sur 1,2 million de transactions (rappel 0,87).",
                "- Automatisé le reporting hebdomadaire en Python, réduisant le temps de préparation de 6 h à 30 min.",
            ]),
            ("Projets", [
                "<b>Assistant RAG pour la documentation interne (2025)</b>",
                "- Pipeline RAG avec LangChain : découpage de 3 000 pages, embeddings stockés dans FAISS, réponses générées par un LLM open source.",
                "- API FastAPI déployée en interne ; précision des réponses portée de 62 % à 81 % grâce au re-ranking.",
                "<b>Agent conversationnel de prise de rendez-vous (2024)</b>",
                "- Agent LLM avec appels d'outils ; conception UML (cas d'utilisation, séquences) et tests automatisés en Python.",
            ]),
            ("Compétences", [
                "<b>Langages :</b> Python",
                "<b>IA :</b> machine learning, RAG, LangChain, LLM, prompt engineering",
                "<b>Développement :</b> FastAPI, Git, UML",
            ]),
            ("Langues", ["Arabe (natif) · Français (courant, C1) · Anglais (B2, TOEIC 860)"]),
        ],
    ),
    "yasmine_trabelsi.pdf": (
        "Yasmine Trabelsi",
        "Computer engineering student (4th year) · Sfax · yasmine.trabelsi@example.com",
        [
            ("Summary", [
                "Fourth-year computer engineering student specialised in computer vision and deep learning. "
                "Interested in real-time video analysis and models that run on embedded hardware."
            ]),
            ("Education", [
                "<b>2022 – 2027</b> · Engineering degree in computer science, National School of Engineers of Sfax",
                "<b>2022</b> · Baccalaureate in mathematics, with honours",
            ]),
            ("Projects", [
                "<b>People counting from CCTV video (2025)</b>",
                "- Built a detection and tracking pipeline with OpenCV and a YOLO model trained in PyTorch.",
                "- Optimised inference in C++ to reach real-time speed on a Jetson Nano.",
                "<b>Hand gesture recognition (2024)</b>",
                "- Trained a convolutional neural network on a custom dataset of hand gestures.",
                "- Worked on data augmentation and model evaluation.",
            ]),
            ("Experience", [
                "<b>Summer 2024</b> · Intern, image processing — Industrial automation company, Sfax",
                "- Helped develop a visual inspection tool for defects on a production line.",
            ]),
            ("Skills", [
                "Python, C++, OpenCV, PyTorch, deep learning, image processing, Git, Linux",
            ]),
            ("Languages", ["Arabic (native), French (fluent), English (fluent)"]),
        ],
    ),
    "karim_mansour.pdf": (
        "Karim Mansour",
        "karim.mansour@example.com",
        [
            ("A propos de moi", [
                "Etudiant motivé et dynamique, passionné par l'informatique et les nouvelles technologies. "
                "Je suis quelqu'un de sérieux qui aime apprendre et travailler en équipe."
            ]),
            ("Parcours", [
                "2021-2024 Licence en informatique, Institut supérieur, Sousse",
                "sept 2024 - ... Master professionnel données, Sousse",
            ]),
            ("Ce que j'ai fait", [
                "- Participation à un projet de données à la fac avec SQL et PostgreSQL.",
                "- Travail sur des pipelines avec Airflow et Docker.",
                "- Aide sur un site web en React pour une association.",
                "- Plusieurs petits projets personnels divers.",
                "Stage 06/2023 : stage dans une entreprise, différentes tâches informatiques.",
            ]),
            ("Outils", ["SQL, PostgreSQL, Docker, Airflow, React, Word"]),
            ("Divers", ["Langues : arabe, français, anglais moyen. Loisirs : football, jeux vidéo."]),
        ],
    ),
}


def _section(heading: str, lines: list[str]) -> list:
    out: list = [Paragraph(heading, H)]
    for line in lines:
        if line.startswith("- "):
            out.append(Paragraph(line[2:], B, bulletText="•"))
        else:
            out.append(Paragraph(line, P))
    out.append(Spacer(1, 2))
    return out


def build(path: Path, name: str, subtitle: str, sections: list[tuple[str, list[str]]],
          on_page=None) -> None:
    """Render one CV to ``path`` (single column)."""
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm, title=f"CV {name}", author=name)
    story = [Paragraph(name, NAME), Paragraph(subtitle, SUB)]
    for heading, lines in sections:
        story += _section(heading, lines)
    if on_page:
        doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    else:
        doc.build(story)


# ---- Sami variants ---------------------------------------------------------------------------
SAMI_NAME, SAMI_SUB, SAMI_SECTIONS = CVS["sami_ben_salah.pdf"]
SAMI_CONTACT = "sami.bensalah@example.com · +216 20 000 000"
SAMI_TITLE = "Élève ingénieur en mathématiques appliquées (3e année) · Tunis"
SIDE = ParagraphStyle("side", parent=P, fontSize=8.8, leading=11.5)
SIDE_H = ParagraphStyle("side_h", parent=H, fontSize=10.5)


def _sami(heading: str) -> list[str]:
    return next(lines for h, lines in SAMI_SECTIONS if h == heading)


def two_column(path: Path) -> None:
    """Sidebar (contact, skills, languages) on the left, the rest in a main column."""
    w, h = A4
    margin, side_w, gap = 1.4 * cm, 5.6 * cm, 0.6 * cm
    side = Frame(margin, margin, side_w, h - 2 * margin, id="side", showBoundary=0)
    main = Frame(margin + side_w + gap, margin, w - 2 * margin - side_w - gap, h - 2 * margin, id="main")
    doc = BaseDocTemplate(str(path), pagesize=A4, title=f"CV {SAMI_NAME}", author=SAMI_NAME)
    doc.addPageTemplates([PageTemplate(id="two", frames=[side, main])])
    from reportlab.platypus import FrameBreak

    story: list = [Paragraph("Contact", SIDE_H), Paragraph("sami.bensalah@example.com", SIDE),
                   Paragraph("+216 20 000 000", SIDE), Paragraph("Tunis, Tunisie", SIDE),
                   Paragraph("Compétences", SIDE_H)]
    story += [Paragraph(x, SIDE) for x in _sami("Compétences")]
    story += [Paragraph("Langues", SIDE_H)] + [Paragraph(x, SIDE) for x in
                                               ("Arabe (natif)", "Français (courant, C1)", "Anglais (B2, TOEIC 860)")]
    story += [FrameBreak(), Paragraph(SAMI_NAME, ParagraphStyle("n2", parent=NAME, alignment=0)),
              Paragraph(SAMI_TITLE, ParagraphStyle("s2", parent=SUB, alignment=0))]
    for heading in ("Profil", "Formation", "Expérience", "Projets"):
        story += _section(heading, _sami(heading))
    doc.build(story)


class LevelBar(Flowable):
    """Five small squares, ``level`` of them filled: the classic skill-level graphic."""

    def __init__(self, level: int):
        super().__init__()
        self.level, self.width, self.height = level, 5 * 11, 8

    def draw(self) -> None:
        for i in range(5):
            self.canv.setFillColor(colors.HexColor("#1f4e79") if i < self.level else colors.HexColor("#d9d9d9"))
            self.canv.rect(i * 11, 0, 9, 8, stroke=0, fill=1)


def table_graphics(path: Path) -> None:
    """Skills in a table with level bars; email and phone drawn only in the page header."""
    def header(canv, doc) -> None:
        canv.saveState()
        canv.setFont("Helvetica", 8.5)
        canv.drawRightString(A4[0] - 1.8 * cm, A4[1] - 0.9 * cm, SAMI_CONTACT)
        canv.restoreState()

    sections = [(hd, lines) for hd, lines in SAMI_SECTIONS if hd != "Compétences"]
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.8 * cm, bottomMargin=1.5 * cm, title=f"CV {SAMI_NAME}", author=SAMI_NAME)
    story: list = [Paragraph(SAMI_NAME, NAME), Paragraph(SAMI_TITLE, SUB)]
    for heading, lines in sections[:4]:
        story += _section(heading, lines)
    rows = [["Python", LevelBar(5), "LangChain", LevelBar(4)],
            ["Machine learning", LevelBar(4), "LLM", LevelBar(4)],
            ["RAG", LevelBar(4), "Prompt engineering", LevelBar(3)],
            ["FastAPI", LevelBar(4), "Git", LevelBar(4)],
            ["UML", LevelBar(3), "", ""]]
    table = Table(rows, colWidths=[4 * cm, 3 * cm, 4 * cm, 3 * cm])
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                               ("FONTSIZE", (0, 0), (-1, -1), 9), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    story += [Paragraph("Compétences", H), table, Spacer(1, 4)]
    for heading, lines in sections[4:]:
        story += _section(heading, lines)
    doc.build(story, onFirstPage=header, onLaterPages=header)


def scanned(src: Path, path: Path, dpi: int = 110) -> None:
    """Rasterise ``src`` page by page into an image-only PDF, like a scan."""
    with fitz.open(src) as doc, fitz.open() as out:
        for page in doc:
            pix = page.get_pixmap(dpi=dpi, colorspace=fitz.csGRAY)
            new = out.new_page(width=page.rect.width, height=page.rect.height)
            new.insert_image(new.rect, stream=pix.tobytes("png"))
        out.save(path, garbage=4, deflate=True, no_new_id=True)


def keyword_stuffed(path: Path) -> None:
    """The clean CV plus a long block repeating the offer keywords."""
    block = " ".join(["Python RAG LLM FastAPI vector databases LangChain embeddings"] * 14)
    sections = [(hd, lines + ([f"<b>Mots-clés :</b> {block}"] if hd == "Compétences" else []))
                for hd, lines in SAMI_SECTIONS]
    build(path, SAMI_NAME, SAMI_SUB, sections)


WEAK_SECTIONS = [
    ("À propos", [
        "Étudiant motivé et curieux, passionné par l'intelligence artificielle et les nouvelles technologies. "
        "Je cherche un stage pour apprendre et progresser."
    ]),
    ("Formation", [
        "<b>2024 – 2027</b> · Cycle ingénieur, mathématiques appliquées — École nationale d'ingénieurs, Tunis",
        "<b>2022 – 2024</b> · Classes préparatoires MP — IPEIT, Tunis",
    ]),
    ("Ce que j'ai fait", [
        "<b>Été 2025</b> · Stage data science — Banque régionale, Tunis",
        "- Participation à des travaux de machine learning sur des données bancaires.",
        "- Aide à l'automatisation de rapports en Python.",
        "<b>Projet d'école</b> · Assistant pour la documentation",
        "- Travail sur un assistant avec RAG et un LLM.",
        "- Plusieurs tâches autour d'une API FastAPI et de vector databases.",
        "- Divers petits développements et tests.",
    ]),
    ("Mes atouts", [
        "Python, machine learning, RAG, LangChain, LLM, FastAPI, vector databases, Git, UML",
    ]),
    ("Langues", ["Arabe, français, anglais"]),
]


def weak_content(path: Path) -> None:
    build(path, SAMI_NAME, SAMI_SUB, WEAK_SECTIONS)


def bad_layout(path: Path) -> None:
    """Sami's clean CV in a broken layout: two columns, skills in a table in the sidebar,
    email and phone only in the page header."""
    w, h = A4
    margin, side_w, gap = 1.4 * cm, 5.6 * cm, 0.6 * cm
    side = Frame(margin, margin, side_w, h - 2 * margin - 0.6 * cm, id="side")
    main = Frame(margin + side_w + gap, margin, w - 2 * margin - side_w - gap, h - 2 * margin - 0.6 * cm, id="main")

    def header(canv, doc) -> None:
        canv.saveState()
        canv.setFont("Helvetica", 8.5)
        canv.drawRightString(w - margin, h - 0.9 * cm, SAMI_CONTACT)
        canv.restoreState()

    doc = BaseDocTemplate(str(path), pagesize=A4, title=f"CV {SAMI_NAME}", author=SAMI_NAME)
    doc.addPageTemplates([PageTemplate(id="two", frames=[side, main], onPage=header)])
    from reportlab.platypus import FrameBreak

    rows = [["Python", "Avancé"], ["Machine learning", "Avancé"], ["RAG", "Avancé"], ["LangChain", "Intermédiaire"],
            ["LLM", "Avancé"], ["Prompt engineering", "Intermédiaire"], ["FastAPI", "Avancé"], ["Git", "Avancé"],
            ["UML", "Intermédiaire"]]
    table = Table(rows, colWidths=[3.1 * cm, 2.4 * cm])
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 8.5)]))
    story: list = [Paragraph("Compétences", SIDE_H), table, Spacer(1, 6), Paragraph("Langues", SIDE_H)]
    story += [Paragraph(x, SIDE) for x in ("Arabe (natif)", "Français (courant, C1)", "Anglais (B2, TOEIC 860)")]
    story += [FrameBreak(), Paragraph(SAMI_NAME, ParagraphStyle("n3", parent=NAME, alignment=0)),
              Paragraph(SAMI_TITLE, ParagraphStyle("s3", parent=SUB, alignment=0))]
    for heading in ("Profil", "Formation", "Expérience", "Projets"):
        story += _section(heading, _sami(heading))
    doc.build(story)


# A weak student CV: vague duties, no numbers, no dates, home-made headings, no links.
BAD_GENERIC = (
    "Alex Martin",
    "alex.martin@example.com",
    [
        ("About Me", ["Hard-working and motivated student who loves technology and learning new things. "
                      "Team player with good communication skills."]),
        ("My Journey", ["Computer science studies, university", "High school diploma"]),
        ("Stuff I Did", [
            "- Responsible for various tasks in a team project.",
            "- Worked on a website for a club.",
            "- Helped with data analysis.",
            "- Participated in different school projects.",
            "Summer job in a shop, customer service.",
        ]),
        ("Tools", ["Python, HTML, Excel, Word"]),
        ("Other", ["English, French. Hobbies: football, movies."]),
    ],
)


def make_variants() -> None:
    VARIANTS.mkdir(parents=True, exist_ok=True)
    bad_layout(VARIANTS / "bad_layout.pdf")
    build(VARIANTS / "bad_generic.pdf", *BAD_GENERIC)
    build(VARIANTS / "clean.pdf", SAMI_NAME, SAMI_SUB, SAMI_SECTIONS)
    two_column(VARIANTS / "two_column.pdf")
    table_graphics(VARIANTS / "table_graphics.pdf")
    scanned(VARIANTS / "clean.pdf", VARIANTS / "scanned.pdf")
    keyword_stuffed(VARIANTS / "keyword_stuffed.pdf")
    weak_content(VARIANTS / "weak_content.pdf")
    for f in sorted(VARIANTS.glob("*.pdf")):
        print(f"wrote {f}")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for filename, (name, subtitle, sections) in CVS.items():
        build(OUT / filename, name, subtitle, sections)
        print(f"wrote {OUT / filename}")
    make_variants()


if __name__ == "__main__":
    main()
