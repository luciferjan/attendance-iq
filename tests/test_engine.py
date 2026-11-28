"""Engine tests with hand-computed numbers on synthetic data."""

import datetime as dt

import pytest

from attendance_iq.domain.models import AttendanceRecord
from attendance_iq.domain.policy import AttendancePolicy, Treatment
from attendance_iq.domain.subjects import PRACTICAL, THEORY, apply_overrides, classify_courses
from attendance_iq.engine.calculations import ABOVE, BELOW, CRITICAL, NO_DATA, analyse, forecast_rows, pct, status_for
from attendance_iq.engine.forecast import lectures_needed


def rec(serial, course, code, day=2, month=7):
    return AttendanceRecord(serial, course, dt.date(2026, month, day), dt.time(10), dt.time(11), code, 1)


def build(rows, policy=None):
    recs = [rec(i + 1, c, code, day=(i % 27) + 1) for i, (c, code) in enumerate(rows)]
    mapping = classify_courses([r.course_raw for r in recs])
    return analyse(recs, policy or AttendancePolicy(), mapping)


# ---- subjects
def test_theory_practical_grouping_and_truncation():
    m = classify_courses(["Mathematics I", "Mathematics I Practical", "Statistical Test Analysis & Inferencing",
                          "Statis Test Analysis & Inferencing Prac", "Research Methodolog DS"])
    assert m["Mathematics I Practical"].subject == "Mathematics I" and m["Mathematics I Practical"].kind == PRACTICAL
    assert m["Statis Test Analysis & Inferencing Prac"].subject == "Statistical Test Analysis & Inferencing"
    assert m["Research Methodolog DS"].kind == THEORY


def test_different_subjects_are_not_merged():
    m = classify_courses(["Mathematics I", "Mathematics II", "Data Mining", "Database Mining Lab"])
    assert len({c.subject for c in m.values()}) == 4


def test_practical_marker_variants():
    for name in ("Physics Practical", "Physics Prac", "Physics Lab", "Physics (P)", "Physics Practical 2"):
        c = classify_courses(["Physics", name])[name]
        assert c.kind == PRACTICAL and c.subject == "Physics"


def test_overrides_apply():
    m = classify_courses(["Workshop", "Physics"])
    out = apply_overrides(m, {"Workshop": ("Physics", PRACTICAL), "Physics": ("", "bogus")})
    assert out["Workshop"].subject == "Physics" and out["Workshop"].kind == PRACTICAL
    assert out["Physics"].subject == "Physics" and out["Physics"].kind == THEORY  # blank/invalid ignored


# ---- calculations
def test_overall_is_total_based_not_average_of_subjects():
    # Subject A: 1/1 = 100%.  Subject B: 1/9 = 11.1%.  Average of subjects = 55.6%; true total = 2/10 = 20%.
    rows = [("A", "P")] + [("B", "P")] + [("B", "A")] * 8
    a = build(rows)
    assert a.totals.conducted == 10 and a.totals.attended == 2
    assert a.totals.percentage == pytest.approx(20.0)


def test_status_policy_and_pending_exclusion():
    a = build([("M", "P"), ("M", "A"), ("M", "NU"), ("M", "AG")])
    t = a.totals
    assert (t.conducted, t.attended, t.absent, t.excluded) == (3, 2, 1, 1)  # NU excluded, AG credited
    strict = build([("M", "P"), ("M", "AG")], AttendancePolicy({"P": Treatment.ATTENDED, "AG": Treatment.ABSENT}))
    assert strict.totals.attended == 1 and strict.totals.conducted == 2


def test_unknown_code_is_excluded_not_counted():
    a = build([("M", "P"), ("M", "ZZ")])
    assert a.totals.conducted == 1 and a.totals.excluded == 1


def test_zero_confirmed_sessions_is_insufficient_data_not_zero():
    a = build([("M", "NU"), ("M", "NU")])
    assert a.totals.percentage is None
    assert a.subjects.loc[0, "Status"] == NO_DATA and a.eligible == NO_DATA
    assert pct(0, 0) is None


def test_statuses_and_eligibility():
    assert status_for(80, 10, 70, 10) == ABOVE
    assert status_for(65, 10, 70, 10) == BELOW
    assert status_for(59.9, 10, 70, 10) == CRITICAL
    assert status_for(None, 0, 70, 10) == NO_DATA
    good = build([("M", "P")] * 8 + [("M", "A")] * 2)  # 80%
    assert good.eligible == "Eligible"
    risky = build([("A", "P")] * 10 + [("B", "A")] * 3)  # overall 76.9% but B = 0%
    assert risky.overall_status == ABOVE and risky.eligible == "At risk" and "B" in risky.critical


def test_theory_and_practical_kept_separate():
    a = build([("Physics", "P"), ("Physics", "A"), ("Physics Practical", "P"), ("Physics Practical", "P")])
    row = a.subjects.iloc[0]
    assert (row["Theory attended"], row["Theory conducted"]) == (1, 2)
    assert (row["Practical attended"], row["Practical conducted"]) == (2, 2)
    assert row["Combined %"] == pytest.approx(75.0)
    assert len(a.practicals) == 1 and a.practicals.iloc[0]["Practical %"] == pytest.approx(100.0)


def test_monthly_breakdown():
    recs = [rec(1, "M", "P", 1, 7), rec(2, "M", "A", 2, 7), rec(3, "M", "P", 1, 8)]
    a = analyse(recs, AttendancePolicy(), classify_courses(["M"]))
    assert a.monthly["Month"].tolist() == ["Jul 2026", "Aug 2026"]
    assert a.monthly["Overall %"].tolist() == [50.0, 100.0]


# ---- forecast
@pytest.mark.parametrize("a,c,t,n", [(6, 10, 75, 6), (7, 10, 75, 2), (0, 4, 50, 4), (3, 4, 75, 0), (9, 10, 75, 0)])
def test_forecast_formula(a, c, t, n):
    f = lectures_needed(a, c, t)
    # verify n is minimal: attending n works, n-1 does not (unless 0)
    assert f.needed == n
    if f.needed:
        assert (a + f.needed) / (c + f.needed) >= t / 100
        assert (a + f.needed - 1) / (c + f.needed - 1) < t / 100


def test_forecast_edge_cases():
    assert lectures_needed(8, 10, 75).state == "reached"
    assert lectures_needed(0, 0, 75).state == "no_data"
    assert lectures_needed(9, 10, 100).state == "unreachable"
    assert lectures_needed(10, 10, 100).state == "reached"
    assert lectures_needed(7, 10, 72.5).needed == 1 and lectures_needed(6, 10, 72.5).needed == 5


def test_forecast_rows_cover_overall_and_components():
    a = build([("P1", "P"), ("P1", "A"), ("P1 Practical", "A"), ("P1 Practical", "A")])
    fc = forecast_rows(a, 75, 70)
    assert fc["Scope"].tolist() == ["Overall", "P1", "P1"] and fc["Type"].tolist() == ["All", THEORY, PRACTICAL]
