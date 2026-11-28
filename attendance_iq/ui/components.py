"""Reusable HTML building blocks. Every dynamic string is HTML-escaped, because course
names come from an uploaded PDF and must be treated as untrusted."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from attendance_iq.engine.calculations import ABOVE, BELOW, CRITICAL, NO_DATA


def e(value: object) -> str:
    return html.escape(str(value), quote=True)


def render(markup: str) -> None:
    """Render HTML; lines are stripped so Markdown never treats indentation as a code block."""
    st.markdown("".join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)


def fmt_pct(value: float | None, digits: int = 1) -> str:
    return "—" if value is None or pd.isna(value) else f"{value:.{digits}f}%"


def fmt_int(value: object) -> str:
    return "—" if value is None or pd.isna(value) else f"{int(value)}"


def badge(status: str) -> str:
    cls = {ABOVE: "ok", BELOW: "warn", CRITICAL: "bad", NO_DATA: "none",
           "Eligible": "ok", "At risk": "bad"}.get(status, "none")
    return f'<span class="iq-badge {cls}">{e(status)}</span>'


def section(eyebrow: str, title: str, note: str | None = None) -> None:
    render(
        f'<div class="iq-section"><div class="iq-eyebrow">{e(eyebrow)}</div><h2>{e(title)}</h2>'
        + (f'<p class="iq-note">{e(note)}</p>' if note else "")
        + "</div>"
    )


def kpi(label: str, value: str, sub: str = "", *, gold: bool = False, hero: bool = False, big: bool = False) -> str:
    cls = ("gold " if gold else "") + ("hero" if hero else "")
    return (
        f'<div class="iq-kpi{" big" if big else ""}"><div class="iq-label">{e(label)}</div>'
        f'<div class="v {cls}">{e(value)}</div>' + (f'<div class="s">{e(sub)}</div>' if sub else "") + "</div>"
    )


def kpi_grid(items: list[str]) -> None:
    render(f'<div class="iq-kpis">{"".join(items)}</div>')


def pct_bar(value: float | None, threshold: float, status: str | None = None) -> str:
    if value is None or pd.isna(value):
        return '<span class="iq-dash">—</span>'
    cls = {BELOW: "warn", CRITICAL: "bad"}.get(status or "", "")
    if status is None and value < threshold:
        cls = "bad" if value < threshold - 10 else "warn"
    width = max(0.0, min(100.0, value))
    return (
        f'<div class="iq-pct"><div class="iq-bar"><i class="{cls}" style="width:{width:.1f}%"></i>'
        f'<u style="left:{max(0.0, min(100.0, threshold)):.1f}%"></u></div>'
        f'<span class="mono">{value:.1f}%</span></div>'
    )


def alert(title: str, detail: str, level: str = "warn") -> None:
    cls = {"bad": " bad", "ok": " ok"}.get(level, "")
    render(f'<div class="iq-alert{cls}"><div class="t">{e(title)}</div><div class="d">{e(detail)}</div></div>')


def subject_table(df: pd.DataFrame, threshold: float) -> str:
    head = ["Subject", "Theory attended", "Theory conducted", "Theory %", "Practical attended",
            "Practical conducted", "Practical %", "Combined %", "Status"]
    rows = []
    for _, r in df.iterrows():
        rows.append(
            "<tr>"
            f'<td class="subj">{e(r["Subject"])}</td>'
            f'<td class="num">{fmt_int(r["Theory attended"])}</td>'
            f'<td class="num">{fmt_int(r["Theory conducted"])}</td>'
            f'<td>{pct_bar(r["Theory %"], threshold)}</td>'
            f'<td class="num">{fmt_int(r["Practical attended"])}</td>'
            f'<td class="num">{fmt_int(r["Practical conducted"])}</td>'
            f'<td>{pct_bar(r["Practical %"], threshold)}</td>'
            f'<td>{pct_bar(r["Combined %"], threshold, r["Status"])}</td>'
            f'<td>{badge(r["Status"])}</td></tr>'
        )
    return _table(head, rows)


def practical_table(df: pd.DataFrame, threshold: float) -> str:
    head = ["Practical", "Attended", "Conducted", "Practical %", "Theory %", "Status"]
    rows = []
    for _, r in df.iterrows():
        rows.append(
            "<tr>"
            f'<td class="subj">{e(r["Subject"])} <span class="iq-label">Practical</span></td>'
            f'<td class="num">{fmt_int(r["Attended"])}</td><td class="num">{fmt_int(r["Conducted"])}</td>'
            f'<td>{pct_bar(r["Practical %"], threshold, r["Status"])}</td>'
            f'<td>{pct_bar(r["Theory %"], threshold)}</td>'
            f'<td>{badge(r["Status"])}</td></tr>'
        )
    return _table(head, rows)


def _table(head: list[str], rows: list[str]) -> str:
    ths = "".join(f"<th>{e(h)}</th>" for h in head)
    return f'<div class="iq-tablewrap"><table class="iq"><thead><tr>{ths}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
