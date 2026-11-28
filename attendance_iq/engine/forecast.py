"""Attendance projection: how many consecutive sessions must be attended to reach a target.

    n = ceil((t * C - A) / (1 - t))

Derived from (A + n) / (C + n) >= t. Exact fractions are used so results never suffer from
floating-point rounding. This is a mathematical projection, not a prediction of the
college's future timetable.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Forecast:
    attended: int
    conducted: int
    current_pct: float | None
    target_pct: float
    needed: int | None  # None when unreachable or no data
    projected_pct: float | None
    state: str  # "reached" | "needed" | "unreachable" | "no_data"


def lectures_needed(attended: int, conducted: int, target_pct: float) -> Forecast:
    current = None if conducted == 0 else attended / conducted * 100
    if conducted == 0:
        return Forecast(attended, conducted, None, target_pct, None, None, "no_data")

    t = Fraction(str(target_pct)) / 100
    if Fraction(attended, conducted) >= t:
        return Forecast(attended, conducted, current, target_pct, 0, current, "reached")
    if t >= 1:  # only reachable if never absent, which is already handled above
        return Forecast(attended, conducted, current, target_pct, None, None, "unreachable")

    n = max(0, math.ceil((t * conducted - attended) / (1 - t)))
    projected = (attended + n) / (conducted + n) * 100
    return Forecast(attended, conducted, current, target_pct, n, projected, "needed")
