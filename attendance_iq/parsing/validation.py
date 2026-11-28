"""Format-agnostic validation of parsed records.

Produces warnings plus a deterministic checklist (not an AI confidence score).
Records are never removed here; problems are only reported.
"""

from __future__ import annotations

import datetime as dt
from collections import defaultdict

from attendance_iq import config
from attendance_iq.domain.models import (
    AttendanceRecord,
    ExtractionWarning,
    Severity,
    ValidationCheck,
    ValidationSummary,
)
from attendance_iq.parsing.base import ParsedReport


def _secs(t: dt.time) -> int:
    return t.hour * 3600 + t.minute * 60 + t.second


def _fmt(d: dt.date) -> str:
    return f"{d.strftime('%b')} {d.day}, {d.year}"


def _ranges(serials: list[int]) -> str:
    return ", ".join(str(s) for s in serials[:10]) + (" …" if len(serials) > 10 else "")


def validate(parsed: ParsedReport) -> tuple[tuple[ExtractionWarning, ...], ValidationSummary]:
    recs = parsed.records
    meta = parsed.metadata
    warnings: list[ExtractionWarning] = []
    checks: list[ValidationCheck] = []

    def check(label, passed, detail, severity=Severity.WARNING, code="", serials=()):
        checks.append(ValidationCheck(label, passed, detail, severity))
        if not passed:
            warnings.append(ExtractionWarning(severity, code or label, detail, tuple(serials)))

    check(
        "Table header found",
        parsed.header_found,
        "Attendance table header found." if parsed.header_found else "No attendance table header was found.",
        Severity.ERROR,
        "missing_header",
    )

    n_rej = len(parsed.rejected)
    check(
        "Every row-like line was read",
        n_rej == 0,
        f"All {len(recs)} rows were read."
        if n_rej == 0
        else f"{n_rej} line(s) looked like attendance rows but could not be read. See the list below.",
        Severity.WARNING,
        "rejected_rows",
    )

    serials = sorted(r.serial for r in recs)
    dup_serials = sorted({s for s in serials if serials.count(s) > 1}) if serials else []
    gaps = [(a, b) for a, b in zip(serials, serials[1:]) if b - a > 1]
    starts_at_one = bool(serials) and serials[0] == 1
    contiguous = not gaps and not dup_serials and starts_at_one
    if contiguous:
        detail = f"Serial numbers run 1–{serials[-1]} with no gaps."
    else:
        bits = []
        if serials and not starts_at_one:
            bits.append(f"first serial is {serials[0]}, not 1")
        if gaps:
            bits.append("gaps after serial " + _ranges([a for a, _ in gaps]))
        if dup_serials:
            bits.append("repeated serial " + _ranges(dup_serials))
        detail = "Serial numbers are not continuous (" + "; ".join(bits) + "). Rows may be missing."
    check("Serial numbers continuous", contiguous or not recs, detail, Severity.WARNING, "serial_gap")

    known = set(config.DEFAULT_KNOWN_CODES) | {c.upper() for c in meta.legend}
    unknown = sorted({r.status_code for r in recs if r.status_code not in known})
    check(
        "All attendance codes recognised",
        not unknown,
        "All attendance codes are recognised."
        if not unknown
        else "Unrecognised attendance code(s): " + ", ".join(unknown) + ". Review how they should be counted.",
        Severity.WARNING,
        "unknown_code",
        [r.serial for r in recs if r.status_code in unknown],
    )

    missing = [r.serial for r in recs if not r.course_raw]
    check(
        "Every row has a course name",
        not missing,
        "Every row has a course name."
        if not missing
        else f"{len(missing)} row(s) have no course name (serial {_ranges(missing)}).",
        Severity.WARNING,
        "missing_course",
        missing,
    )

    bad_time = [r.serial for r in recs if r.end <= r.start]
    check(
        "Session times are valid",
        not bad_time,
        "Every session ends after it starts."
        if not bad_time
        else f"{len(bad_time)} row(s) end before they start (serial {_ranges(bad_time)}).",
        Severity.WARNING,
        "bad_time",
        bad_time,
    )

    if meta.period_start and meta.period_end:
        outside = [r.serial for r in recs if not meta.period_start <= r.date <= meta.period_end]
        check(
            "Dates fall inside the report period",
            not outside,
            f"All dates fall within {_fmt(meta.period_start)} – {_fmt(meta.period_end)}."
            if not outside
            else f"{len(outside)} row(s) are dated outside the report period (serial {_ranges(outside)}).",
            Severity.WARNING,
            "outside_period",
            outside,
        )

    seen: dict[tuple, int] = {}
    dups: list[int] = []
    for r in recs:
        key = (r.course_raw.lower(), r.date, r.start, r.end)
        if key in seen:
            dups.extend([seen[key], r.serial])
        else:
            seen[key] = r.serial
    dups = sorted(set(dups))
    check(
        "No duplicate sessions",
        not dups,
        "No duplicate sessions found."
        if not dups
        else f"Duplicate sessions (same course, date and time) at serial {_ranges(dups)}. They were kept.",
        Severity.WARNING,
        "duplicate",
        dups,
    )

    # Informational: overlapping sessions of different courses on the same day.
    by_day: dict[dt.date, list[AttendanceRecord]] = defaultdict(list)
    for r in recs:
        by_day[r.date].append(r)
    overlaps: list[tuple[AttendanceRecord, AttendanceRecord]] = []
    for day_recs in by_day.values():
        day_recs.sort(key=lambda r: (r.start, r.serial))
        for i, a in enumerate(day_recs):
            for b in day_recs[i + 1 :]:
                if _secs(b.start) >= _secs(a.end):
                    break
                if a.course_raw.lower() != b.course_raw.lower():
                    overlaps.append((a, b))
    check(
        "No overlapping sessions",
        not overlaps,
        "No overlapping sessions."
        if not overlaps
        else f"{len(overlaps)} pair(s) of sessions overlap in time. Both were kept and counted; this can be a portal quirk.",
        Severity.INFO,
        "overlap",
        sorted({r.serial for pair in overlaps for r in pair}),
    )
    for a, b in overlaps[: config.MAX_LISTED_OVERLAPS]:
        warnings.append(
            ExtractionWarning(
                Severity.INFO,
                "overlap_pair",
                f"Serial {a.serial} and {b.serial} overlap on {_fmt(a.date)}.",
                (a.serial, b.serial),
            )
        )

    nu = [r.serial for r in recs if r.status_code == "NU"]
    checks.append(
        ValidationCheck(
            "Pending (not updated) rows",
            not nu,
            "No rows are marked Not Updated."
            if not nu
            else f"{len(nu)} row(s) are marked Not Updated and will be treated as pending.",
            Severity.INFO,
        )
    )
    if nu:
        warnings.append(
            ExtractionWarning(Severity.INFO, "pending_rows", checks[-1].detail, tuple(nu))
        )

    summary = ValidationSummary(tuple(checks), rows_parsed=len(recs), rows_rejected=n_rej)
    return tuple(warnings), summary
