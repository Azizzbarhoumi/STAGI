import fitz
import pytest

from app.pdf import extract_text


def _pdf_with(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_textbox(fitz.Rect(50, 50, 550, 800), text, fontsize=10)
    return doc.tobytes()


def test_valid_cv(sami_pdf: bytes) -> None:
    cv = extract_text(sami_pdf)
    assert cv.format_valid and cv.reason_if_invalid is None
    assert cv.n_pages == 1
    assert "Sami Ben Salah" in cv.text and "FastAPI" in cv.text


def test_generated_text_pdf_is_valid() -> None:
    cv = extract_text(_pdf_with("Experience in Python and SQL. " * 20))
    assert cv.format_valid
    assert len(cv.text) >= 200


def test_empty_pdf_is_invalid() -> None:
    doc = fitz.open()
    doc.new_page()
    cv = extract_text(doc.tobytes())
    assert not cv.format_valid
    assert cv.n_pages == 1
    assert "characters" in cv.reason_if_invalid


def test_short_text_is_invalid() -> None:
    cv = extract_text(_pdf_with("Short CV"))
    assert not cv.format_valid and "minimum 200" in cv.reason_if_invalid


@pytest.mark.parametrize("data", [b"this is not a pdf", b"%PDF-1.4\n garbage \x00\x01", b""])
def test_corrupt_bytes_are_invalid(data: bytes) -> None:
    cv = extract_text(data)
    assert not cv.format_valid
    assert cv.reason_if_invalid
    assert cv.text == ""


def test_min_length_is_configurable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CV_MIN_TEXT_LENGTH", "5")
    assert extract_text(_pdf_with("Short CV")).format_valid
