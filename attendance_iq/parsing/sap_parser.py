"""Parser for the SAP-style "Attendance Report" PDF (ZSVKM / Mithibai layout).

Row layout, one line per session:

    <Sr> <Course name> <Mon D, YYYY> <h:mm:ss AM> <h:mm:ss PM> <Code>

The parser is line-based and tolerant: it handles repeated page headers, rows
whose text wraps onto several lines, rows that continue across a page break,
irregular spacing, and a missing course name. Anything that looks like a row
but cannot be turned into a record is returned in ``rejected`` rather than
dropped.
"""

from __future__ import annotations

import datetime as dt
import re

from attendance_iq.domain.models import AttendanceRecord, RejectedLine, ReportMetadata
from attendance_iq.parsing.base import BaseParser, ParsedReport

_DATE = r"(?P<date>[A-Za-z]{3,9}\.?\s+\d{1,2},\s*\d{4})"
_TIME = r"\d{1,2}:\d{2}(?::\d{2})?\s*[AaPp][Mm]"

ROW_RE = re.compile(
    rf"^(?P<sr>\d+)\s+(?:(?P<course>.+?)\s+)?{_DATE}\s+"
    rf"(?P<start>{_TIME})\s+(?P<end>{_TIME})\s+(?P<code>[A-Za-z]{{1,4}})$"
)
CANDIDATE_RE = re.compile(r"^\d{1,6}\s+\S")
PAGE_FOOTER_RE = re.compile(r"^Page\s+\d+\s+of\s+\d+$", re.IGNORECASE)
HEADER_FRAGMENT_RE = re.compile(
    r"^(?:sr|no\.?|attenda(?:nce)?|nce)(?:\s+(?:sr|no\.?|attenda(?:nce)?|nce))*$", re.IGNORECASE
)
LEGEND_ITEM_RE = re.compile(r"\b([A-Z]{1,3})\s*-\s*([A-Za-z][A-Za-z ]*?)(?=\s*:|\s*$)")
TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})(?::(\d{2}))?\s*([AaPp][Mm])$")

_MONTHS = {
    name: i
    for i, name in enumerate(
        ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1
    )
}

_META_PATTERNS = {
    "student_name": re.compile(r"^Student Name\s+(.+)$", re.IGNORECASE),
    "student_number": re.compile(r"^Student Number\s+(.+)$", re.IGNORECASE),
    "roll_number": re.compile(r"^Roll No\.?\s+(.+)$", re.IGNORECASE),
    "academic_session": re.compile(r"^Academic Year\b.*?Session\s+(.+)$", re.IGNORECASE),
    "program": re.compile(r"^Program Name\s+(.+)$", re.IGNORECASE),
}
_PERIOD_RE = re.compile(
    r"Duration\s*:\s*From\s+(\d{2}\.\d{2}\.\d{4})\s+to\s+(\d{2}\.\d{2}\.\d{4})", re.IGNORECASE
)


def _norm(raw: str) -> str:
    return re.sub(r"\s+", " ", raw).strip()


def _is_full_header(line: str) -> bool:
    low = line.lower()
    return "course name" in low and "date" in low and "start time" in low


def _is_header_line(line: str) -> bool:
    return _is_full_header(line) or bool(HEADER_FRAGMENT_RE.match(line))


def _parse_date(text: str) -> dt.date:
    m = re.match(r"^([A-Za-z]{3,9})\.?\s+(\d{1,2}),\s*(\d{4})$", text.strip())
    if not m or m.group(1)[:3].lower() not in _MONTHS:
        raise ValueError(f"Unreadable date '{text}'")
    try:
        return dt.date(int(m.group(3)), _MONTHS[m.group(1)[:3].lower()], int(m.group(2)))
    except ValueError as exc:
        raise ValueError(f"Invalid calendar date '{text}'") from exc


def _parse_time(text: str) -> dt.time:
    m = TIME_RE.match(text.strip())
    if not m:
        raise ValueError(f"Unreadable time '{text}'")
    hour, minute, second = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    if not (1 <= hour <= 12 and minute < 60 and second < 60):
        raise ValueError(f"Invalid time '{text}'")
    hour = hour % 12 + (12 if m.group(4).upper() == "PM" else 0)
    return dt.time(hour, minute, second)


def _parse_dotted_date(text: str) -> dt.date | None:
    try:
        d, m, y = (int(p) for p in text.split("."))
        return dt.date(y, m, d)
    except ValueError:
        return None


def _record_from_match(m: re.Match[str], page: int) -> AttendanceRecord:
    return AttendanceRecord(
        serial=int(m.group("sr")),
        course_raw=(m.group("course") or "").strip(),
        date=_parse_date(m.group("date")),
        start=_parse_time(m.group("start")),
        end=_parse_time(m.group("end")),
        status_code=m.group("code").upper(),
        page=page,
    )


def _parse_legend(line: str) -> dict[str, str]:
    items = {code: meaning.strip() for code, meaning in LEGEND_ITEM_RE.findall(line)}
    return items if len(items) >= 3 else {}


class SapAttendanceParser(BaseParser):
    name = "SAP student attendance report"

    def can_parse(self, pages: list[str]) -> float:
        header = False
        candidates = matched = 0
        for page in pages:
            for raw in page.splitlines():
                line = _norm(raw)
                if _is_full_header(line):
                    header = True
                elif header and CANDIDATE_RE.match(line):
                    candidates += 1
                    if ROW_RE.match(line):
                        matched += 1
        if not header or matched == 0:
            return 0.0
        return matched / candidates

    def parse(self, pages: list[str]) -> ParsedReport:
        records: list[AttendanceRecord] = []
        rejected: list[RejectedLine] = []
        meta: dict[str, str] = {}
        period: tuple[dt.date | None, dt.date | None] = (None, None)
        legend: dict[str, str] = {}
        header_found = in_table = in_footer = False
        pending: list[str] = []
        pending_page = 0

        def reject(page: int, text: str, reason: str) -> None:
            rejected.append(RejectedLine(page, text, reason))

        def flush(reason: str) -> None:
            nonlocal pending
            if pending:
                reject(pending_page, " ".join(pending), reason)
                pending = []

        def accept(m: re.Match[str], page: int, text: str) -> None:
            try:
                records.append(_record_from_match(m, page))
            except ValueError as exc:
                reject(page, text, str(exc))

        for page_no, page_text in enumerate(pages, 1):
            for raw in page_text.splitlines():
                line = _norm(raw)
                if not line or PAGE_FOOTER_RE.match(line):
                    continue
                if _is_header_line(line):
                    if _is_full_header(line):
                        header_found = in_table = True
                    continue  # pending rows may continue after a repeated page header

                if not in_table:
                    pm = _PERIOD_RE.search(line)
                    if pm:
                        period = (_parse_dotted_date(pm.group(1)), _parse_dotted_date(pm.group(2)))
                    for key, pattern in _META_PATTERNS.items():
                        mm = pattern.match(line)
                        if mm:
                            meta[key] = mm.group(1).strip()
                    continue

                found = _parse_legend(line)
                if found:
                    legend.update(found)
                    in_footer = True
                    flush("Row was incomplete when the table ended")
                    continue

                m = ROW_RE.match(line)
                if m:
                    flush("Row was incomplete before the next row began")
                    accept(m, page_no, line)
                    continue

                if pending:
                    pending.append(line)
                    joined = " ".join(pending)
                    m = ROW_RE.match(joined)
                    if m:
                        accept(m, pending_page, joined)
                        pending = []
                    elif len(pending) >= 4:
                        flush("Row could not be reassembled from wrapped lines")
                    continue

                if in_footer:
                    continue
                if CANDIDATE_RE.match(line):
                    pending, pending_page = [line], page_no
                    continue
                reject(page_no, line, "Unrecognised text inside the attendance table")

        flush("Row was incomplete at the end of the document")

        metadata = ReportMetadata(
            student_name=meta.get("student_name"),
            student_number=meta.get("student_number"),
            roll_number=meta.get("roll_number"),
            academic_session=meta.get("academic_session"),
            program=meta.get("program"),
            period_start=period[0],
            period_end=period[1],
            legend=legend,
        )
        return ParsedReport(records, metadata, rejected, header_found, bool(legend))
