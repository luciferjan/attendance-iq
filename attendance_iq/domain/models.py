"""Plain data containers shared by the parsing, engine and UI layers.

Everything here is immutable (or a simple container) and holds no behaviour
beyond convenience properties. Personal fields are excluded from ``repr`` so
they cannot leak into a log line or traceback by accident.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from enum import Enum


class Severity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


@dataclass(frozen=True)
class AttendanceRecord:
    """One attendance row exactly as extracted (no policy applied)."""

    serial: int
    course_raw: str
    date: dt.date
    start: dt.time
    end: dt.time
    status_code: str  # upper-cased code as printed, e.g. "P", "A", "NU"
    page: int


@dataclass(frozen=True)
class ReportMetadata:
    """Header block of a report. Personal fields are hidden from repr."""

    student_name: str | None = field(default=None, repr=False)
    student_number: str | None = field(default=None, repr=False)
    roll_number: str | None = field(default=None, repr=False)
    academic_session: str | None = None
    program: str | None = None
    period_start: dt.date | None = None
    period_end: dt.date | None = None
    legend: dict[str, str] = field(default_factory=dict)  # code -> meaning


@dataclass(frozen=True)
class RejectedLine:
    """Text that looked like attendance data but could not be turned into a record."""

    page: int
    text: str
    reason: str


@dataclass(frozen=True)
class ExtractionWarning:
    severity: Severity
    code: str  # stable machine-readable identifier
    message: str  # human-readable
    serials: tuple[int, ...] = ()


@dataclass(frozen=True)
class ValidationCheck:
    label: str
    passed: bool
    detail: str
    severity_if_failed: Severity = Severity.WARNING


@dataclass(frozen=True)
class ValidationSummary:
    """Outcome of deterministic parsing checks (not an AI confidence score)."""

    checks: tuple[ValidationCheck, ...]
    rows_parsed: int
    rows_rejected: int

    @property
    def status(self) -> str:
        """'failed' (nothing usable), 'review' (needs the user's attention) or 'verified'."""
        if self.rows_parsed == 0:
            return "failed"
        blocking = (Severity.WARNING, Severity.ERROR)
        if any(not c.passed and c.severity_if_failed in blocking for c in self.checks):
            return "review"
        return "verified"

    @property
    def passed_count(self) -> int:
        return sum(1 for c in self.checks if c.passed)


@dataclass(frozen=True)
class ExtractionResult:
    parser_name: str
    page_count: int
    records: tuple[AttendanceRecord, ...]
    metadata: ReportMetadata
    rejected: tuple[RejectedLine, ...]
    warnings: tuple[ExtractionWarning, ...]
    validation: ValidationSummary
