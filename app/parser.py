"""PDF validation and text extraction helpers."""

from __future__ import annotations

from io import BytesIO

from pypdf import PdfReader


class ResumePDFError(ValueError):
    """A user-facing PDF validation or extraction failure."""


def extract_pdf_text(pdf_data: bytes, max_pages: int = 100) -> tuple[str, int]:
    if not pdf_data:
        raise ResumePDFError("The uploaded PDF is empty.")
    if not pdf_data.lstrip().startswith(b"%PDF-"):
        raise ResumePDFError("The file does not appear to be a valid PDF.")
    try:
        reader = PdfReader(BytesIO(pdf_data), strict=False)
        if reader.is_encrypted:
            try:
                unlocked = reader.decrypt("")
            except Exception:
                unlocked = 0
            if not unlocked:
                raise ResumePDFError("Password-protected PDFs are not supported.")
        page_count = len(reader.pages)
        if page_count > max_pages:
            raise ResumePDFError(f"This PDF has too many pages. The limit is {max_pages}.")
        text_parts = []
        for page in reader.pages:
            text_parts.append(page.extract_text() or "")
        text = "\n".join(text_parts).strip()
    except ResumePDFError:
        raise
    except Exception as exc:
        raise ResumePDFError("Could not read this PDF. Please upload a valid, uncorrupted PDF.") from exc
    if not text:
        raise ResumePDFError("The uploaded PDF contains no readable text. Scanned PDFs require OCR and are not supported yet.")
    return text, page_count
