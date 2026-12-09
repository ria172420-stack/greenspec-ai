# GreenSpec AI — CS Handover

## What is implemented in this build

- Streamlit application with a redesigned multi-page interface.
- Product assessment form with application, market, process and design-priority inputs.
- Material catalogue and searchable material explorer.
- Provisional scoring engine matching the DSE handoff exactly.
- Input validation, score-pending handling and approved-rating evidence gate.
- Raw research values displayed separately from rating inputs.
- Google Gemini API integration using the official `google-genai` SDK / GenerateContent API, configurable model ID, sidebar connection test and local rule-based fallback.
- Jurisdiction-based regulatory relevance screening for UAE, Dubai, EU and international references.
- Interactive score/indicator charts and material comparison.
- PDF report generation, JSON assessment export, and CSV exports for materials/research/regulatory data.
- Optional session-only user feedback form to help the Applied Psychology stream collect usability feedback without collecting names or emails.
- Git ignore rules for API secrets and local environments.
- Unit tests for scoring, database integrity, pending values, input validation and offline recommendations.

## Evidence integrated

- Three concrete variants and their raw carbon / energy references came from the Data Science handoff.
- The three original synthetic rating triples are removed from the live catalogue. All indices remain pending until approved rating evidence is provided.
- Twelve other material entries are a draft catalogue only; their raw environmental data and ratings are blank and pending research.
- The regulatory register includes source-linked references from UAE Legislation, Dubai Municipality, EUR-Lex / European Commission, ISO and the International EPD System.

## Work still requiring branch sign-off

| Branch | Sign-off / contribution still needed |
|---|---|
| Data Science | Approve final indicator definitions, score thresholds/rubrics, recyclability definition and weights; provide ratings only after documented validation; complete comparable measurements. |
| Civil Engineering | Validate the final material list, applications, technical suitability, performance trade-offs and local construction requirements. |
| BBA | Review legal scope/applicability, add relevant local/project requirements, and approve the regulatory summaries before external use. |
| Applied Psychology | Evaluate usability with target users, analyse the optional session feedback export and provide improvements to the interface and explanations. |
| Entire group | Confirm whether the 15-item starter catalogue is the final agreed scope; run and document at least 10 real product/material test cases. |

## Not completed by this package

- Public hosting / deployed URL: this requires a GitHub repository under the team's control and a Streamlit Community Cloud deployment. Steps are in `DEPLOYMENT_GUIDE.md`.
- Live Gemini API calls: requires a Google AI Studio Gemini API key and an eligible project. The default model is `gemini-4-hydrogen`; free-tier access and rate limits are controlled by Google. Without a usable key, the app uses transparent rule-based prompts.
- Formal regulatory sign-off, engineering approval, full material database validation and the final 10-product test report.

The application is a locally runnable, deployment-ready prototype. Do not describe the demo ratings or draft catalogue as validated research.


## Performance / UX adjustment
- The product assessment now renders its scorecard, charts, regulatory guidance and exports before making any live Gemini request. Gemini is invoked only through a separate **Generate Gemini recommendations** button. The GenerateContent API call has a 45-second request budget and falls back to local guidance if it fails or times out.
