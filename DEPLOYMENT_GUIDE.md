# Update your existing GreenSpec AI deployment (GitHub website)

Do NOT create a new repository or Streamlit application. Keep your existing repository, branch, entrypoint and URL. The UI theme is retained. The active material data and scoring code are updated.

1. Extract the ZIP. Open the `greenspec-ai-final` folder.
2. Open your existing repository on GitHub, and select the branch that Streamlit is deploying (usually `main`). Navigate to the folder containing the existing `app.py`.
3. Choose **Add file → Upload files**. Upload these files together (not the ZIP or enclosing folder): `app.py`, `greenspec_ai.py`, `greenspec_assessment.py`, `greenspec_core.py`, `materials.csv`, `materials_research.csv`, `requirements.txt`, `README.md`, `DEPLOYMENT_GUIDE.md`, `CS_HANDOVER.md`, `SOURCES_AND_DATA_NOTES.md`, `TEST_RESULTS.txt`. Commit to the deployment branch. For the updated tests, navigate to the existing `tests` folder and upload both `test_core.py` and `test_gemini.py` there. The other original files can stay unchanged.
4. Open your existing app on https://share.streamlit.io/. Wait for the deployment's own build to finish; review logs privately if it fails. If needed, use the existing app menu to reboot. Do not delete/re-create the app.
5. Your existing Secrets should stay unchanged. The supported default is still `gemini-4-hydrogen`. In the app's Settings → Secrets, verify that `GEMINI_API_KEY` is present and that `GEMINI_MODEL` is either omitted or set to `gemini-4-hydrogen`. Never copy your real key into GitHub or chat. If you intentionally choose a different model, verify project access first. The app does not switch models or enable billing automatically.
6. Open the same public URL. In the sidebar click **Test Gemini connection**. A successful text reply changes the session status to Connection successfully tested. A configured key alone is not a successful test.
7. Go to Assess a product, enter wall / Concrete — 25% PFA RC40 / UAE — Dubai / Building structure / Batching / lower embodied carbon + improve recyclability. Click Analyse this design, then Generate Gemini recommendations. Check for the Live recommendations label, relevant output, and Score pending, 0.132 kg CO₂/kg and 0.97 MJ/kg labelled historical reference data (UK, 2011, cradle-to-gate, team review pending). No 70/100 or synthetic indicator should appear.
8. Change the material to 50% GGBS RC40. The old assessment should disappear. Analyse and generate again. Repeat with a steel frame, welding. Verify the report belongs to the current inputs. Check that the PDF and JSON downloads, Material explorer, Regulatory guide and Method & data pages still work.
9. If the sidebar reports quota, authentication, model unavailable or timeout, follow the displayed diagnostic. Retry deliberately; there is no automatic retry storm. Do not test invalid keys on the production deployment: use local setup or a separate test environment.

## Local setup
See README.md for Windows PowerShell instructions, including installing dependencies and local private secrets. Run `python -m unittest discover -s tests -v` from the extracted project root.

## Rollback
If necessary, restore the previous working commit's files on GitHub or revert the update commit. The original Streamlit app and Secrets do not need to be deleted.

## Official references (checked 9 Dec 2026)
- https://aistudio.google.com/docs/models/gemini-4-hydrogen
- https://aistudio.google.com/docs/whats-new-gemini-4-hydrogen
- https://googleapis.github.io/python-genai/
- https://docs.streamlit.io/deploy/streamlit-community-cloud
