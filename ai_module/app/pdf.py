"""PDF text extraction with PyMuPDF and a validity check."""
from __future__ import annotations

import re

import fitz  # PyMuPDF

from app.config import get_settings
from app.schemas import ExtractedCV

_SPACES = re.compile(r"[ \t ]+")
_BLANK_LINES = re.compile(r"\n{3,}")


def _normalize(text: str) -> str:
    text = _SPACES.sub(" ", text)
    text = "\n".join(line.strip() for line in text.splitlines())
    return _BLANK_LINES.sub("\n\n", text).strip()


def extract_text(pdf_bytes: bytes) -> ExtractedCV:
    """Extract the text of a PDF CV and flag unusable files with a clear reason.

    A file is invalid if it cannot be opened as a PDF, is password-protected, or yields
    fewer characters than ``CV_MIN_TEXT_LENGTH`` (default 200), e.g. a scanned image.
    """
    min_len = get_settings().min_text_length
    if not pdf_bytes:
        return ExtractedCV(text="", n_pages=0, format_valid=False, reason_if_invalid="Empty file.",
                           error_kind="unreadable")
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:  # PyMuPDF raises several error types for bad input
        return ExtractedCV(
            text="", n_pages=0, format_valid=False,
            reason_if_invalid=f"The file cannot be opened as a PDF ({type(exc).__name__}).",
            error_kind="unreadable",
        )
    with doc:
        if doc.needs_pass:
            return ExtractedCV(
                text="", n_pages=doc.page_count, format_valid=False,
                reason_if_invalid="The PDF is password-protected.", error_kind="encrypted",
            )
        text = _normalize("\n".join(page.get_text("text") for page in doc))
        n_pages = doc.page_count
    if len(text) < min_len:
        return ExtractedCV(
            text=text, n_pages=n_pages, format_valid=False,
            reason_if_invalid=(
                f"Only {len(text)} characters of text could be extracted (minimum {min_len}). "
                "The PDF is probably empty or a scanned image; please upload a text-based PDF."
            ),
            error_kind="no_text",
        )
    return ExtractedCV(text=text, n_pages=n_pages, format_valid=True)
