import io

import pytest
from PIL import Image
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from attendance_iq.parsing import extract_attendance
from attendance_iq.parsing.errors import (
    CorruptPDFError,
    EmptyPDFError,
    FileTooLargeError,
    NotAPDFError,
    PasswordProtectedPDFError,
    ScannedPDFError,
    TooManyPagesError,
)
from attendance_iq.parsing.pdf_reader import read_pdf_pages
from tests.conftest import HEADER, LEGEND, make_pdf


def test_valid_pdf_end_to_end():
    pdf = make_pdf(
        [
            [
                "Attendance Report",
                "Attendance Report Duration : From 01.07.2026 to 31.07.2026",
                *HEADER,
                "1 Mathematics I Jul 2, 2026 11:30:01 AM 12:30:00 PM P",
                "2 Mathematics I Jul 3, 2026 11:30:01 AM 12:30:00 PM A",
                LEGEND,
            ]
        ]
    )
    r = extract_attendance(pdf)
    assert len(r.records) == 2 and r.validation.status == "verified"


def test_empty_bytes():
    with pytest.raises(EmptyPDFError):
        read_pdf_pages(b"")


def test_not_a_pdf():
    with pytest.raises(NotAPDFError):
        read_pdf_pages(b"hello world, definitely not a pdf")


def test_too_large():
    with pytest.raises(FileTooLargeError):
        read_pdf_pages(b"%PDF-1.4" + b"0" * 100, max_bytes=50)


def test_corrupt_pdf():
    with pytest.raises(CorruptPDFError):
        read_pdf_pages(b"%PDF-1.4\nthis is garbage, not a real structure\n%%EOF")


def test_password_protected():
    reader = PdfReader(io.BytesIO(make_pdf([["secret text that is long enough to count"]])))
    writer = PdfWriter()
    for p in reader.pages:
        writer.add_page(p)
    writer.encrypt("pw")
    buf = io.BytesIO()
    writer.write(buf)
    with pytest.raises(PasswordProtectedPDFError):
        read_pdf_pages(buf.getvalue())


def test_blank_pdf_has_no_text():
    with pytest.raises(EmptyPDFError):
        read_pdf_pages(make_pdf([[""]]))


def test_scanned_pdf_detected():
    img = Image.new("RGB", (200, 200), "white")
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    c.drawImage(ImageReader(img), 50, 400, 300, 300)
    c.showPage()
    c.save()
    with pytest.raises(ScannedPDFError):
        read_pdf_pages(buf.getvalue())


def test_too_many_pages():
    with pytest.raises(TooManyPagesError):
        read_pdf_pages(make_pdf([["page of sufficient text content here"]] * 3), max_pages=2)
