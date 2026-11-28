# Privacy and data handling

Attendance IQ is built so that it has **nothing to store**, and this page explains exactly what that
does and does not mean.

## What the application does

- Reads the uploaded PDF from memory (`bytes` / `BytesIO`). It is never written to disk by this code.
- Keeps extracted records and results only in Streamlit's per-browser-session state, in server memory.
  Each visitor's session is isolated; there is no shared global holding user data.
- Clears everything when you press **Upload another PDF**, and starts empty again after a page refresh.
  The uploader is also reset after processing so the file is not kept by the upload widget.
- Generates the PDF report in memory and hands it to your browser; it is not kept.
- Uses no database, accounts, authentication, cookies set by the app, `localStorage`, `sessionStorage`,
  IndexedDB or cloud storage.
- Never sends your document or its contents to any AI or third-party API. All calculations are plain Python.
- Writes no names, roll numbers or attendance data to application logs. Errors shown to you never include file content.
  A test (`tests/test_privacy_guards.py`) fails if logging, temp files, `open()`, `print()` or shared caches
  are introduced into the package.
- Turns off Streamlit's usage telemetry and browser stack traces in `.streamlit/config.toml`.

## What the application cannot promise

- **Transport and hosting.** Your file is sent over HTTPS to whichever server runs the app. Hosting providers
  (for example Streamlit Community Cloud) operate their own network, platform logs, monitoring and memory management.
  This project does not control them and cannot guarantee that anything is erased immediately, or what the
  provider records at infrastructure level. Read your hosting provider's privacy terms.
- **Process memory.** Python and the operating system may keep freed memory around for a while before it is reused.
  "Cleared" means the app drops its references, not that bytes are cryptographically wiped.
- **Fonts.** The interface loads Playfair Display, Inter and JetBrains Mono from Google Fonts, so your browser
  contacts Google when the page loads. Set `USE_GOOGLE_FONTS = False` in `attendance_iq/config.py` to use system fonts.
- **Your own device.** The downloaded PDF report is yours; anything you do with it afterwards is outside the app.

## If you need stronger guarantees

Run Attendance IQ on your own machine (`streamlit run app.py`, see the README). Then the file never leaves your computer.

## For people who deploy it

- Do not add analytics, error-monitoring SDKs or request logging that records bodies or file names.
- Keep `client.showErrorDetails = "none"` so stack traces never reach the browser.
- Do not commit real attendance PDFs to the repository (`*.pdf` is git-ignored).
