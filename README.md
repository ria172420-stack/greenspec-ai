# GreenSpec AI — Sustainable Design Studio

A Streamlit decision-support prototype for exploring construction-material options, reviewing sustainability evidence, screening potentially relevant regulatory frameworks, and generating a preliminary assessment report.

## What's in this build

- **Interactive Streamlit workspace** with Overview, Product Assessment, Material Explorer, Regulatory Guide, and Method & Data pages.
- **15-entry construction-material starter catalogue** across concrete, masonry, metals, timber, and glass.
- **Data Science scoring integration** using the supplied equal-weight rule: average the carbon, recyclability, and energy ratings (each 1–10), then multiply by 10 and round to one decimal.
- **Missing-data handling**: incomplete ratings show `Score pending`; invalid non-numeric or out-of-range ratings are rejected.
- **Separate raw research log**: historical UK cradle-to-gate values for the three concrete pilot variants are shown as reference data; synthetic demo ratings are excluded.
- **AI suggestions**: optional Google Gemini API integration using the official `google-genai` Python SDK and GenerateContent API. Without a key, the app uses clearly labelled local rule-based prompts and makes no API request.
- **Responsive assessment flow**: product scores, charts, regulatory screening and reports appear first using local processing. Live Gemini recommendations run only when the user clicks a separate button and the API call has a 45-second request budget; local guidance remains available if Gemini is slow or unavailable.
- **Regulatory relevance guide** for UAE, Dubai, EU and international LCA/EPD standards, with source links and applicability caveats.
- **PDF and JSON exports**, materials catalogue export, research log export, regulatory reference export, and a small optional session-only usability feedback form.
- **Unit tests** for scoring, data completeness, material catalogue and fallback suggestions.

## Run in VS Code (Windows PowerShell)

1. Install Python 3.11 or later and the Python extension for VS Code.
2. Extract this ZIP.
3. In VS Code, open the extracted `greenspec-ai-final` folder using **File → Open Folder**.
4. Open **Terminal → New Terminal**.
5. Create a virtual environment:

   ```powershell
   py -m venv .venv
   ```

6. Activate it:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, run this in the same terminal, then activate again:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .venv\Scripts\Activate.ps1
   ```

7. Install dependencies:

   ```powershell
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```

8. Start the app:

   ```powershell
   python -m streamlit run app.py
   ```

9. Open the local address Streamlit prints (normally `http://localhost:8501`). Stop the app with `Ctrl+C`.

If `py` is not recognised, use `python` instead. If `python` is not recognised, install Python from python.org and enable **Add Python to PATH**, then restart VS Code.

## Enable live Gemini suggestions (optional)

The application works without a Gemini API key. In that mode it produces local rule-based design prompts and labels them accordingly; it does not claim these are live AI-generated results.

### 1. Create a Gemini API key

1. Open [Google AI Studio API keys](https://aistudio.google.com/apikey).
2. Sign in with your Google account and create or select a project.
3. Create an API key and copy it privately. Do not share it in the group chat or commit it to GitHub.
4. Check the [Gemini API pricing and free-tier page](https://ai.google.dev/gemini-api/docs/pricing) and your project's access / rate limits. Google's current pricing lists standard-tier Gemini 4 Hydrogen input and output tokens as free, but free-tier access is subject to project eligibility and rate limits.

### 2. Add the key to the local app

1. In the project folder, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`.
2. Open `.streamlit/secrets.toml` and replace the placeholder:

   ```toml
   GEMINI_API_KEY = "your-real-gemini-api-key"
   GEMINI_MODEL = "gemini-4-hydrogen"
   ```

3. Save the file and restart Streamlit. The application defaults to `gemini-4-hydrogen`. You may override the model by changing `GEMINI_MODEL` to another model enabled for your project.
4. When the key is detected, the sidebar displays **API key configured · not proof of connection** and provides a **Test Gemini connection** button.
5. On the Product Assessment page, keep **Use live Gemini AI when an API key is configured** enabled to request live suggestions. If the API call fails, the app displays clearly labelled local rule-based guidance instead.

Alternatively, set the `GEMINI_API_KEY` and optional `GEMINI_MODEL` environment variables before starting Streamlit.

### 3. Important free-tier and privacy notes

- A Gemini API key does not guarantee free-tier access for every Google account or project. Eligibility, available models and rate limits are controlled by Google. If AI Studio shows that the project is not eligible for free-tier API access, the live feature will not work without the access tier Google requires.
- Google states that content submitted under the unpaid/free tier may be used to improve its products. Do not enter personal, confidential, commercially sensitive or restricted project information into the live AI prompt. Use generic product descriptions or turn off live AI for sensitive inputs.
- Do not enable paid billing or add prepayment unless you deliberately choose to do so. The app's local rule-based guidance remains available without any API key or API charges.
- Never upload `.streamlit/secrets.toml`, an `.env` file or the API key to GitHub. The `.gitignore` excludes these items.

Official references: [Gemini API quickstart](https://ai.google.dev/gemini-api/docs/quickstart?lang=python), [models](https://ai.google.dev/gemini-api/docs/models), [pricing](https://ai.google.dev/gemini-api/docs/pricing).

## Materials and data rules

### Active file: `materials.csv`

- Contains 15 catalogue entries.
- Three concrete variants contain historical published references, marked `published_reference_team_review_pending`.
- The remaining 12 catalogue entries are `research_pending`.
- All 15 active rating triples are blank. The original synthetic values have been removed; the index stays pending until approved inputs exist.

### Research file: `materials_research.csv`

- Keeps raw environmental measurements separate from the scoring ratings.
- The three concrete rows reproduce the data received in the DSE handoff: 0.159 / 0.132 / 0.101 kg CO₂ per kg and 1.11 / 0.97 / 0.88 MJ per kg.
- Those are historical UK references from 2011 with a cradle-to-gate boundary. Water, waste and recyclability research fields remain blank.
- The figures are not assumed to represent UAE supply chains or all concrete mixes, and they are not used to calculate ratings without an approved rubric.
- The remaining 12 catalogue rows are research placeholders; they have no invented numerical values.

### Before calling anything final / verified

- Agree the final material list and whether the team wants to retain the 15 starter entries.
- Have Civil Engineering validate intended use, strength, durability, fire, moisture and local-code requirements for relevant materials.
- Have Data Science approve the score thresholds/rubric, equal weights, recyclability definition and data quality rules.
- Collect comparable, current, product-specific EPDs or LCA data. Record declared unit, geography, reference year, life-cycle modules/boundary, product specification, programme/PCR and verification.
- Add water, waste and end-of-life evidence only when sourced on a comparable basis.
- Supply approved ratings only after branch review. Set `data_status=verified` only with documented validation and fill every required `rating_*` provenance field (see below). Do not infer ratings from the raw carbon/energy values.

## Scoring method

\[
\text{Material Index}=\frac{C+R+E}{3}\times10
\]

`C` = carbon rating, `R` = recyclability rating, and `E` = energy rating. Each rating must be between 1 and 10. This exactly implements the provisional DSE handoff. The result is a software index for early comparison, **not an ISO LCA score, carbon footprint, EPD, certification or compliance result**.

## Regulatory guide

`regulations.csv` contains a source-linked starter register for UAE Federal Decree-Law 11/2024, Cabinet Resolution 67/2024, Dubai Al Sa'fat, EU Regulation 2024/3110, ISO 14040, ISO 14044, ISO 14025:2026 and EN 15804-aligned EPD International PCR 2019:14 v2.0.1.

The app performs a **relevance screen**, not a legal determination. The applicability of a law or product rule depends on the entity, jurisdiction, product family, intended use, cited harmonised specification, local requirements, and current implementing measures. Legal review is required before any compliance claim.

## Deploy and team handoff

- `DEPLOYMENT_GUIDE.md` explains how to publish the app through GitHub and Streamlit Community Cloud. A public deployment has not been created because that requires the team's GitHub / Streamlit account access.
- `CS_HANDOVER.md` lists implemented CS features and remaining branch sign-offs.
- `product_testing_template.csv` contains 10 rows for the required real-product validation; the project team must complete these tests and reviewer sign-off. The assessment page also includes an optional feedback form for user-experience evaluation.

## Test the code

From the project root after installing requirements:

```powershell
python -m unittest discover -s tests -v
```

Or install pytest separately and run `pytest`.

## Current limitations (intentional and transparent)

- The final 15-material list has not yet been confirmed by the full project group. This build includes a practical **starter list**, not a claim of group approval.
- Only three variants have historical raw data from the handoff; none has a complete approved rating set.
- Twelve material entries are catalogue placeholders with scores and raw measurements pending. They are not presented as research-complete.
- The app is initially scoped to construction/building materials because the available pilot data are concrete variants. Additional product categories should be added only after the project group confirms scope and supplies relevant sources.
- Live Gemini functionality requires a Google AI Studio Gemini API key and eligible project access. The default model is `gemini-4-hydrogen`; without a key or free-tier access, rule-based prompts keep the app usable.
- This update has not been deployed or browser-tested here. The existing Streamlit deployment can be updated using the deployment guide.

## Gemini repair (9 December 2026)

This update preserves the existing app and uses the official Gemini Developer API `models.generate_content` through the async Google Gen AI SDK client. The Hydrogen model is stable and supports both GenerateContent and Interactions; the original code used its default high reasoning level. This build explicitly selects LOW for Hydrogen, caps output at 1,600 tokens, uses a 45-second cancellation budget (30 seconds for connection testing), and disables SDK automatic retries. Other explicitly configured models use their own default reasoning setting. Timeouts do not guarantee cancellation on Google's servers or zero billing. Model access and actual response time depend on your Google project and network.

Input widgets update independently of the Analyse button; a changed, committed field clears the old assessment and exports. Analyse recomputes local results; Generate Gemini recommendations requests text only for the current snapshot. Successful output is kept separately from the local guidance, and failures retain local guidance with a retry button. Session status represents the latest attempted request, not a continuous service health guarantee. No real secrets are bundled.

**Update your existing repository and existing Streamlit URL:** follow DEPLOYMENT_GUIDE.md. Do not create a new app. Existing model/key secrets can stay as they are.

**Testing:** `python -m unittest discover -s tests -v`. The automated results in TEST_RESULTS.txt are offline tests with simulated API responses, not live validation. In this repair environment Streamlit and google-genai were not installed and dependency installation was blocked by DNS/network access. Full browser/SDK and authenticated testing must be performed after deployment. See DEPLOYMENT_GUIDE.md for the exact acceptance checks.

Google documentation: https://aistudio.google.com/docs/whats-new-gemini-4-hydrogen and https://googleapis.github.io/python-genai/.

## Evidence-first assessment update

The initial assessment runs locally, regardless of Gemini availability. All existing synthetic rating triples were removed from the active CSV. Historical references are displayed with their original units, source, geography, year, boundary and review status. No verified rating set was supplied in the ZIP, so all 15 indices currently show Score pending.

To enable a real index after Data Science and Civil Engineering review, populate `carbon_score`, `recyclability_score`, `energy_score` with approved 1–10 higher-is-better ratings and set `data_status=verified`. Supply all seven metadata fields: `rating_source` (document/link and version), `rating_method` (documented normalization thresholds, recyclability rubric, weighting and indicator definitions), `rating_reviewed_by`, `rating_review_date`, `rating_geography`, `rating_reference_year`, and `rating_boundary` (including declared unit and scope). The code enforces presence and approval status, not scientific validity of the underlying evidence. Partial approved ratings may be displayed but cannot produce an index. Never mark synthetic or estimated ratings verified. Update the research log and active catalogue consistently; the raw data review status is separate.

The application fingerprints product inputs and the current material/research/regulation CSV contents. A change to either invalidates the old assessment and Gemini response. Gemini receives null for unavailable ratings and cannot write into the local assessment. The report and downloads follow the same rules. No API or Secrets change is required for this update.
