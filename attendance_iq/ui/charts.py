"""Plotly charts styled to the Attendance IQ design system."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from attendance_iq.config import COLORS as C
from attendance_iq.engine.calculations import ABOVE, BELOW, CRITICAL, Analysis

_STATUS_COLOR = {ABOVE: C["gold"], BELOW: C["warning"], CRITICAL: C["danger"]}
_CODE_COLOR = {"P": C["success"], "A": C["danger"], "AG": C["gold"], "L": C["warning"], "NU": C["muted"]}
_WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _style(fig: go.Figure, height: int = 360, legend: bool = True) -> go.Figure:
    fig.update_layout(
        height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=C["text2"], size=12),
        margin=dict(l=10, r=10, t=20, b=10), showlegend=legend,
        legend=dict(orientation="h", y=1.12, x=0, font=dict(size=11)),
        hoverlabel=dict(bgcolor=C["elevated"], bordercolor=C["border"], font=dict(color=C["text"])),
    )
    fig.update_xaxes(gridcolor=C["border"], zerolinecolor=C["border"], linecolor=C["border"])
    fig.update_yaxes(gridcolor=C["border"], zerolinecolor=C["border"], linecolor=C["border"])
    return fig


def _empty(message: str) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, font=dict(color=C["muted"], size=14))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _style(fig, 240, legend=False)


def monthly_trend(a: Analysis) -> go.Figure:
    m = a.monthly
    if m.empty or m["Overall %"].isna().all():
        return _empty("No confirmed sessions to chart")
    fig = go.Figure()
    for col, color, width in (("Overall %", C["gold"], 3), ("Theory %", C["text2"], 1.5), ("Practical %", C["success"], 1.5)):
        fig.add_trace(go.Scatter(x=m["Month"], y=m[col], name=col.replace(" %", ""), mode="lines+markers",
                                 line=dict(color=color, width=width), marker=dict(size=7), connectgaps=False,
                                 hovertemplate="%{x}: %{y:.1f}%<extra>" + col.replace(" %", "") + "</extra>"))
    fig.add_hline(y=a.policy.overall_target, line=dict(color=C["muted"], dash="dot"),
                  annotation_text=f"Target {a.policy.overall_target:g}%", annotation_font_color=C["muted"])
    fig.update_yaxes(range=[0, 105], ticksuffix="%")
    return _style(fig)


def subject_comparison(a: Analysis) -> go.Figure:
    s = a.subjects[a.subjects["Combined %"].notna()].sort_values("Combined %")
    if s.empty:
        return _empty("No confirmed sessions to chart")
    fig = go.Figure(go.Bar(
        x=s["Combined %"], y=s["Subject"], orientation="h",
        marker_color=[_STATUS_COLOR.get(x, C["muted"]) for x in s["Status"]],
        text=[f"{v:.1f}%" for v in s["Combined %"]], textposition="outside", textfont=dict(color=C["text"]),
        hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
    fig.add_vline(x=a.policy.subject_threshold, line=dict(color=C["text2"], dash="dot"))
    fig.update_xaxes(range=[0, 112], ticksuffix="%")
    return _style(fig, max(260, 60 * len(s) + 80), legend=False)


def theory_vs_practical(a: Analysis) -> go.Figure:
    s = a.subjects
    if s.empty:
        return _empty("No data")
    fig = go.Figure()
    fig.add_trace(go.Bar(name="Theory", x=s["Subject"], y=s["Theory %"], marker_color=C["gold"]))
    fig.add_trace(go.Bar(name="Practical", x=s["Subject"], y=s["Practical %"], marker_color="#8C8374"))
    fig.add_hline(y=a.policy.subject_threshold, line=dict(color=C["muted"], dash="dot"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(range=[0, 105], ticksuffix="%")
    return _style(fig)


def status_distribution(a: Analysis, legend: dict[str, str]) -> go.Figure:
    counts = a.totals.by_code
    if not counts:
        return _empty("No data")
    labels = [f"{legend.get(k, k)} ({k})" for k in counts]
    fig = go.Figure(go.Pie(
        labels=labels, values=list(counts.values()), hole=0.62, sort=False,
        marker=dict(colors=[_CODE_COLOR.get(k, "#8C8374") for k in counts], line=dict(color=C["bg"], width=2)),
        textinfo="value", textfont=dict(color=C["text"]),
        hovertemplate="%{label}: %{value} sessions (%{percent})<extra></extra>"))
    fig.update_layout(legend=dict(orientation="v", x=1.02, y=0.5))
    return _style(fig, 340)


def weekday_distribution(a: Analysis) -> go.Figure:
    df = a.sessions
    g = df.groupby("weekday")[["attended", "conducted"]].sum().reindex(_WEEKDAYS).dropna()
    g = g[g["conducted"] > 0]
    if g.empty:
        return _empty("No confirmed sessions to chart")
    g["pct"] = g["attended"] / g["conducted"] * 100
    fig = go.Figure(go.Bar(
        x=g.index, y=g["pct"], marker_color=C["gold"], customdata=g[["attended", "conducted"]].values,
        text=[f"{v:.0f}%" for v in g["pct"]], textposition="outside", textfont=dict(color=C["text"]),
        hovertemplate="%{x}: %{customdata[0]} of %{customdata[1]} attended (%{y:.1f}%)<extra></extra>"))
    fig.update_yaxes(range=[0, 112], ticksuffix="%")
    return _style(fig, legend=False)


def running_overall(a: Analysis) -> go.Figure:
    df = a.sessions
    daily = df.groupby("date")[["attended", "conducted"]].sum().sort_index().cumsum()
    daily = daily[daily["conducted"] > 0]
    if daily.empty:
        return _empty("No confirmed sessions to chart")
    pct = daily["attended"] / daily["conducted"] * 100
    fig = go.Figure(go.Scatter(x=daily.index, y=pct, mode="lines", line=dict(color=C["gold"], width=2.5),
                               fill="tozeroy", fillcolor="rgba(199,163,74,.07)",
                               hovertemplate="%{x|%d %b %Y}: %{y:.1f}%<extra></extra>"))
    fig.add_hline(y=a.policy.overall_target, line=dict(color=C["muted"], dash="dot"),
                  annotation_text=f"Target {a.policy.overall_target:g}%", annotation_font_color=C["muted"])
    fig.update_yaxes(range=[0, 105], ticksuffix="%")
    return _style(fig, legend=False)


def practical_comparison(a: Analysis) -> go.Figure:
    p = a.practicals[a.practicals["Practical %"].notna()].sort_values("Practical %")
    if p.empty:
        return _empty("No practical sessions to chart")
    fig = go.Figure(go.Bar(
        x=p["Practical %"], y=p["Subject"], orientation="h",
        marker_color=[_STATUS_COLOR.get(x, C["muted"]) for x in p["Status"]],
        text=[f"{v:.1f}%" for v in p["Practical %"]], textposition="outside", textfont=dict(color=C["text"]),
        hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
    fig.add_vline(x=a.policy.subject_threshold, line=dict(color=C["text2"], dash="dot"))
    fig.update_xaxes(range=[0, 112], ticksuffix="%")
    return _style(fig, max(240, 60 * len(p) + 80), legend=False)
