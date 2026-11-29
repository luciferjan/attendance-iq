
"""Streamlit screens: landing/upload, review gate, and the analytics dashboard.

State rules (stateless by design):
* Everything lives in ``st.session_state``, which Streamlit keeps per browser session,
  in server memory only. A page refresh starts a new session; Reset clears it explicitly.
* Nothing user-specific is ever cached (no st.cache_*), written to disk or logged.
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st

from attendance_iq import config
from attendance_iq.domain.models import ExtractionResult
from attendance_iq.domain.policy import DEFAULT_TREATMENTS, TREATMENT_LABELS, AttendancePolicy, Treatment
from attendance_iq.domain.subjects import PRACTICAL, THEORY, apply_overrides, classify_courses
from attendance_iq.engine.calculations import ABOVE, BELOW, CRITICAL, NO_DATA, Analysis, analyse, forecast_rows
from attendance_iq.parsing import AttendanceIQError, extract_attendance
from attendance_iq.report.pdf_report import build_pdf
from attendance_iq.ui import charts
from attendance_iq.ui.components import (
    alert, badge, e, fmt_int, fmt_pct, kpi, kpi_grid, practical_table, render, section, subject_table,
)

EXTRACTION, ACK, GEN = "extraction", "ack_review", "upload_gen"
BLOCKING_CHECKS = ("Table header found", "Every row-like line was read", "Serial numbers continuous")


# ---------------------------------------------------------------- shared chrome
def _reset() -> None:
    st.session_state.clear()


def nav(show_reset: bool) -> None:
    left, right = st.columns([5, 2], vertical_alignment="center")
    with left:
        render('<div class="iq-word">Attendance <b>IQ</b></div>')
    with right:
        if show_reset:
            st.button("↺ Upload another PDF", on_click=_reset, key="reset_top", width="stretch")
        else:
            render('<div class="iq-label" style="text-align:right">Stateless · No accounts · No storage</div>')
    render('<div style="border-bottom:1px solid var(--border);margin:.2rem 0 0"></div>')


def copyright_footer() -> None:
    """Display a copyright notice with the current year."""
    st.markdown(
        f"""
        <div style="
            text-align: center;
            padding: 24px 0 12px;
            margin-top: 50px;
            border-top: 1px solid rgba(227, 189, 85, 0.25);
            color: #B8AD9B;
            font-size: 12px;
            letter-spacing: 1px;
        ">
            © {datetime.now().year} Alankar Janawalekar. All Rights Reserved.
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------- landing
def landing() -> None:
    nav(False)
    render(
        '<div class="iq-hero"><div class="iq-eyebrow">Attendance analytics</div>'
        "<h1>Know exactly<br>where you <em>stand.</em></h1>"
        "<p>Upload the attendance PDF from your college portal and get your overall percentage, "
        "subject and practical breakdowns, trends and exactly how many lectures you need to reach your target. "
        "Calculated in plain Python, never by an AI model.</p></div>"
    )
    gen = st.session_state.setdefault(GEN, 0)
    upload = st.file_uploader(
        "Upload your attendance PDF", type=["pdf"], key=f"uploader_{gen}", label_visibility="collapsed"
    )
    render(
        '<div class="iq-label" style="margin:.7rem 0 1rem">PDF only · up to '
        f"{config.MAX_UPLOAD_BYTES // (1024 * 1024)} MB · text-based reports (not scans) · read in memory, never saved</div>"
    )
    clicked = st.button("Analyse attendance", type="primary", disabled=upload is None)

    if clicked and upload is not None:
        result, error, data = None, None, None
        try:
            data = upload.getvalue()
            result = extract_attendance(data)
        except AttendanceIQError as exc:
            error = str(exc)
        except Exception:  # noqa: BLE001 - never surface (or log) anything derived from the file
            error = (
                "Something unexpected went wrong while reading this file. Nothing was stored. "
                "Please check that it is the original, unedited attendance report PDF."
            )
        finally:
            data = None
        if result is not None:
            st.session_state[EXTRACTION] = result
            st.session_state[ACK] = False
            st.session_state[GEN] = gen + 1  # new uploader key drops the uploaded file from the widget
            st.rerun()
        st.error(error or "The file could not be processed.")

    render(
        '<div class="iq-cards">'
        '<div class="iq-card"><div class="iq-label">01 · Memory only</div><h4>Nothing is saved</h4>'
        "<p>Your PDF is processed in memory. No database, no files, no cookies, no browser storage.</p></div>"
        '<div class="iq-card"><div class="iq-label">02 · No accounts</div><h4>No sign-up, no history</h4>'
        "<p>Every upload is an independent calculation. Refresh the page and everything is gone.</p></div>"
        '<div class="iq-card"><div class="iq-label">03 · Deterministic</div><h4>No AI on your data</h4>'
        "<p>Percentages come from simple, testable arithmetic. Your document is never sent to an AI service.</p></div>"
        "</div>"
    )
    with st.expander("What “zero storage” does and does not mean"):
        st.markdown(
            "**What the app does:** reads your PDF from memory, keeps results only in your current session, "
            "never writes your upload or results to disk, and never logs names, roll numbers or attendance data.\n\n"
            "**What it cannot promise:** your file is sent over HTTPS to the server that hosts this app. "
            "Hosting providers run their own infrastructure (network equipment, platform logs, memory management) "
            "that this project does not control, so it cannot guarantee exactly when memory is reclaimed or what "
            "the platform records. If that is not acceptable for you, run Attendance IQ locally; the README explains how.\n\n"
            "**Fonts:** the interface loads fonts from Google Fonts, so your browser contacts Google to fetch them. "
            "Self-hosted deployments can switch this off in `attendance_iq/config.py`."
        )

    copyright_footer()


# ---------------------------------------------------------------- review gate
def _blocking_issues(result: ExtractionResult) -> list[str]:
    return [c.detail for c in result.validation.checks if not c.passed and c.label in BLOCKING_CHECKS]


def review_gate(result: ExtractionResult) -> None:
    nav(True)
    section("Before you continue", "Review the extraction",
            "Some rows could not be verified, so the percentages below may be incomplete. Nothing was discarded silently.")
    for issue in _blocking_issues(result):
        alert("Needs attention", issue, "bad")
    if result.rejected:
        st.dataframe(
            pd.DataFrame([{"Page": r.page, "Text": r.text, "Reason": r.reason} for r in result.rejected]),
            hide_index=True, width="stretch",
        )
    left, right = st.columns(2)
    if left.button("Show results anyway", type="primary", width="stretch"):
        st.session_state[ACK] = True
        st.rerun()
    right.button("Upload a different PDF", on_click=_reset, key="reset_gate", width="stretch")

    copyright_footer()


# ---------------------------------------------------------------- settings
def settings_panel(result: ExtractionResult) -> tuple[AttendancePolicy, dict]:
    section("Configuration", "Calculation settings",
            "Everything recalculates instantly. Change these to match your college's rules.")
    c1, c2, c3 = st.columns(3)
    subject_threshold = c1.number_input("Subject warning threshold (%)", 0.0, 100.0, 70.0, 1.0, key="subject_threshold")
    overall_target = c2.number_input("Overall attendance target (%)", 0.0, 100.0, 75.0, 1.0, key="overall_target")
    critical_gap = c3.number_input("“Critical” when this many points below", 0.0, 100.0, 10.0, 1.0, key="critical_gap")

    st.markdown("##### How each attendance code is counted")
    legend = result.metadata.legend
    present = list(dict.fromkeys(r.status_code for r in result.records))
    codes = list(dict.fromkeys(present + [c for c in legend if c not in present]))
    options = [t.value for t in Treatment]
    treatments: dict[str, Treatment] = {}
    cols = st.columns(3)
    for i, code in enumerate(codes):
        default = DEFAULT_TREATMENTS.get(code, Treatment.EXCLUDED).value
        meaning = legend.get(code, "Unknown code")
        tag = "" if code in present else " (not in this report)"
        choice = cols[i % 3].selectbox(
            f"{code} · {meaning}{tag}", options, index=options.index(default),
            format_func=lambda v: TREATMENT_LABELS[Treatment(v)], key=f"policy_{code}",
        )
        treatments[code] = Treatment(choice)
    if any(c in present for c in ("AG", "L")):
        st.caption("Colleges treat Attendance Granted (AG) and Late Admission (L) differently. Check your college's rules.")

    st.markdown("##### Subject classification")
    st.caption("Theory and practical courses are detected automatically. Correct any mistake below: "
               "give a theory and its practical the same Subject name to group them, or change Type.")
    base = classify_courses([r.course_raw for r in result.records])
    raws = list(base)
    frame = pd.DataFrame(
        [{"Course name in PDF": c.raw or "(blank)", "Subject": c.subject, "Type": c.kind} for c in base.values()]
    )
    edited = st.data_editor(
        frame, key="class_editor", hide_index=True, num_rows="fixed", width="stretch",
        disabled=["Course name in PDF"],
        column_config={
            "Subject": st.column_config.TextColumn(required=True),
            "Type": st.column_config.SelectboxColumn(options=[THEORY, PRACTICAL], required=True),
        },
    )
    overrides = {raws[i]: (str(edited.loc[i, "Subject"]), str(edited.loc[i, "Type"])) for i in range(len(raws))}
    policy = AttendancePolicy(treatments, float(subject_threshold), float(overall_target), float(critical_gap))
    return policy, apply_overrides(base, overrides)


# ---------------------------------------------------------------- tabs
def overview(a: Analysis, result: ExtractionResult) -> None:
    t, pol = a.totals, a.policy
    if result.validation.status == "review":
        alert("Extraction needs review", "Some automatic checks flagged issues. See the Data check tab.", "warn")
    meta = result.metadata
    bits = [x for x in (meta.program, meta.academic_session) if x]
    section("Overview", "Where you stand today", " · ".join(bits) + (f" · sessions {a.period[0]} – {a.period[1]}" if a.period else ""))

    overall_sub = f"{t.attended} of {t.conducted} sessions · target {pol.overall_target:g}%"
    kpi_grid([
        kpi("Overall attendance", fmt_pct(t.percentage), overall_sub, gold=True, hero=True, big=True),
        kpi("Conducted", str(t.conducted), "sessions counted"),
        kpi("Attended", str(t.attended), "sessions"),
        kpi("Absences", str(t.absent), "sessions"),
        kpi(f"Subjects below {pol.subject_threshold:g}%", str(len(a.below_threshold)), f"of {len(a.subjects)} subjects"),
        kpi("Eligibility", a.eligible, f"overall {a.overall_status.lower()}"),
    ])
    render(f'<div style="margin:-.6rem 0 1rem">{badge(a.overall_status)}</div>')

    legend = result.metadata.legend
    items = [kpi(legend.get(code, code), str(n), f"code {code} · {TREATMENT_LABELS[pol.treatment_for(code)].lower()}")
             for code, n in t.by_code.items()]
    items += [kpi("In the calculation", str(t.conducted), "confirmed sessions"),
              kpi("Excluded / pending", str(t.excluded), "not counted yet")]
    section("Breakdown", "Every session accounted for")
    kpi_grid(items)

    if t.excluded:
        alert("Pending sessions", f"{t.excluded} session(s) are excluded from the confirmed denominator until their status is "
              "updated by your college. Percentages will shift once they are resolved.", "warn")

    with st.expander("How was this calculated?"):
        if t.percentage is not None:
            render(
                f'<div class="iq-calc">Overall % = attended ÷ conducted × 100<br>'
                f"= <b>{t.attended}</b> ÷ <b>{t.conducted}</b> × 100 = <b>{t.percentage:.2f}%</b></div>"
            )
        st.markdown(
            "- **Conducted** = sessions counted as attended + sessions counted as absent (per the policy in Settings).\n"
            "- Overall attendance uses session **totals**, never an average of subject percentages.\n"
            "- A subject with no confirmed sessions shows “Insufficient data”, not 0%.\n"
            f"- **Eligible** means overall ≥ {pol.overall_target:g}% **and** every subject ≥ {pol.subject_threshold:g}%.\n"
            f"- **Critical** means more than {pol.critical_gap:g} points below the threshold."
        )


def subjects_tab(a: Analysis) -> None:
    section("Subject analysis", "Theory, practical and combined",
            "The tick on each bar marks your threshold. Combined = theory and practical sessions together.")
    if a.subjects.empty:
        st.info("No subjects were found.")
        return
    c1, c2, c3 = st.columns([3, 2, 3])
    statuses = [s for s in (ABOVE, BELOW, CRITICAL, NO_DATA) if s in set(a.subjects["Status"])]
    chosen = c1.multiselect("Filter by status", statuses, default=statuses, key="flt_status")
    sort = c2.selectbox("Sort by", ["Subject (A–Z)", "Combined % (lowest first)", "Combined % (highest first)",
                                     "Theory %", "Practical %"], key="sort_subjects")
    query = c3.text_input("Search subject", key="search_subject")
    df = a.subjects[a.subjects["Status"].isin(chosen)]
    if query:
        df = df[df["Subject"].str.contains(query, case=False, regex=False)]
    col, asc = {"Subject (A–Z)": ("Subject", True), "Combined % (lowest first)": ("Combined %", True),
                "Combined % (highest first)": ("Combined %", False), "Theory %": ("Theory %", True),
                "Practical %": ("Practical %", True)}[sort]
    df = df.sort_values(col, ascending=asc, na_position="last", key=(lambda s: s.str.lower()) if col == "Subject" else None)
    render(subject_table(df, a.policy.subject_threshold)) if len(df) else st.info("No subjects match these filters.")


def practicals_tab(a: Analysis) -> None:
    section("Practical analysis", "Practical attendance on its own")
    p = a.practicals
    if p.empty:
        st.info("No practical sessions were detected. If your practicals are named unusually, "
                "mark them as Practical in the Settings tab.")
        return
    pa, pc = int(p["Attended"].sum()), int(p["Conducted"].sum())
    kpi_grid([kpi("All practicals", fmt_pct(pa / pc * 100 if pc else None), f"{pa} of {pc} sessions", gold=True, hero=True, big=True),
              kpi("Practical subjects", str(len(p)), "detected")])
    render(practical_table(p.sort_values("Subject"), a.policy.subject_threshold))
    st.markdown("##### Subject-wise comparison")
    st.plotly_chart(charts.practical_comparison(a), config={"displayModeBar": False})


def trends_tab(a: Analysis, result: ExtractionResult) -> None:
    section("Attendance trends", "How your attendance moves", "All charts are interactive: hover for details.")
    left, right = st.columns(2)
    with left:
        st.markdown("##### Monthly attendance trend")
        st.plotly_chart(charts.monthly_trend(a), config={"displayModeBar": False})
        st.markdown("##### Theory versus practical")
        st.plotly_chart(charts.theory_vs_practical(a), config={"displayModeBar": False})
        st.markdown("##### Attendance by weekday")
        st.plotly_chart(charts.weekday_distribution(a), config={"displayModeBar": False})
    with right:
        st.markdown("##### Subject comparison")
        st.plotly_chart(charts.subject_comparison(a), config={"displayModeBar": False})
        st.markdown("##### Present versus absent distribution")
        st.plotly_chart(charts.status_distribution(a, result.metadata.legend), config={"displayModeBar": False})
        st.markdown("##### Running overall attendance")
        st.plotly_chart(charts.running_overall(a), config={"displayModeBar": False})


def _forecast_table(df: pd.DataFrame) -> str:
    head = ["Scope", "Type", "Attended", "Conducted", "Current", "Target", "Additional lectures", "Projected"]
    rows = []
    for _, r in df.iterrows():
        need = {"reached": "Target reached", "no_data": "No data", "unreachable": "Not reachable"}.get(
            r["State"], fmt_int(r["Additional lectures"]))
        rows.append(
            f'<tr><td class="subj">{e(r["Scope"])}</td><td class="num">{e(r["Type"])}</td>'
            f'<td class="num">{r["Attended"]}</td><td class="num">{r["Conducted"]}</td>'
            f'<td class="num">{fmt_pct(r["Current %"])}</td><td class="num">{r["Target %"]:g}%</td>'
            f'<td class="num" style="color:var(--gold)">{e(need)}</td><td class="num">{fmt_pct(r["Projected %"])}</td></tr>'
        )
    ths = "".join(f"<th>{h}</th>" for h in head)
    return f'<div class="iq-tablewrap"><table class="iq"><thead><tr>{ths}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def alerts_tab(a: Analysis) -> None:
    pol, t = a.policy, a.totals
    section("Attendance alerts", "What needs your attention")
    if a.overall_status in (BELOW, CRITICAL):
        alert(f"Overall attendance is {fmt_pct(t.percentage)}",
              f"That is {a.overall_status.lower()} against your {pol.overall_target:g}% target.",
              "bad" if a.overall_status == CRITICAL else "warn")
    elif a.overall_status == ABOVE:
        alert(f"Overall attendance is {fmt_pct(t.percentage)}", f"At or above your {pol.overall_target:g}% target.", "ok")
    else:
        alert("Not enough data", "There are no confirmed sessions yet.", "warn")

    for _, r in a.subjects.iterrows():
        if r["Status"] in (BELOW, CRITICAL):
            level = "bad" if r["Status"] == CRITICAL else "warn"
            prefix = "Immediate attention: " if r["Status"] == CRITICAL else ""
            alert(f"{prefix}{r['Subject']} is at {fmt_pct(r['Combined %'])}",
                  f"Below your {pol.subject_threshold:g}% subject threshold.", level)
    for _, r in a.subjects.iterrows():
        if r["Status"] == ABOVE:
            for kind, col, cond in ((THEORY, "Theory %", "Theory conducted"), (PRACTICAL, "Practical %", "Practical conducted")):
                v = r[col]
                if v is not None and not pd.isna(v) and v < pol.subject_threshold:
                    alert(f"{r['Subject']} ({kind.lower()}) is at {fmt_pct(v)}",
                          f"The combined figure is fine, but this part is below {pol.subject_threshold:g}%.", "warn")
    if not a.below_threshold and a.overall_status == ABOVE:
        alert("All clear", f"Every subject is at or above {pol.subject_threshold:g}%.", "ok")

    section("Needed to reach targets", "Lectures to attend",
            "Overall uses your overall target; each theory and practical part uses the subject threshold.")
    fc = forecast_rows(a, pol.overall_target, pol.subject_threshold)
    needed = fc[fc["State"].isin(["needed", "unreachable"])]
    if needed.empty:
        st.success("Every scope already meets its target.")
    else:
        render(_forecast_table(needed))

    section("Forecast", "Try a different target",
            "A mathematical projection of consecutive sessions you must attend. It is not a prediction of your college's schedule.")
    target = st.slider("Target attendance (%)", 1, 100, int(round(pol.overall_target)), key="forecast_target")
    render(_forecast_table(forecast_rows(a, float(target), float(target))))
    render('<div class="iq-calc">n = ceil((t × C − A) ÷ (1 − t)) &nbsp; where t = target, C = conducted, A = attended</div>')


def report_tab(a: Analysis, result: ExtractionResult) -> None:
    section("Export", "Download your report",
            "A professional PDF summary: overall and subject-wise attendance, practicals, alerts, forecast and methodology. "
            "It is generated in memory for you and not kept by the app.")
    personal = st.checkbox("Include my name and roll number in the report", value=False, key="report_personal")
    try:
        pdf = build_pdf(a, result, result.metadata, include_personal=personal)
    except Exception:  # noqa: BLE001
        st.error("The report could not be generated for this file.")
        return
    st.download_button("Download PDF report", data=pdf, file_name="attendance-iq-report.pdf",
                       mime="application/pdf", type="primary")


def data_tab(a: Analysis, result: ExtractionResult) -> None:
    v = result.validation
    section("Data check", "How the extraction was verified",
            "These are real parsing checks on your file, not an AI confidence score.")
    cls = {"verified": "ok", "review": "warn", "failed": "bad"}[v.status]
    render(f'<span class="iq-badge {cls}">{e(v.status)}</span> '
           f'<span class="iq-label">&nbsp; {v.rows_parsed} rows read · {v.rows_rejected} unreadable · '
           f"{v.passed_count}/{len(v.checks)} checks passed · {e(result.parser_name)}</span>")
    rows = []
    for c in v.checks:
        mark = ("✓", "ok") if c.passed else (("!", "warn") if c.severity_if_failed.value != "info" else ("i", "none"))
        rows.append(f'<tr><td class="subj">{e(c.label)}</td><td><span class="iq-badge {mark[1]}">{mark[0]}</span></td>'
                    f'<td>{e(c.detail)}</td></tr>')
    render('<div class="iq-tablewrap" style="margin-top:1rem"><table class="iq"><thead><tr><th>Check</th><th></th><th>Result</th></tr></thead>'
           f'<tbody>{"".join(rows)}</tbody></table></div>')
    if result.rejected:
        st.markdown("##### Lines that could not be read")
        st.dataframe(pd.DataFrame([{"Page": r.page, "Text": r.text, "Reason": r.reason} for r in result.rejected]),
                     hide_index=True)
    st.markdown("##### Extracted sessions")
    s = a.sessions
    c1, c2 = st.columns(2)
    courses = c1.multiselect("Course", sorted(s["course_raw"].unique()), key="data_course")
    codes = c2.multiselect("Attendance code", sorted(s["code"].unique()), key="data_code")
    view = s
    if courses:
        view = view[view["course_raw"].isin(courses)]
    if codes:
        view = view[view["code"].isin(codes)]
    table = pd.DataFrame({
        "Sr": view["serial"], "Course (as in PDF)": view["course_raw"], "Subject": view["subject"], "Type": view["kind"],
        "Date": view["date"].dt.date, "Start": view["start"].astype(str), "End": view["end"].astype(str),
        "Code": view["code"], "Counted": (view["conducted"] > 0).map({True: "Yes", False: "No (pending)"}),
    })
    st.dataframe(table, hide_index=True)


# ---------------------------------------------------------------- dashboard
def dashboard(result: ExtractionResult) -> None:
    nav(True)
    names = ["Overview", "Subjects", "Practicals", "Trends", "Alerts", "Report", "Settings", "Data check"]
    tabs = st.tabs(names)
    with tabs[6]:  # settings are read first so every other tab uses the current values
        policy, mapping = settings_panel(result)
    a = analyse(result.records, policy, mapping)
    with tabs[0]:
        overview(a, result)
    with tabs[1]:
        subjects_tab(a)
    with tabs[2]:
        practicals_tab(a)
    with tabs[3]:
        trends_tab(a, result)
    with tabs[4]:
        alerts_tab(a)
    with tabs[5]:
        report_tab(a, result)
    with tabs[7]:
        data_tab(a, result)
    render('<div class="iq-label" style="margin-top:3rem;text-align:center">Calculated in your session only · '
           "Nothing is stored · Use “Upload another PDF” to clear everything</div>")

    copyright_footer()


def run() -> None:
    result = st.session_state.get(EXTRACTION)

    if result is None:
        landing()
    elif _blocking_issues(result) and not st.session_state.get(ACK):
        review_gate(result)
    else:
        dashboard(result)
