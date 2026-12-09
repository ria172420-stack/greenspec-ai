# GreenSpec AI — Sources and Data Notes

**Research snapshot:** 8 December 2026  
**Initial app scope:** construction and building materials  
**Evidence status:** starter catalogue; only three historical raw-reference rows; no approved rating triples; synthetic integration values removed from the active catalogue.

## 1. Data supplied by Data Science

The three concrete raw-data records in `materials_research.csv` were transferred from the supplied `materials_research.csv` handoff. They cite:

- Construction Employers Federation (Northern Ireland), *Construction and Climate Change*, Appendix B (adapted from ICE v2.0), page 41: [source PDF](https://cefni.co.uk/common/Uploaded%20files/Construction/CEF%20Climate%20change%20guide.pdf#page=41)

| ID | Pilot variant | Embodied carbon (kg CO₂/kg) | Embodied energy (MJ/kg) | Boundary | Geography | Reference year |
|---|---|---:|---:|---|---|---:|
| CON-001 | Concrete baseline mix (1:1.5:3) | 0.159 | 1.11 | Cradle-to-gate | UK | 2011 |
| CON-002 | Concrete 25% PFA RC40 | 0.132 | 0.97 | Cradle-to-gate | UK | 2011 |
| CON-003 | Concrete 50% GGBS RC40 | 0.101 | 0.88 | Cradle-to-gate | UK | 2011 |

The source handoff states that water, waste and recyclability values are blank. These values are historical UK references, not current UAE supplier-specific product declarations. They must not be compared directly with data using different functional/declared units, geographical grids, concrete mix strengths, product specifications or life-cycle boundaries.

The previous `materials.csv` contained the following historical synthetic integration-test inputs (listed here only for audit, not used by the application):

- Baseline: carbon 5, recyclability 6, energy 4 → 50.0/100
- 25% PFA: carbon 7, recyclability 8, energy 6 → 70.0/100
- 50% GGBS: carbon 9, recyclability 8, energy 8 → 83.3/100

They are not derived from the carbon or energy figures. They have been removed from the active catalogue. The three entries now show published reference / team review pending.

## 2. Additional catalogue entries

The other 12 rows are a draft starter catalogue covering cement/concrete, masonry, stone, steel, aluminium, timber and glass. Their numerical measurements and ratings are intentionally blank. These are not claimed to have completed Civil Engineering or Data Science validation.

For each additional entry, collect a current product-specific EPD or comparable LCA source. Capture at least:

- Declared/functional unit and product specification (grade, mix, thickness, strength, alloy, density, etc.).
- Manufacturing site/country, geography and reference year.
- Life-cycle modules and system boundary (e.g. A1–A3 vs cradle-to-gate), allocation and cut-off assumptions.
- EPD programme, product category rules (PCR), verification status, issue date and validity.
- Carbon impact indicator, energy, water, waste and end-of-life/recyclability indicators only where the source reports them.
- Engineering suitability and limitations for intended application.

Do not impute a missing value as zero. Do not turn kg CO₂/kg values into 1–10 ratings until Data Science documents the reference thresholds, scoring direction, normalization, recyclability rubric and approved weights.

## 3. UAE regulatory and standards starter register

### Federal Decree-Law No. 11 of 2024 on the Reduction of Climate Change Effects

- Official source: [UAE Legislation](https://uaelegislation.gov.ae/en/legislations/2558)
- The law sets a UAE climate framework. Article 6 addresses measurement, emissions inventories, periodic reporting and retention of records for sources identified by the Ministry and competent authorities.
- The law entered into force on 30 May 2025; see [Library of Congress Global Legal Monitor](https://www.loc.gov/item/global-legal-monitor/2025-06-24/united-arab-emirates-climate-law-takes-effect-supplementing-national-emissions-strategy/) for the effective date and overview.
- The app flags possible organisational/emissions-source relevance, not a material-level compliance status. Check the law, implementing decisions and the entity's designation.

### Cabinet Resolution No. 67 of 2024 — National Register for Carbon Credits

- Official source: [UAE Legislation](https://uaelegislation.gov.ae/en/legislations/2521)
- The resolution concerns the National Register for Carbon Credits. Its provisions address registration, MRV and treatment of carbon credits. It is not a material recyclability score, EPD or product approval.
- Do not imply that an app-calculated product footprint, avoided-emissions estimate or offset statement is automatically an approved credit in the UAE register.

### Dubai Al Sa'fat — Dubai Green Building System

- Official authority page: [Dubai Municipality](https://www.dm.gov.ae/municipality-business/al-safat-dubai-green-building-system/)
- Dubai Municipality describes Al Sa'fat as the Dubai green building system and states mandatory requirements for new buildings to obtain at least the Silver Sa'fa, with additional requirements for higher performance levels.
- This is building/project-level guidance. It should not be presented as a standalone certificate that an individual material is compliant.
- Check the current edition and project-specific requirements with Dubai Municipality / the responsible authority.

## 4. European Union reference

### Regulation (EU) 2024/3110 — Construction Products Regulation (CPR)

- European Commission overview: [Construction Products Regulation](https://single-market-economy.ec.europa.eu/sectors/construction/construction-products-regulation-cpr/cpr-overview_en)
- Legal text: [EUR-Lex, Regulation (EU) 2024/3110](https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=OJ%3AL_202403110)
- Article 96 gives 8 January 2026 as the general application date, with specified provisions having earlier or later dates.
- The Commission explains that CPR obligations are not automatically applicable to every product that could be described as a construction product: obligations apply where the relevant harmonised standard or European Assessment Document has been cited in the Official Journal. Member States retain rules for use/installation.
- The app therefore asks users to verify the product family, intended use, cited technical specification and transition rules. It does not claim CPR compliance.

## 5. International life-cycle and EPD references

- [ISO 14040:2006](https://www.iso.org/standard/37456.html) — LCA principles and framework; ISO states this edition was reviewed and confirmed in 2022 and remains current.
- [ISO 14044:2006](https://www.iso.org/standard/38498.html) — LCA requirements and guidelines; ISO states this edition was reviewed and confirmed in 2022 and remains current.
- [ISO 14025:2026](https://www.iso.org/standard/87610.html) — current second edition, published June 2026, for environmental product declaration programmes and associated EPDs. It uses ISO 14040 and ISO 14044 in EPD development.
- [International EPD System PCR 2019:14 v2.0.1](https://www.environdec.com/pcr-library/pcr_6b99d07c-4b75-4763-4485-08dd775d2e49) — construction-product category rules listed as EN 15804 compliant; the programme listing states version 2.0.1 and validity until 7 April 2030.

These are methodological/EPD references, not all legal regulations. An EPD reports environmental information under declared assumptions; it is not by itself a product ranking or evidence that a product is environmentally preferable.

## 6. Live AI integration — Google Gemini

- The app uses Google's official `google-genai` Python SDK and the Gemini Interactions API.
- Default model: `gemini-4-hydrogen` (configurable through `GEMINI_MODEL`). The repaired app uses the Python SDK GenerateContent method; see [Gemini API quickstart](https://ai.google.dev/gemini-api/docs/quickstart?lang=python) and [model catalogue](https://ai.google.dev/gemini-api/docs/models).
- Google lists standard-tier Gemini 4 Hydrogen input/output tokens as free in its current [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing), but project eligibility and rate limits apply.
- Google states that content submitted under the free tier may be used to improve Google products. Do not submit confidential, personal, commercially sensitive or restricted information through the live AI feature. See Google's [Gemini API terms](https://ai.google.dev/gemini-api/terms).
- A Google AI Studio API key is required for live API requests. A Gemini app subscription does not automatically provide Gemini API access.
- Without a key or available API access, the application uses local rule-based improvement prompts and labels them accordingly. It does not pretend that a live AI call occurred.

## 7. Validation required before final submission

1. Confirm the product categories and final 15 material variants with the full project team.
2. Ask Civil Engineering to review technical suitability and limitations for each applicable construction material.
3. Ask Data Science to confirm the final ratings, score thresholds, equal-weight decision, recyclability definition and data quality rules.
4. Ask BBA to review the jurisdiction-specific legal summaries and identify any additional local requirements.
5. Obtain comparable current EPD/LCA values and source documentation for the remaining materials.
6. Test at least 10 real products/material configurations, record expected vs app-generated results, and retain reviewer sign-off.
7. Update `data_status` only after the project team documents the validation.

**Prepared for project integration only.** The team must independently verify all legal and technical information before relying on it.
