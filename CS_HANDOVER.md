# CSE handover — screening v2

See README.md for full setup, SOURCES_AND_DATA_NOTES.md for data and methodology, DEPLOYMENT_GUIDE.md for deployment and TEST_RESULTS.txt for executed tests.

The application uses greenspec_scoring.py for four-indicator local screening, greenspec_assessment.py for assessment and PDF, greenspec_ai.py for isolated recommendation requests, and app.py for the existing UI. The previous approved-only helpers remain in greenspec_core.py for legacy research checks; the live score uses the new four-indicator method. No scientific validation or live Gemini verification is claimed. Review the new normalization and ordinal rubric with Data Science and Civil Engineering before relying on the values.
