"""Shared fixtures. All data here is synthetic: no real student data is committed."""

import io

import pytest
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

HEADER = ["Sr Attenda", "Course Name Date Start Time End Time", "No. nce"]
LEGEND = (
    "P - Present : A - Absent : AG - Attendance Granted : L - Late Admission : NU - Not Updated"
)


def make_pdf(pages: list[list[str]]) -> bytes:
    """Build a small text PDF in memory, one list of lines per page."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    for lines in pages:
        y = 750
        for line in lines:
            c.drawString(40, y, line)
            y -= 16
        c.showPage()
    c.save()
    return buf.getvalue()


@pytest.fixture
def sample_pages() -> list[str]:
    """Two pages of synthetic report text (mirrors the SAP layout)."""
    p1 = "\n".join(
        [
            "Attendance Report",
            "Student Name TEST STUDENT",
            "Student Number 000000",
            "Roll No. X001",
            "Academic Year & Academic Session 2026-2027, Semester I",
            "Program Name M.Sc-DATA SCI.& ARTIFICIAL INTELLIGENCE",
            "Attendance Report Duration : From 01.07.2026 to 31.07.2026",
            *HEADER,
            "1 Mathematics I Jul 2, 2026 11:30:01 AM 12:30:00 PM P",
            "2 Machine Learning Jul 2, 2026 12:30:01 PM 1:30:00 PM A",
            "3 Machine Learning Practical Jul 3, 2026 1:30:01 PM 2:30:00 PM P",
            "Page 1 of 2",
        ]
    )
    p2 = "\n".join(
        [
            *HEADER,
            "4 Statis Test Analysis & Inferencing Prac Jul 4, 2026 3:30:01 PM 4:30:00 PM NU",
            "5 Mathematics I Jul 5, 2026 11:30:01 AM 12:30:00 PM P",
            LEGEND,
            "Page 2 of 2",
        ]
    )
    return [p1, p2]
