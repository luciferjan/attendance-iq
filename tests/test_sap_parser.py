import datetime as dt

import pytest

from attendance_iq.domain.models import Severity
from attendance_iq.parsing import extract_from_pages
from attendance_iq.parsing.errors import UnsupportedFormatError
from attendance_iq.parsing.sap_parser import SapAttendanceParser


def test_parses_all_rows_and_metadata(sample_pages):
    r = extract_from_pages(sample_pages)
    assert [x.serial for x in r.records] == [1, 2, 3, 4, 5]
    assert [x.status_code for x in r.records] == ["P", "A", "P", "NU", "P"]
    first = r.records[0]
    assert first.course_raw == "Mathematics I"
    assert first.date == dt.date(2026, 7, 2)
    assert first.start == dt.time(11, 30, 1) and first.end == dt.time(12, 30, 0)
    assert r.records[1].start == dt.time(12, 30, 1)  # PM conversion
    assert r.metadata.period_start == dt.date(2026, 7, 1)
    assert r.metadata.legend["NU"] == "Not Updated"
    assert r.validation.rows_rejected == 0


def test_status_levels(sample_pages):
    r = extract_from_pages(sample_pages)
    assert r.validation.status == "verified"  # NU is informational only
    assert any(w.code == "pending_rows" and w.serials == (4,) for w in r.warnings)


def test_repr_hides_personal_fields(sample_pages):
    r = extract_from_pages(sample_pages)
    text = repr(r.metadata)
    assert "TEST STUDENT" not in text and "X001" not in text and "000000" not in text


def test_wrapped_row_is_reassembled(sample_pages):
    sample_pages[0] = sample_pages[0].replace(
        "2 Machine Learning Jul 2, 2026 12:30:01 PM 1:30:00 PM A",
        "2 Machine\nLearning Jul 2, 2026 12:30:01 PM 1:30:00 PM A",
    )
    r = extract_from_pages(sample_pages)
    assert len(r.records) == 5 and not r.rejected
    assert r.records[1].course_raw == "Machine Learning"


def test_row_continuing_across_page_break(sample_pages):
    sample_pages[0] = sample_pages[0].replace(
        "3 Machine Learning Practical Jul 3, 2026 1:30:01 PM 2:30:00 PM P",
        "3 Machine Learning Practical",
    )
    sample_pages[1] = sample_pages[1].replace(
        "4 Statis", "Jul 3, 2026 1:30:01 PM 2:30:00 PM P\n4 Statis", 1
    ).replace("Course Name Date Start Time End Time", "Course Name Date Start Time End Time", 1)
    r = extract_from_pages(sample_pages)
    assert [x.serial for x in r.records] == [1, 2, 3, 4, 5] and not r.rejected


def test_unreadable_row_is_rejected_not_dropped(sample_pages):
    sample_pages[1] = sample_pages[1].replace("5 Mathematics I Jul 5", "5 Mathematics I Feb 31")
    r = extract_from_pages(sample_pages)
    assert len(r.records) == 4 and len(r.rejected) == 1
    assert "Invalid calendar date" in r.rejected[0].reason
    assert r.validation.status == "review"


def test_gap_in_serials_is_flagged(sample_pages):
    sample_pages[1] = sample_pages[1].replace("5 Mathematics I", "7 Mathematics I")
    r = extract_from_pages(sample_pages)
    assert any(w.code == "serial_gap" for w in r.warnings)
    assert r.validation.status == "review"


def test_unknown_code_and_duplicate_flagged(sample_pages):
    sample_pages[1] = sample_pages[1].replace(
        "5 Mathematics I Jul 5, 2026 11:30:01 AM 12:30:00 PM P",
        "5 Mathematics I Jul 2, 2026 11:30:01 AM 12:30:00 PM Z",
    )
    r = extract_from_pages(sample_pages)
    codes = {w.code for w in r.warnings}
    assert {"unknown_code", "duplicate"} <= codes
    assert len(r.records) == 5  # nothing dropped


def test_missing_course_name_is_kept_and_flagged(sample_pages):
    sample_pages[0] = sample_pages[0].replace("1 Mathematics I Jul 2", "1 Jul 2")
    r = extract_from_pages(sample_pages)
    assert r.records[0].course_raw == ""
    assert any(w.code == "missing_course" for w in r.warnings)


def test_overlap_is_informational(sample_pages):
    sample_pages[0] = sample_pages[0].replace(
        "3 Machine Learning Practical Jul 3, 2026 1:30:01 PM 2:30:00 PM P",
        "3 Machine Learning Practical Jul 2, 2026 12:30:01 PM 1:30:00 PM P",
    )
    r = extract_from_pages(sample_pages)
    assert any(w.code == "overlap_pair" and w.severity is Severity.INFO for w in r.warnings)
    assert r.validation.status == "verified"


def test_date_outside_period_flagged(sample_pages):
    sample_pages[1] = sample_pages[1].replace("Jul 5, 2026", "Aug 5, 2026")
    r = extract_from_pages(sample_pages)
    assert any(w.code == "outside_period" for w in r.warnings)


def test_new_legend_code_is_recognised(sample_pages):
    sample_pages[1] = sample_pages[1].replace("NU - Not Updated", "NU - Not Updated : OD - On Duty")
    sample_pages[1] = sample_pages[1].replace(
        "5 Mathematics I Jul 5, 2026 11:30:01 AM 12:30:00 PM P",
        "5 Mathematics I Jul 5, 2026 11:30:01 AM 12:30:00 PM OD",
    )
    r = extract_from_pages(sample_pages)
    assert not any(w.code == "unknown_code" for w in r.warnings)


def test_unrecognised_layout_raises():
    with pytest.raises(UnsupportedFormatError):
        extract_from_pages(["Some other document\nwith no attendance table"])


def test_can_parse_scores_zero_without_header():
    assert SapAttendanceParser().can_parse(["1 Maths Jul 2, 2026 1:00:00 PM 2:00:00 PM P"]) == 0.0
