"""Generate the 3 one-page test CVs as real PDFs in data/cvs/.

The CVs are fictional and deliberately differ in quality:
    sami_ben_salah.pdf    (FR) well structured, measurable results     -> high ATS score
    yasmine_trabelsi.pdf  (EN) correct structure, fewer numbers        -> medium ATS score
    karim_mansour.pdf     (FR) vague bullets, odd headings, messy dates -> low ATS score

Usage: python scripts/make_test_cvs.py
"""
from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

OUT = Path(__file__).resolve().parent.parent / "data" / "cvs"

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


def build(path: Path, name: str, subtitle: str, sections: list[tuple[str, list[str]]]) -> None:
    """Render one CV to ``path``."""
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm, title=f"CV {name}", author=name)
    story = [Paragraph(name, NAME), Paragraph(subtitle, SUB)]
    for heading, lines in sections:
        story.append(Paragraph(heading, H))
        for line in lines:
            if line.startswith("- "):
                story.append(Paragraph(line[2:], B, bulletText="•"))
            else:
                story.append(Paragraph(line, P))
        story.append(Spacer(1, 2))
    doc.build(story)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for filename, (name, subtitle, sections) in CVS.items():
        build(OUT / filename, name, subtitle, sections)
        print(f"wrote {OUT / filename}")


if __name__ == "__main__":
    main()
