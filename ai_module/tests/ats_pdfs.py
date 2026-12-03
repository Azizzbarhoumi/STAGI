"""Small purpose-built PDFs for the ATS tests (reportlab, in memory)."""
from __future__ import annotations

import io

from reportlab import rl_config
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

rl_config.invariant = 1
_s = getSampleStyleSheet()
NAME = ParagraphStyle("n", parent=_s["Title"], fontSize=17)
SUB = ParagraphStyle("s", parent=_s["Normal"], fontSize=9, alignment=1)
H = ParagraphStyle("h", parent=_s["Heading2"], fontSize=11.5)
P = ParagraphStyle("p", parent=_s["Normal"], fontSize=9.3, leading=12)
B = ParagraphStyle("b", parent=P, leftIndent=10)

CONTACT = "Tunis · test.student@example.com · +216 20 000 000"
SECTIONS = [
    ("Profil", ["Élève ingénieur orienté IA générative, à la recherche d'un stage de 6 mois en 2027."]),
    ("Formation", ["<b>2024 – 2027</b> · Cycle ingénieur, mathématiques appliquées, Tunis",
                   "<b>2022 – 2024</b> · Classes préparatoires MP, Tunis"]),
    ("Expérience", ["<b>07/2025 – 08/2025</b> · Stagiaire data science, banque, Tunis",
                    "- Développé un modèle de machine learning sur 1,2 million de transactions en Python.",
                    "- Automatisé le reporting en Python, de 6 h à 30 min par semaine."]),
    ("Projets", ["<b>Assistant documentaire (2025)</b>",
                 "- Conçu un pipeline RAG avec LangChain et FAISS sur 3 000 pages.",
                 "- Déployé une API FastAPI ; précision portée de 62 % à 81 %."]),
    ("Compétences", ["Python, RAG, LLM, LangChain, FastAPI, FAISS, Git"]),
    ("Langues", ["Arabe (natif), Français (C1), Anglais (B2)"]),
]


def cv_pdf(sections=SECTIONS, name: str = "Test Student", contact: str | None = CONTACT,
           header: str | None = None) -> bytes:
    """One-column CV. ``header`` is drawn in the page header band (outside the body)."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.8 * cm, bottomMargin=1.5 * cm)
    story = [Paragraph(name, NAME)]
    if contact:
        story.append(Paragraph(contact, SUB))
    for heading, lines in sections:
        story.append(Paragraph(heading, H))
        for line in lines:
            story.append(Paragraph(line[2:], B, bulletText="•") if line.startswith("- ") else Paragraph(line, P))
        story.append(Spacer(1, 2))

    def on_page(canv, _doc) -> None:
        if header:
            canv.setFont("Helvetica", 8.5)
            canv.drawString(1.8 * cm, A4[1] - 0.9 * cm, header)

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return buf.getvalue()


def replace_section(sections, old: str, new_heading: str | None = None, new_lines=None):
    return [(new_heading or h, new_lines if new_lines is not None and h == old else lines) if h == old else (h, lines)
            for h, lines in sections]
