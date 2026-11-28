"""Interface every college-format parser implements.

Adding support for a new PDF layout means adding one module with a subclass of
``BaseParser`` and registering it in ``extractor.PARSERS``. Parsers only *parse*;
validation is format-agnostic and lives in ``validation.py``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from attendance_iq.domain.models import AttendanceRecord, RejectedLine, ReportMetadata


@dataclass
class ParsedReport:
    records: list[AttendanceRecord]
    metadata: ReportMetadata
    rejected: list[RejectedLine]
    header_found: bool
    legend_found: bool


class BaseParser(ABC):
    name: str

    @abstractmethod
    def can_parse(self, pages: list[str]) -> float:
        """Return a 0..1 score for how well this parser fits the document (0 = not at all)."""

    @abstractmethod
    def parse(self, pages: list[str]) -> ParsedReport:
        """Extract every attendance row. Must never silently drop a row-like line."""
