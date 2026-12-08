# Deploy GreenSpec AI with Streamlit Community Cloud

This app is prepared for deployment, but no public URL has been created because that requires access to the project team's GitHub and Streamlit accounts.

## 1. Prepare the repository

1. Create a new GitHub repository for GreenSpec AI.
2. Extract this project ZIP and upload the contents of the `greenspec-ai-final` folder to the repository root.
3. Confirm `app.py`, `greenspec_core.py`, all three CSV files, `.streamlit/config.toml` and `requirements.txt` are in the repository.
4. Do **not** upload `.streamlit/secrets.toml`, `.env`, `.venv` or any API key. The `.gitignore` file excludes these items.
5. Commit and push the files to the repository's default branch.

## 2. Create the Streamlit app

1. Open [Streamlit Community Cloud](https://share.streamlit.io/) and sign in with GitHub.
2. Choose **Create app** and select the GreenSpec repository, its default branch and `app.py` as the entrypoint.
3. In Advanced settings, select a supported Python version (3.11 or 3.12 are suitable for this project).
4. Deploy. Streamlit Community Cloud installs dependencies from `requirements.txt`.
5. When deployment completes, copy the generated `streamlit.app` URL and test it in a private/incognito browser window.

## 3. Add Gemini API access (optional)

1. Create a Gemini API key in [Google AI Studio](https://aistudio.google.com/apikey).
2. In Streamlit Community Cloud, open the app's **Settings → Secrets** area.
3. Add the following TOML secrets (replace the placeholder with the real key):

   ```toml
   GEMINI_API_KEY = "your-real-gemini-api-key"
   GEMINI_MODEL = "gemini-4-hydrogen"
   ```

4. Save the secrets and reboot the app. The sidebar should show **Gemini API · Configured**. Use **Test Gemini connection** to check the key and model.
5. If no Gemini key is configured or a live API request fails, the app falls back to labelled local rule-based suggestions.

Check Google's [current pricing, free-tier eligibility and rate limits](https://ai.google.dev/gemini-api/docs/pricing). Free-tier access is not guaranteed for every project. Google states that data submitted under the unpaid tier may be used to improve its products, so do not submit confidential or personal information through the AI feature.

Never put the key in source code, GitHub, the README, or a group chat. Streamlit secrets are the preferred deployment configuration.

## 4. Post-deployment checks

- Open all five app pages.
- Run the three demo concrete variants and verify the expected values 50.0, 70.0 and 83.3.
- Confirm a material with missing ratings shows Score pending.
- Check material filters and comparisons.
- Open UAE, Dubai, EU and International regulatory references and click the source links.
- Download and open a PDF report, JSON assessment and all CSV exports.
- If Gemini is configured, use Test Gemini connection and run one sample assessment; confirm the response is labelled Gemini API. Otherwise, confirm the rule-based fallback is labelled honestly.

Official deployment instructions: [Streamlit Community Cloud — Deploy your app](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).


## Assessment performance behaviour
The assessment results render immediately using local calculations and rule-based guidance. Live Gemini is a separate optional action under Improvement ideas. This avoids blocking the initial assessment while the remote API responds. Gemini requests time out after approximately 25 seconds and leave local guidance available.
