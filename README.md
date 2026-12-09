# GreenSpec AI — Numerical screening update (v2)

GreenSpec AI is the existing Streamlit sustainability decision-support prototype. The new four-indicator screening index is always calculated locally for the 15 catalogue entries and for custom materials with a selected comparable analog. Gemini is optional and runs only when requested. This is not a certified LCA, product EPD, measured footprint or compliance determination.

## What changed

- The prior three-rating evidence gate returned no score because the original catalogue had zero fully approved rating sets. The approved-rating helper remains for legacy research checks, but the live application uses `greenspec_scoring.py`.
- Carbon and energy are calculated from historical source values or clearly identified analogs. Existing raw research CSV files are unchanged; no synthetic ratings were inserted.
- Recyclability and water use are **ordinal proxy scores**, not measured recycling rates or litres. All four indicator scores are equally weighted. No random numbers or AI-generated scores.
- The dashboard, comparison page, PDF/JSON exports and Gemini prompts use the same numerical engine. Product-specific raw values are never fabricated.
- For an unlisted material, enter its name and select the closest known reference analog. The app labels this as an analog estimate. If there is no reasonable analog, the estimate is not scientifically meaningful: do not select a random material. Catalogue rows added later must have a recognized family or an explicit mapping in `greenspec_scoring.py`.
- Optional water and recovery route selectors allow design assumptions to be changed. All inputs and dataset revisions invalidate outdated assessments/recommendations. A changed product name, target market or priority alone does not justify changing environmental factors; the assessment and recommendations update, while identical material/route assumptions produce identical scores.
- Gemini model `gemini-4-hydrogen` remains supported in Google's model catalogue (checked 2026-12-09). The SDK requirement is updated to `google-genai>=2.34,<4`, consistent with Google's current guidance. The app retains one GenerateContent request, LOW reasoning for Hydrogen, 1,600 output tokens, 45-second request budget, no automatic retries, sanitized errors and manual retry. Actual account access, server latency and quota are not guaranteed.

## Windows / VS Code setup

1. Extract this ZIP. Open the inner project folder (the one containing `app.py`) in VS Code using File → Open Folder.
2. Open Terminal → New Terminal (PowerShell). Run:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m streamlit run app.py
```

If PowerShell blocks activation, you can avoid activation: use `.venv\Scripts\python.exe` instead of `python` for the install, test and launch commands. Open the local URL printed by Streamlit.

For local Gemini only, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and privately set your existing `GEMINI_API_KEY`. Keep `GEMINI_MODEL = "gemini-4-hydrogen"` unless Google rejects that model for your account. Do not commit your secrets. Without a key all numerical assessments still work.

## Deployment

See DEPLOYMENT_GUIDE.md. Keep the existing repository, deployment branch, app entry point and Secrets. Upload the contents of the inner project folder, not the ZIP or the parent folder. Essential files: `app.py`, `greenspec_scoring.py` (new), `greenspec_assessment.py`, `greenspec_ai.py`, `greenspec_core.py`, `requirements.txt`. Keep the existing CSV files (included unchanged), `.streamlit/config.toml`, and upload the updated documentation too; the Method & data page downloads SOURCES_AND_DATA_NOTES.md.

## Testing

See TEST_RESULTS.txt for the executed test log. Offline tests cover all 15 rows, PFA vs GGBS vs steel, custom analog, assumption changes, formula, PDF generation, stale-state invalidation and mocked Gemini error/timeout/retry. Streamlit and Google Gen AI SDK were not installed in the testing environment; no live browser or authenticated API test was performed. Complete the deployment smoke checks before submitting.

## Data methodology and sources

See SOURCES_AND_DATA_NOTES.md for the screening formula, reference factors, proxy rubric and scientific limitations. The weights and normalization anchors are project design choices pending academic review, not standard thresholds.
