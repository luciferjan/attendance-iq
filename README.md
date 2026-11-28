# Attendance IQ

<p align="center">
  <strong>Understand your attendance. Plan your next move.</strong>
</p>

<p align="center">
  A privacy-first college attendance analyzer built with Python and Streamlit.
</p>

<p align="center">
  <a href="https://attendance-iq-k5dz27kp2aeadeskww73hz.streamlit.app">
    <img src="https://img.shields.io/badge/LAUNCH%20APP-Open%20Attendance%20IQ-E3BD55?style=for-the-badge" alt="Launch Attendance IQ">
  </a>
</p>

---

## Overview

Attendance IQ transforms your college attendance PDF into an interactive analytics dashboard.

Upload your attendance report to understand your overall attendance, compare individual subjects, track monthly trends, identify attendance risks, and calculate exactly how many lectures you need to attend to reach your target.

No manual calculations. No complicated spreadsheets. Just a clearer picture of your attendance.

## Features

- **Overall Attendance:** Get your overall attendance percentage using actual attended and conducted session totals.
- **Subject-wise Analytics:** View attendance percentages and status for individual subjects.
- **Theory vs Practical:** Analyse theory and practical attendance separately.
- **Monthly Trends:** Track how your attendance changes over time.
- **Interactive Visualisations:** Explore attendance patterns through interactive charts.
- **Attendance Alerts:** Identify subjects that fall below your selected attendance threshold.
- **Smart Forecasting:** Calculate the number of consecutive lectures required to reach your desired attendance target.
- **Custom Attendance Policy:** Configure attendance codes and thresholds according to your college's rules.
- **PDF Export:** Generate a downloadable attendance analytics report.

## Privacy First

Your attendance data should remain yours.

Attendance IQ is designed around privacy:

- No user accounts or registration.
- No application database.
- No permanent storage of uploaded attendance reports.
- No AI model or external AI API processing your attendance data.
- Calculations are performed using deterministic Python logic.
- Uploaded files are processed in memory.

**Important:** These are application-level design choices, not a guarantee that the hosting platform or your browser processes no technical data. Read [PRIVACY.md](PRIVACY.md) for details and limitations.

## How It Works

1. **Upload:** Select your college attendance PDF.
2. **Extract:** The application reads and validates the attendance records.
3. **Analyse:** Attendance percentages, subject statistics and trends are calculated.
4. **Explore:** View your results through the interactive dashboard.
5. **Forecast:** Find out how many lectures you need to attend to reach your target.
6. **Export:** Download your attendance report as a PDF.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Streamlit | Web application and dashboard |
| Pandas | Data processing |
| PDFPlumber | PDF text extraction |
| Plotly | Interactive charts |
| ReportLab | PDF report generation |
| Pytest | Automated testing |

## Run Locally

Want to run Attendance IQ on your own machine?

**1. Clone the repository**

```bash
git clone https://github.com/luciferjan/attendance-iq.git
cd attendance-iq
```

**2. Create and activate a virtual environment**

```bash
python -m venv .venv
source .venv/bin/activate
```

For Windows:

```bash
.venv\Scripts\activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Launch the application**

```bash
streamlit run app.py
```

The application will open in your browser.

**5. Run tests (optional)**

```bash
pip install -r requirements-dev.txt
pytest -q
```

## Project Structure

```text
attendance-iq/
│
├── attendance_iq/
│   ├── domain/       # Data models and attendance rules
│   ├── engine/       # Calculations and forecasting
│   ├── parsing/      # PDF extraction and validation
│   ├── report/       # PDF report generation
│   └── ui/           # Dashboard, charts and styling
│
├── tests/            # Automated tests
├── .streamlit/       # Streamlit configuration
├── app.py            # Application entry point
├── requirements.txt  # Application dependencies
├── README.md
├── PRIVACY.md
├── DEPLOYMENT.md
└── LICENSE
```

## Limitations

- Currently supports text-based PDFs, not scanned image-only PDFs.
- The built-in parser is designed for SAP-style college attendance reports.
- Other college PDF formats may require additional parser support.
- Theory and practical classification is automatic but can be manually corrected.
- Attendance-code interpretation may vary between colleges, so review your policy settings before relying on the results.

## Future Scope

Potential improvements include OCR support for scanned PDFs, additional college report formats, and more advanced attendance insights.

## License

This project is licensed under the [MIT License](LICENSE).

---

<p align="center">
  <strong>Attendance IQ</strong>
  <br>
  Built to make attendance tracking simpler, clearer and smarter.
</p>
