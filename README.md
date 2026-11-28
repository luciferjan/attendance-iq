# Attendance IQ

Upload your college attendance PDF and get an interactive analytics dashboard: overall and
per-subject attendance, theory vs practical, monthly trends, alerts, and exactly how many lectures
you need to reach your target. Built with Python and Streamlit.

**Stateless and privacy-first.** No accounts, no database, no files, no cookies, no browser storage.
Every upload is an independent, in-memory calculation. All numbers come from deterministic Python
arithmetic. No AI model is used on your data. See [PRIVACY.md](PRIVACY.md) for the honest limits.

## Features

- **PDF to dashboard:** upload, extract, validate, calculate, visualise.
- **Accurate maths:** `attendance % = attended / conducted x 100`; overall uses session totals (never an
  average of subjects); a subject with no confirmed sessions shows "Insufficient data", not 0%.
- **Configurable policy:** choose how each code (P, A, AG, L, NU, or any code in the report's legend) is counted;
  set the subject threshold (default 70%), overall target (default 75%) and the "Critical" gap.
- **Theory/practical detection** with truncation-aware grouping (`Statis ... Prac` joins `Statistical ...`),
  and an editable classification table for corrections.
- **Forecast:** `n = ceil((t x C - A) / (1 - t))` with exact fractions, for overall and each theory/practical part.
  A mathematical projection, not a timetable prediction.
- **Charts (Plotly):** monthly trend, subject comparison, theory vs practical, present/absent split,
  weekday pattern, running overall attendance.
- **PDF report** generated in memory (reportlab) and handed straight to the browser.
- **Honest extraction:** real parsing checks (header, row coverage, serial continuity, codes, dates,
  duplicates, overlaps), a review gate when rows are missing, and nothing is silently dropped.
- **Errors handled:** not a PDF, corrupt, password-protected, empty, scanned (no selectable text),
  too large, unsupported layout.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
streamlit run app.py
pytest                              # run the tests
```

Optional regression test against your own report (never commit it):

```bash
ATTENDANCE_IQ_SAMPLE_PDF=/path/to/report.pdf pytest tests/test_real_pdf.py
```

## Deploy

Step-by-step GitHub and Streamlit Community Cloud instructions: [DEPLOYMENT.md](DEPLOYMENT.md).

## Project layout

```
app.py                         Streamlit entry point
attendance_iq/
  config.py                    limits, palette, font switch
  parsing/                     pdf_reader (bytes -> text), sap_parser, validation, extractor, errors
  domain/                      models, policy (status treatments), subjects (normaliser)
  engine/                      calculations, forecast
  report/pdf_report.py         in-memory PDF export
  ui/                          styles (design system), components, charts, views
tests/                         unit, parser, engine, report and app smoke tests (synthetic data only)
.streamlit/config.toml         theme, upload limit, telemetry off, no browser stack traces
```

## Supporting another college's PDF layout

1. Create `attendance_iq/parsing/<name>_parser.py` with a class extending `BaseParser`:
   `can_parse(pages) -> 0..1` scores how well the layout fits, `parse(pages) -> ParsedReport` returns records.
2. Add an instance to `PARSERS` in `attendance_iq/parsing/extractor.py`.
3. Add synthetic-text tests like those in `tests/test_sap_parser.py`.

The extractor picks the best-scoring parser automatically; validation, calculations and UI are shared.

## Known limitations

- Reads text-based PDFs only. Scanned PDFs are detected and rejected with a clear message (OCR is a future extension).
- The built-in parser targets the SAP-style "Attendance Report" (Sr, Course Name, Date, Start Time, End Time, Attendance).
  Other layouts need a parser as described above.
- Theory/practical detection is heuristic (suffixes such as Practical, Prac, Lab, (P)); use the Settings table to correct it.
- AG and L treatment varies by college; defaults count both as attended, so check your college's rules.

## License

MIT, see [LICENSE](LICENSE).
