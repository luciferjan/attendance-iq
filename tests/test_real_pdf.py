"""Optional regression test against a real report.

Set ATTENDANCE_IQ_SAMPLE_PDF to a local file path to run it. The real PDF is
personal data and must never be committed (see .gitignore).
"""

import os
from collections import Counter

import pytest

from attendance_iq.parsing import extract_attendance

PATH = os.environ.get("ATTENDANCE_IQ_SAMPLE_PDF")


@pytest.mark.skipif(not PATH, reason="ATTENDANCE_IQ_SAMPLE_PDF not set")
def test_reference_report():
    with open(PATH, "rb") as f:
        r = extract_attendance(f.read())
    assert r.page_count == 18
    assert len(r.records) == 385 and not r.rejected
    assert Counter(x.status_code for x in r.records) == {"P": 311, "A": 72, "NU": 2}
    assert r.validation.status == "verified"
    assert {x.serial for x in r.records} == set(range(1, 386))
    assert len({x.course_raw for x in r.records}) == 9
