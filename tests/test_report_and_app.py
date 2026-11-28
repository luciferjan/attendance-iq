import datetime as dt
import pathlib

from streamlit.testing.v1 import AppTest

from attendance_iq.domain.models import AttendanceRecord
from attendance_iq.domain.policy import AttendancePolicy
from attendance_iq.domain.subjects import classify_courses
from attendance_iq.engine.calculations import analyse
from attendance_iq.parsing import extract_from_pages
from attendance_iq.report.pdf_report import build_pdf

APP = str(pathlib.Path(__file__).resolve().parent.parent / "app.py")


def test_pdf_report_builds_in_memory(sample_pages):
    r = extract_from_pages(sample_pages)
    a = analyse(r.records, AttendancePolicy(), classify_courses([x.course_raw for x in r.records]))
    pdf = build_pdf(a, r, r.metadata)
    assert pdf.startswith(b"%PDF") and len(pdf) > 2000
    assert b"TEST STUDENT" not in pdf  # personal data excluded by default


def test_pdf_report_handles_special_characters_and_empty_data():
    recs = (AttendanceRecord(1, "R&D <b>Lab</b>", dt.date(2026, 7, 1), dt.time(9), dt.time(10), "NU", 1),)
    from attendance_iq.parsing.validation import validate
    from attendance_iq.parsing.base import ParsedReport
    from attendance_iq.domain.models import ExtractionResult, ReportMetadata
    meta = ReportMetadata()
    w, v = validate(ParsedReport(list(recs), meta, [], True, False))
    r = ExtractionResult("x", 1, recs, meta, (), w, v)
    a = analyse(recs, AttendancePolicy(), classify_courses(["R&D <b>Lab</b>"]))
    assert build_pdf(a, r, meta).startswith(b"%PDF")


def _app_with(result):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["extraction"] = result
    return at.run()


def test_landing_screen_renders():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception


def test_dashboard_renders_and_reset_clears_state(sample_pages):
    at = _app_with(extract_from_pages(sample_pages))
    assert not at.exception and len(at.tabs) == 8
    at.button(key="reset_top").click().run()
    assert "extraction" not in at.session_state and not at.exception


def test_review_gate_for_incomplete_extraction(sample_pages):
    sample_pages[1] = sample_pages[1].replace("5 Mathematics I", "9 Mathematics I")  # serial gap
    at = _app_with(extract_from_pages(sample_pages))
    assert not at.exception and len(at.tabs) == 0  # gate shown, not the dashboard
    next(b for b in at.button if b.label == "Show results anyway").click().run()
    assert not at.exception and len(at.tabs) == 8
