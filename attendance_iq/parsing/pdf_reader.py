"""Turn uploaded PDF bytes into per-page text, entirely in memory.

No file is ever written: pdfplumber reads from a ``BytesIO`` object that lives
only for the duration of the call.
"""

from __future__ import annotations

import io

import pdfplumber
from pdfminer.pdfdocument import PDFPasswordIncorrect
from pdfplumber.utils.exceptions import PdfminerException

from attendance_iq import config
from attendance_iq.parsing.errors import (
    AttendanceIQError,
    CorruptPDFError,
    EmptyPDFError,
    FileTooLargeError,
    NotAPDFError,
    PasswordProtectedPDFError,
    ScannedPDFError,
    TooManyPagesError,
)


def read_pdf_pages(
    data: bytes,
    *,
    max_bytes: int = config.MAX_UPLOAD_BYTES,
    max_pages: int = config.MAX_PAGES,
) -> list[str]:
    """Return the text of each page. Raises an ``AttendanceIQError`` subclass on any problem."""
    if not data:
        raise EmptyPDFError("The uploaded file is empty.")
    if len(data) > max_bytes:
        raise FileTooLargeError(
            f"The file is larger than the {max_bytes // (1024 * 1024)} MB limit."
        )
    if b"%PDF-" not in data[:1024]:
        raise NotAPDFError("This does not look like a PDF file. Please upload a .pdf document.")

    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            page_count = len(pdf.pages)
            if page_count == 0:
                raise EmptyPDFError("The PDF has no pages.")
            if page_count > max_pages:
                raise TooManyPagesError(
                    f"The PDF has more than {max_pages} pages, which is more than this tool supports."
                )
            texts: list[str] = []
            has_images = False
            for page in pdf.pages:
                texts.append(page.extract_text() or "")
                if not has_images and page.images:
                    has_images = True
    except AttendanceIQError:
        raise
    except (PDFPasswordIncorrect, PdfminerException) as exc:
        # pdfplumber wraps pdfminer errors; the original is the first argument.
        original = exc.args[0] if exc.args else exc
        if not isinstance(original, PDFPasswordIncorrect):
            raise CorruptPDFError(
                "The PDF could not be read. It may be corrupted or in an unsupported format."
            ) from exc
        raise PasswordProtectedPDFError(
            "This PDF is password-protected. Remove the password and upload it again."
        ) from exc
    except Exception as exc:  # noqa: BLE001 - any parser failure means an unreadable file
        raise CorruptPDFError(
            "The PDF could not be read. It may be corrupted or in an unsupported format."
        ) from exc

    if sum(len(t.strip()) for t in texts) < config.MIN_TEXT_CHARS:
        if has_images:
            raise ScannedPDFError(
                "This PDF appears to be a scan or photo with no selectable text. "
                "Download the original (digital) report from your college portal instead. "
                "OCR support may be added in a future version."
            )
        raise EmptyPDFError("The PDF contains no readable text.")
    return texts
