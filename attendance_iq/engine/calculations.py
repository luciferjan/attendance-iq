"""Deterministic attendance calculations. No AI model is ever involved.

    attendance % = attended sessions / conducted sessions x 100

Overall attendance is computed from session totals, never as an average of subject
percentages. A subject with zero confirmed sessions has *no* percentage (None), it is not 0%.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from attendance_iq.domain.models import AttendanceRecord
from attendance_iq.domain.policy import AttendancePolicy, Treatment
from attendance_iq.domain.subjects import PRACTICAL, THEORY, CourseClass, UNNAMED

ABOVE, BELOW, CRITICAL, NO_DATA = "Above target", "Below target", "Critical", "Insufficient data"


def pct(attended: int, conducted: int) -> float | None:
    return None if conducted <= 0 else attended / conducted * 100


def status_for(percentage: float | None, conducted: int, threshold: float, critical_gap: float) -> str:
    if conducted <= 0 or percentage is None:
        return NO_DATA
    if percentage >= threshold:
        return ABOVE
    return CRITICAL if percentage < threshold - critical_gap else BELOW


@dataclass(frozen=True)
class Totals:
    conducted: int
    attended: int
    absent: int
    excluded: int  # pending / not counted
    percentage: float | None
    by_code: dict[str, int]


@dataclass(frozen=True)
class Analysis:
    sessions: pd.DataFrame  # one row per record, with subject, kind and counted flags
    totals: Totals
    subjects: pd.DataFrame
    practicals: pd.DataFrame
    monthly: pd.DataFrame
    overall_status: str
    eligible: str  # "Eligible" | "At risk" | "Insufficient data"
    below_threshold: tuple[str, ...]
    critical: tuple[str, ...]
    policy: AttendancePolicy
    period: tuple[str, str] | None = None


def build_sessions(
    records: tuple[AttendanceRecord, ...] | list[AttendanceRecord],
    policy: AttendancePolicy,
    mapping: dict[str, CourseClass],
) -> pd.DataFrame:
    rows = []
    for r in records:
        cls = mapping.get(r.course_raw) or CourseClass(r.course_raw, r.course_raw or UNNAMED, THEORY)
        t = policy.treatment_for(r.status_code)
        rows.append(
            {
                "serial": r.serial,
                "course_raw": r.course_raw,
                "subject": cls.subject,
                "kind": cls.kind,
                "date": pd.Timestamp(r.date),
                "start": r.start,
                "end": r.end,
                "code": r.status_code,
                "attended": int(t is Treatment.ATTENDED),
                "absent": int(t is Treatment.ABSENT),
                "excluded": int(t is Treatment.EXCLUDED),
            }
        )
    df = pd.DataFrame(
        rows,
        columns=[
            "serial", "course_raw", "subject", "kind", "date", "start", "end",
            "code", "attended", "absent", "excluded",
        ],
    )
    df["conducted"] = df["attended"] + df["absent"]
    df["month"] = df["date"].dt.to_period("M").astype(str)
    df["weekday"] = df["date"].dt.day_name()
    return df


def _sum(df: pd.DataFrame) -> tuple[int, int]:
    return int(df["attended"].sum()), int(df["conducted"].sum())


def analyse(
    records: tuple[AttendanceRecord, ...] | list[AttendanceRecord],
    policy: AttendancePolicy,
    mapping: dict[str, CourseClass],
) -> Analysis:
    df = build_sessions(records, policy, mapping)
    attended, conducted = _sum(df)
    totals = Totals(
        conducted=conducted,
        attended=attended,
        absent=int(df["absent"].sum()),
        excluded=int(df["excluded"].sum()),
        percentage=pct(attended, conducted),
        by_code={k: int(v) for k, v in df["code"].value_counts().sort_index().items()},
    )

    subject_rows = []
    for subject in dict.fromkeys(df["subject"]):
        sdf = df[df["subject"] == subject]
        th, pr = sdf[sdf["kind"] == THEORY], sdf[sdf["kind"] == PRACTICAL]
        ta, tc = _sum(th)
        pa, pc = _sum(pr)
        ca, cc = ta + pa, tc + pc
        c_pct = pct(ca, cc)
        subject_rows.append(
            {
                "Subject": subject,
                "Theory attended": ta if len(th) else None,
                "Theory conducted": tc if len(th) else None,
                "Theory %": pct(ta, tc),
                "Practical attended": pa if len(pr) else None,
                "Practical conducted": pc if len(pr) else None,
                "Practical %": pct(pa, pc),
                "Combined attended": ca,
                "Combined conducted": cc,
                "Combined %": c_pct,
                "Pending": int(sdf["excluded"].sum()),
                "Status": status_for(c_pct, cc, policy.subject_threshold, policy.critical_gap),
                "has_theory": bool(len(th)),
                "has_practical": bool(len(pr)),
            }
        )
    subjects = pd.DataFrame(subject_rows)

    practical_rows = []
    for _, row in subjects[subjects["has_practical"]].iterrows() if len(subjects) else []:
        practical_rows.append(
            {
                "Subject": row["Subject"],
                "Attended": row["Practical attended"],
                "Conducted": row["Practical conducted"],
                "Practical %": row["Practical %"],
                "Theory %": row["Theory %"],
                "Status": status_for(
                    row["Practical %"], int(row["Practical conducted"]), policy.subject_threshold, policy.critical_gap
                ),
            }
        )
    practicals = pd.DataFrame(
        practical_rows, columns=["Subject", "Attended", "Conducted", "Practical %", "Theory %", "Status"]
    )

    monthly_rows = []
    for month, mdf in df.groupby("month", sort=True):
        a, c = _sum(mdf)
        ta, tc = _sum(mdf[mdf["kind"] == THEORY])
        pa, pc = _sum(mdf[mdf["kind"] == PRACTICAL])
        label = pd.Period(month).strftime("%b %Y")
        monthly_rows.append(
            {
                "Month": label, "Attended": a, "Conducted": c, "Overall %": pct(a, c),
                "Theory %": pct(ta, tc), "Practical %": pct(pa, pc), "Pending": int(mdf["excluded"].sum()),
            }
        )
    monthly = pd.DataFrame(
        monthly_rows, columns=["Month", "Attended", "Conducted", "Overall %", "Theory %", "Practical %", "Pending"]
    )

    overall_status = status_for(totals.percentage, conducted, policy.overall_target, policy.critical_gap)
    below = tuple(
        subjects.loc[subjects["Status"].isin([BELOW, CRITICAL]), "Subject"].tolist() if len(subjects) else []
    )
    critical = tuple(subjects.loc[subjects["Status"] == CRITICAL, "Subject"].tolist() if len(subjects) else [])
    if conducted == 0:
        eligible = NO_DATA
    elif overall_status == ABOVE and not below:
        eligible = "Eligible"
    else:
        eligible = "At risk"

    period = None
    if len(df):
        period = (df["date"].min().strftime("%d %b %Y"), df["date"].max().strftime("%d %b %Y"))

    return Analysis(df, totals, subjects, practicals, monthly, overall_status, eligible, below, critical, policy, period)


def forecast_rows(analysis: Analysis, target_overall: float, target_subject: float) -> pd.DataFrame:
    """Forecast table: overall, then every theory and practical component."""
    from attendance_iq.engine.forecast import lectures_needed

    rows = []

    def add(name: str, kind: str, a: int, c: int, target: float) -> None:
        f = lectures_needed(a, c, target)
        rows.append(
            {
                "Scope": name, "Type": kind, "Attended": a, "Conducted": c,
                "Current %": f.current_pct, "Target %": float(target),
                "Additional lectures": f.needed, "Projected %": f.projected_pct, "State": f.state,
            }
        )

    add("Overall", "All", analysis.totals.attended, analysis.totals.conducted, target_overall)
    s = analysis.subjects
    for _, r in s.iterrows():
        if r["has_theory"]:
            add(r["Subject"], THEORY, int(r["Theory attended"]), int(r["Theory conducted"]), target_subject)
        if r["has_practical"]:
            add(r["Subject"], PRACTICAL, int(r["Practical attended"]), int(r["Practical conducted"]), target_subject)
    return pd.DataFrame(rows)
