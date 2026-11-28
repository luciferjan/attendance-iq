"""Public entry point: PDF bytes in, validated ``ExtractionResult`` out."""

from __future__ import annotations

from attendance_iq import config
from attendance_iq.domain.models import ExtractionResult
from attendance_iq.parsing.base import BaseParser
from attendance_iq.parsing.errors import UnsupportedFormatError
from attendance_iq.parsing.pdf_reader import read_pdf_pages
from attendance_iq.parsing.sap_parser import SapAttendanceParser
from attendance_iq.parsing.validation import validate

# Register new college formats here.
PARSERS: tuple[BaseParser, ...] = (SapAttendanceParser(),)


def extract_from_pages(pages: list[str]) -> ExtractionResult:
    scored = [(p.can_parse(pages), p) for p in PARSERS]
    score, parser = max(scored, key=lambda sp: sp[0])
    if score < config.MIN_PARSER_SCORE:
        raise UnsupportedFormatError(
            "This PDF's layout is not recognised. Attendance IQ currently supports the "
            "SAP-style 'Attendance Report' with Course Name, Date, Start Time, End Time and "
            "Attendance columns."
        )
    parsed = parser.parse(pages)
    warnings, summary = validate(parsed)
    return ExtractionResult(
        parser_name=parser.name,
        page_count=len(pages),
        records=tuple(parsed.records),
        metadata=parsed.metadata,
        rejected=tuple(parsed.rejected),
        warnings=warnings,
        validation=summary,
    )


def extract_attendance(pdf_bytes: bytes) -> ExtractionResult:
    """Read and parse an uploaded PDF held in memory. Raises ``AttendanceIQError`` subclasses."""
    return extract_from_pages(read_pdf_pages(pdf_bytes))
