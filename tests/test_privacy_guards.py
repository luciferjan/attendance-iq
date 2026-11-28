"""Static guards for the zero-persistence promise."""

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent / "attendance_iq"
FORBIDDEN = {
    r"\bimport\s+logging\b|\bfrom\s+logging\b": "logging",
    r"\btempfile\b": "temp files (use in-memory buffers)",
    r"(?<![.\w])open\s*\(": "file open()",
    r"\bprint\s*\(": "print()",
    r"\bsqlite3\b|\bshelve\b|\bpickle\b": "persistence modules",
    r"st\.cache_data|st\.cache_resource|lru_cache|@cache\b": "shared caches (cross-user leakage risk)",
    r"localStorage|sessionStorage|indexedDB": "browser storage",
}


def test_no_persistence_or_logging_in_package():
    offenders = []
    for path in ROOT.rglob("*.py"):
        text = path.read_text()
        for pattern, label in FORBIDDEN.items():
            if re.search(pattern, text):
                offenders.append(f"{path.relative_to(ROOT.parent)}: {label}")
    assert not offenders, offenders
