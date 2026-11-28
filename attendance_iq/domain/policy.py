"""Configurable attendance policy: how each attendance code is counted."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Treatment(str, Enum):
    ATTENDED = "attended"  # counts as conducted AND attended
    ABSENT = "absent"  # counts as conducted, not attended
    EXCLUDED = "excluded"  # pending: left out of the confirmed denominator


TREATMENT_LABELS = {
    Treatment.ATTENDED: "Count as attended",
    Treatment.ABSENT: "Count as absent",
    Treatment.EXCLUDED: "Exclude (pending)",
}

# Defaults. AG / L differ between colleges, so the UI always lets the user change them.
DEFAULT_TREATMENTS: dict[str, Treatment] = {
    "P": Treatment.ATTENDED,
    "A": Treatment.ABSENT,
    "AG": Treatment.ATTENDED,
    "L": Treatment.ATTENDED,
    "NU": Treatment.EXCLUDED,
}


@dataclass(frozen=True)
class AttendancePolicy:
    treatments: dict[str, Treatment] = field(default_factory=lambda: dict(DEFAULT_TREATMENTS))
    subject_threshold: float = 70.0  # % below which a subject is flagged
    overall_target: float = 75.0  # % required overall
    critical_gap: float = 10.0  # points below a threshold at which status becomes Critical

    def treatment_for(self, code: str) -> Treatment:
        """Unknown codes are excluded (never silently counted either way)."""
        return self.treatments.get(code.upper(), Treatment.EXCLUDED)
