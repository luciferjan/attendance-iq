"""Subject normalisation: split theory from practical and group matching courses.

Colleges print course names inconsistently (``Statistical Test ...`` for theory but a
truncated ``Statis Test ... Prac`` for the practical). The engine:

1. detects a practical marker at the end of a name (Practical, Prac, Pract, Lab, (P) ...),
2. strips it to get the subject's base name,
3. groups base names that are identical, or that differ only by a truncated word
   (one word is a prefix of the other), but never merges two groups that each already
   have their own theory (or own practical) course, so different subjects stay apart,
4. lets the user override any result in the UI.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

THEORY = "Theory"
PRACTICAL = "Practical"
UNNAMED = "Unnamed course"

_PRACTICAL_WORDS = {"practical", "practicals", "pract", "prac", "lab", "labs", "laboratory"}
_PRACTICAL_PAREN = {"(p)", "(pr)", "(prac)", "(pract)", "(practical)", "(lab)"}
_NUMBER_RE = re.compile(r"^(\d+|[ivx]+)$", re.IGNORECASE)
_MIN_TRUNCATION_LEN = 5  # a shortened word must keep at least this many letters to match


@dataclass(frozen=True)
class CourseClass:
    raw: str
    subject: str
    kind: str  # THEORY or PRACTICAL


def _word_key(token: str) -> str:
    return re.sub(r"[^a-z0-9&]+", "", token.lower())


def _split_practical(raw: str) -> tuple[list[str], bool]:
    """Return (base tokens, is_practical)."""
    tokens = [t for t in re.split(r"\s+", raw.strip()) if t and t not in {"-", "–", "—", ":"}]
    end = len(tokens)
    # Optional trailing number only when it follows a practical marker ("Practical 2").
    probe = end
    if probe >= 2 and _NUMBER_RE.match(_word_key(tokens[probe - 1])):
        if _word_key(tokens[probe - 2]) in _PRACTICAL_WORDS:
            probe -= 1
    if probe >= 1:
        last = tokens[probe - 1]
        if _word_key(last) in _PRACTICAL_WORDS or last.lower() in _PRACTICAL_PAREN:
            return tokens[: probe - 1], True
    return tokens, False


def _tokens_compatible(a: list[str], b: list[str]) -> bool:
    if len(a) != len(b) or not a:
        return False
    for x, y in zip(a, b):
        if x == y:
            continue
        short, long_ = sorted((x, y), key=len)
        if len(short) >= _MIN_TRUNCATION_LEN and long_.startswith(short):
            continue
        return False
    return True


@dataclass
class _Cluster:
    keys: list[str]
    candidates: list[str]  # original-case base names
    theory: set[str]
    practical: set[str]

    def merge(self, other: "_Cluster") -> None:
        self.candidates += other.candidates
        self.theory |= other.theory
        self.practical |= other.practical


def classify_courses(raw_names: Iterable[str]) -> dict[str, CourseClass]:
    """Map every distinct raw course name to a (subject, kind)."""
    names = list(dict.fromkeys(raw_names))  # unique, in order of appearance
    parsed: dict[str, tuple[list[str], bool]] = {n: _split_practical(n) for n in names}

    clusters: dict[str, _Cluster] = {}
    cluster_of: dict[str, str] = {}
    for raw in names:
        base_tokens, is_practical = parsed[raw]
        key_tokens = [k for k in (_word_key(t) for t in base_tokens) if k]
        key = " ".join(key_tokens) or "\0unnamed"
        c = clusters.setdefault(key, _Cluster([key], [], set(), set()))
        c.candidates.append(" ".join(base_tokens))
        (c.practical if is_practical else c.theory).add(raw)
        cluster_of[raw] = key

    # Merge clusters that differ only by truncated words, keeping subjects apart.
    changed = True
    while changed:
        changed = False
        keys = list(clusters)
        for i, ka in enumerate(keys):
            for kb in keys[i + 1 :]:
                a, b = clusters[ka], clusters[kb]
                if ka.startswith("\0") or kb.startswith("\0"):
                    continue
                if a.theory and b.theory or a.practical and b.practical:
                    continue
                if _tokens_compatible(ka.split(), kb.split()):
                    a.merge(b)
                    for raw, k in cluster_of.items():
                        if k == kb:
                            cluster_of[raw] = ka
                    del clusters[kb]
                    changed = True
                    break
            if changed:
                break

    result: dict[str, CourseClass] = {}
    for raw in names:
        cluster = clusters[cluster_of[raw]]
        subject = max(cluster.candidates, key=len).strip() or UNNAMED
        kind = PRACTICAL if raw in cluster.practical else THEORY
        result[raw] = CourseClass(raw=raw, subject=subject if cluster_of[raw] != "\0unnamed" else UNNAMED, kind=kind)
    return result


def apply_overrides(
    mapping: dict[str, CourseClass], overrides: dict[str, tuple[str, str]]
) -> dict[str, CourseClass]:
    """Apply user corrections: raw name -> (subject, kind). Blank subjects keep the default."""
    out = dict(mapping)
    for raw, (subject, kind) in overrides.items():
        if raw not in out:
            continue
        subject = (subject or "").strip() or out[raw].subject
        kind = kind if kind in (THEORY, PRACTICAL) else out[raw].kind
        out[raw] = CourseClass(raw=raw, subject=subject, kind=kind)
    return out
