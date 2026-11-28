"""Build the downloadable PDF summary entirely in memory (reportlab, no temp files)."""

from __future__ import annotations

import datetime as dt
import io
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from attendance_iq.config import COLORS as C
from attendance_iq.domain.models import ExtractionResult, ReportMetadata
from attendance_iq.domain.policy import TREATMENT_LABELS
from attendance_iq.engine.calculations import ABOVE, BELOW, CRITICAL, Analysis, forecast_rows

INK, GOLD, GOLD_DARK = colors.HexColor("#1B1914"), colors.HexColor(C["gold"]), colors.HexColor("#8A6E22")
GRID, SOFT = colors.HexColor("#D9D2C3"), colors.HexColor("#F6F2E8")
STATUS_RGB = {ABOVE: colors.HexColor("#2E7D55"), BELOW: colors.HexColor("#B07F1F"), CRITICAL: colors.HexColor("#B4483D")}

H1 = ParagraphStyle("h1", fontName="Times-Bold", fontSize=24, leading=28, textColor=INK, spaceAfter=2)
H2 = ParagraphStyle("h2", fontName="Times-Bold", fontSize=14, leading=18, textColor=INK, spaceBefore=14, spaceAfter=6)
BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=8.8, leading=12.5, textColor=INK)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=7.6, leading=10.5, textColor=colors.HexColor("#5C564B"))
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8, leading=10)
BIGNUM = ParagraphStyle("bignum", fontName="Times-Bold", fontSize=17, leading=22, textColor=GOLD_DARK)
HEAD = ParagraphStyle("head", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)


def _p(text: object, style=CELL) -> Paragraph:
    return Paragraph(escape(str(text)), style)


def _pct(v: float | None) -> str:
    return "—" if v is None or pd.isna(v) else f"{v:.1f}%"


def _n(v: object) -> str:
    return "—" if v is None or pd.isna(v) else str(int(v))


def _table(rows: list[list], widths: list[float], status_col: int | None = None, align_right_from: int = 1) -> Table:
    t = Table(rows, colWidths=widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), INK), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SOFT]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, GRID), ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ALIGN", (align_right_from, 1), (-1, -1), "RIGHT"),
    ]
    t.setStyle(TableStyle(style))
    return t


def _bars(subjects: pd.DataFrame, threshold: float, width: float) -> Drawing:
    s = subjects[subjects["Combined %"].notna()]
    row_h, label_w = 16, 200
    h = max(30, row_h * len(s) + 14)
    d = Drawing(width, h)
    plot_w = width - label_w - 40
    x_thr = label_w + plot_w * threshold / 100
    for i, (_, r) in enumerate(s.iterrows()):
        y = h - 14 - i * row_h
        d.add(String(0, y + 2, str(r["Subject"])[:48], fontName="Helvetica", fontSize=7.6, fillColor=INK))
        d.add(Rect(label_w, y, plot_w, 7, fillColor=SOFT, strokeColor=None))
        d.add(Rect(label_w, y, plot_w * float(r["Combined %"]) / 100, 7, fillColor=STATUS_RGB.get(r["Status"], GOLD), strokeColor=None))
        d.add(String(label_w + plot_w + 4, y + 1, f'{r["Combined %"]:.1f}%', fontName="Helvetica", fontSize=7.4, fillColor=INK))
    d.add(Line(x_thr, 4, x_thr, h - 6, strokeColor=GOLD_DARK, strokeWidth=0.8, strokeDashArray=[2, 2]))
    d.add(String(x_thr - 20, h - 6, f"{threshold:g}% threshold", fontName="Helvetica", fontSize=6.5, fillColor=GOLD_DARK))
    return d


def build_pdf(
    analysis: Analysis,
    extraction: ExtractionResult,
    metadata: ReportMetadata,
    *,
    include_personal: bool = False,
    forecast_target_overall: float | None = None,
    forecast_target_subject: float | None = None,
) -> bytes:
    pol, tot = analysis.policy, analysis.totals
    t_all = forecast_target_overall if forecast_target_overall is not None else pol.overall_target
    t_sub = forecast_target_subject if forecast_target_subject is not None else pol.subject_threshold
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm,
                            topMargin=24 * mm, bottomMargin=18 * mm, title="Attendance IQ report", author="Attendance IQ")
    width = A4[0] - 32 * mm

    def chrome(canvas, _doc):
        canvas.saveState()
        canvas.setFillColor(colors.HexColor(C["bg"]))
        canvas.rect(0, A4[1] - 14 * mm, A4[0], 14 * mm, stroke=0, fill=1)
        canvas.setFillColor(GOLD)
        canvas.setFont("Times-Bold", 12)
        canvas.drawString(16 * mm, A4[1] - 9 * mm, "Attendance IQ")
        canvas.setFont("Courier", 7)
        canvas.setFillColor(colors.HexColor(C["text2"]))
        canvas.drawRightString(A4[0] - 16 * mm, A4[1] - 9 * mm, "ATTENDANCE REPORT")
        canvas.setFillColor(colors.HexColor("#7A7366"))
        canvas.setFont("Helvetica", 7)
        canvas.drawString(16 * mm, 10 * mm, "Generated in memory for this session only; Attendance IQ does not store reports or uploads.")
        canvas.drawRightString(A4[0] - 16 * mm, 10 * mm, f"Page {_doc.page}")
        canvas.restoreState()

    s: list = [Paragraph("Attendance report", H1)]
    meta_bits = [f"Generated {dt.date.today():%d %b %Y}"]
    if analysis.period:
        meta_bits.append(f"Sessions {analysis.period[0]} – {analysis.period[1]}")
    if metadata.academic_session:
        meta_bits.append(metadata.academic_session)
    if metadata.program:
        meta_bits.append(metadata.program)
    s.append(Paragraph(escape("  |  ".join(meta_bits)), SMALL))
    if include_personal and (metadata.student_name or metadata.roll_number):
        who = "  |  ".join(x for x in (metadata.student_name, f"Roll No. {metadata.roll_number}" if metadata.roll_number else None) if x)
        s.append(Paragraph(escape(who), BODY))
    s.append(Spacer(1, 8))

    # Summary
    kp = [
        [_p("OVERALL", HEAD), _p("TARGET", HEAD), _p("CONDUCTED", HEAD), _p("ATTENDED", HEAD), _p("ABSENT", HEAD), _p("PENDING", HEAD), _p("ELIGIBILITY", HEAD)],
        [Paragraph(f'<font name="Times-Bold" size="17" color="#8A6E22">{_pct(tot.percentage)}</font>', BIGNUM),
         _p(f"{pol.overall_target:g}%"), _p(tot.conducted), _p(tot.attended), _p(tot.absent), _p(tot.excluded), _p(analysis.eligible)],
    ]
    kt = Table(kp, colWidths=[width * x for x in (0.17, 0.12, 0.14, 0.13, 0.12, 0.12, 0.2)])
    kt.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), INK), ("BACKGROUND", (0, 1), (-1, 1), SOFT),
                            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 6),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 6), ("BOX", (0, 0), (-1, -1), 0.4, GRID)]))
    s.append(kt)
    if tot.percentage is not None:
        s.append(Paragraph(escape(f"{tot.attended} attended / {tot.conducted} conducted x 100 = {tot.percentage:.2f}% "
                                  f"({analysis.overall_status.lower()} against the {pol.overall_target:g}% target)."), SMALL))

    # Subjects
    s.append(Paragraph("Subject-wise attendance", H2))
    rows = [[_p(h, HEAD) for h in ("Subject", "Theory", "Theory %", "Practical", "Practical %", "Combined %", "Status")]]
    for _, r in analysis.subjects.iterrows():
        th = "—" if pd.isna(r["Theory conducted"]) else f'{_n(r["Theory attended"])}/{_n(r["Theory conducted"])}'
        pr = "—" if pd.isna(r["Practical conducted"]) else f'{_n(r["Practical attended"])}/{_n(r["Practical conducted"])}'
        col = STATUS_RGB.get(r["Status"], colors.grey).hexval()[2:]
        rows.append([_p(r["Subject"]), th, _pct(r["Theory %"]), pr, _pct(r["Practical %"]), _pct(r["Combined %"]),
                     Paragraph(f'<font color="#{col}">{escape(r["Status"])}</font>', CELL)])
    s.append(_table(rows, [width * x for x in (0.30, 0.10, 0.10, 0.10, 0.11, 0.12, 0.17)]))
    s.append(Spacer(1, 8))
    s.append(_bars(analysis.subjects, pol.subject_threshold, width))

    # Practicals
    if not analysis.practicals.empty:
        s.append(Paragraph("Practical attendance", H2))
        rows = [[_p(h, HEAD) for h in ("Practical", "Attended", "Conducted", "Practical %", "Status")]]
        for _, r in analysis.practicals.iterrows():
            rows.append([_p(r["Subject"]), _n(r["Attended"]), _n(r["Conducted"]), _pct(r["Practical %"]), _p(r["Status"])])
        s.append(_table(rows, [width * x for x in (0.42, 0.14, 0.14, 0.15, 0.15)]))

    # Alerts
    s.append(Paragraph("Alerts", H2))
    alerts: list[str] = []
    if analysis.overall_status in (BELOW, CRITICAL):
        alerts.append(f"Overall attendance ({_pct(tot.percentage)}) is {analysis.overall_status.lower()} against the {pol.overall_target:g}% target.")
    for name in analysis.critical:
        alerts.append(f"CRITICAL: {name} is far below the {pol.subject_threshold:g}% subject threshold.")
    for name in analysis.below_threshold:
        if name not in analysis.critical:
            alerts.append(f"{name} is below the {pol.subject_threshold:g}% subject threshold.")
    if tot.excluded:
        alerts.append(f"{tot.excluded} session(s) have a pending or excluded status and are not in the percentages.")
    if not alerts:
        alerts.append("No alerts: overall attendance and every subject meet their targets.")
    for a in alerts:
        s.append(Paragraph("&bull; " + escape(a), BODY))

    # Forecast
    fc = forecast_rows(analysis, t_all, t_sub)
    s.append(Paragraph("Attendance forecast", H2))
    s.append(Paragraph("Mathematical projection of consecutive sessions to attend, assuming perfect attendance from now on. "
                       "It is not a prediction of the college timetable.", SMALL))
    s.append(Spacer(1, 4))
    rows = [[_p(h, HEAD) for h in ("Scope", "Type", "Current", "Target", "Lectures needed", "Projected")]]
    for _, r in fc.iterrows():
        need = {"reached": "Target reached", "no_data": "No data", "unreachable": "Not reachable"}.get(r["State"], _n(r["Additional lectures"]))
        rows.append([_p(r["Scope"]), _p(r["Type"]), _pct(r["Current %"]), f'{r["Target %"]:g}%', need, _pct(r["Projected %"])])
    s.append(_table(rows, [width * x for x in (0.32, 0.12, 0.13, 0.11, 0.18, 0.14)], align_right_from=2))

    # Methodology
    method = [
        Paragraph("Calculation methodology", H2),
        Paragraph("<b>Attendance %</b> = attended sessions / conducted sessions x 100. Overall attendance uses session totals, "
                  "never an average of subject percentages. A subject with no confirmed sessions has no percentage.", BODY),
        Spacer(1, 4),
        Paragraph("<b>Forecast</b>: n = ceil((t x C - A) / (1 - t)), where t is the target as a decimal, C the conducted and A the attended sessions.", BODY),
        Spacer(1, 4),
        Paragraph(escape(f"<b>Status</b>: Above target at or over the threshold; Below target up to {pol.critical_gap:g} points under it; "
                         f"Critical more than {pol.critical_gap:g} points under it; Insufficient data when there are no confirmed sessions. "
                         f"Subject threshold {pol.subject_threshold:g}%, overall target {pol.overall_target:g}%.").replace("&lt;b&gt;", "<b>").replace("&lt;/b&gt;", "</b>"), BODY),
        Spacer(1, 6),
    ]
    prow = [[_p(h, HEAD) for h in ("Code", "Meaning in report", "Treatment used", "Sessions")]]
    for code, n in tot.by_code.items():
        prow.append([_p(code), _p(metadata.legend.get(code, "—")), _p(TREATMENT_LABELS[pol.treatment_for(code)]), _n(n)])
    method.append(_table(prow, [width * x for x in (0.12, 0.36, 0.34, 0.18)], align_right_from=3))
    v = extraction.validation
    method.append(Spacer(1, 6))
    method.append(Paragraph(escape(f"Extraction checks: {v.passed_count} of {len(v.checks)} passed; {v.rows_parsed} rows read, "
                                   f"{v.rows_rejected} could not be read. Status: {v.status}."), SMALL))
    s.append(KeepTogether(method))

    doc.build(s, onFirstPage=chrome, onLaterPages=chrome)
    return buf.getvalue()
