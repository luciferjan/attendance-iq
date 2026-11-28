# Put Attendance IQ on GitHub and Streamlit Community Cloud

You need a free GitHub account and a free Streamlit Community Cloud account (sign in with GitHub).
Menu labels on these sites change occasionally; the steps below describe the usual flow.

## 1. Check it works locally

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest                                # all tests should pass
streamlit run app.py                  # opens http://localhost:8501
```

Upload your attendance PDF and click through every tab.

## 2. Make sure no personal data is in the folder

- Delete any real attendance PDFs from the project folder (`*.pdf` is already git-ignored, but do not rely on that).
- Check `git status` before every commit.

## 3. Create the GitHub repository

1. On github.com click **New repository**. Name it `attendance-iq`. Choose **Public** (the simplest option for
   free Streamlit hosting and good for a portfolio). Do **not** tick "Add a README" (you already have one).
2. In the project folder run:

```bash
git init
git add .
git status                            # confirm no PDFs or .venv are listed
git commit -m "Attendance IQ: initial release"
git branch -M main
git remote add origin https://github.com/<your-username>/attendance-iq.git
git push -u origin main
```

3. Open the repository's **Actions** tab: the `tests` workflow should run and pass.

## 4. Deploy on Streamlit Community Cloud

1. Go to https://share.streamlit.io and sign in with GitHub (authorise access to your repositories when asked).
2. Click **Create app** (or **New app**) and choose to deploy from an existing GitHub repo.
3. Fill in:
   - **Repository:** `<your-username>/attendance-iq`
   - **Branch:** `main`
   - **Main file path:** `app.py`
   - **App URL:** pick a custom subdomain, for example `attendance-iq`.
4. Open **Advanced settings** and select **Python 3.12** (what this project is tested on). There are no secrets to add.
5. Click **Deploy**. The first build installs `requirements.txt` and takes a few minutes. Your app is then live at
   `https://<subdomain>.streamlit.app`.

## 5. Updating the app

Commit and push to `main`; Streamlit Community Cloud redeploys automatically.

```bash
git add .
git commit -m "Describe your change"
git push
```

## 6. After deploying

- Test with your own PDF on the live URL, then refresh the page and confirm you are back on the upload screen.
- Free apps go to sleep after a period of inactivity and wake when someone visits; the first load may be slow.
- Add the live URL to your repository's description and README.
- Read [PRIVACY.md](PRIVACY.md): hosting-provider infrastructure is outside this project's control, and the
  app's wording ("nothing is saved by the app") must not be stretched into claims about the provider.

## Troubleshooting

| Problem | Fix |
|---|---|
| Build fails on a package | Check the versions in `requirements.txt` and the Python version in Advanced settings. |
| "Layout not recognised" | The PDF is not the SAP-style report; see "Supporting another college's PDF layout" in the README. |
| Upload rejected as too large | Limit is 10 MB (`.streamlit/config.toml` and `attendance_iq/config.py`). |
| Fonts look plain | Google Fonts blocked or `USE_GOOGLE_FONTS = False`; the app falls back to system fonts. |
