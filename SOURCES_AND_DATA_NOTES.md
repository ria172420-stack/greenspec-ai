# Screening methodology v2 — evidence and assumptions

## Calculation

All scores are 1–10, higher is favourable. Carbon and energy use the same log transformation for all materials:

`rating = round(clamp(10 - 9 * ln(x / low) / ln(high / low), 1, 10), 1)`

Carbon anchors: 0.05 and 20 kg CO2/kg. Energy anchors: 0.5 and 200 MJ/kg. These fixed anchors span orders of magnitude in historical construction-material factors; they are a project-defined screening convention, not scientifically validated limits. Lower values receive better scores. Overall score = 2.5 × sum of the four displayed ratings, rounded to one decimal (10–100). All four receive 25% weight. This replaces the original three-indicator formula; the new method requires team review. Scores are dimensionless and do not equal a percentage reduction in environmental impact.

The three original concrete data rows retain their supplied historical references. For missing factors, the application uses the published analog mappings in greenspec_scoring.py. Analog estimates are not product-specific measurements. All references are mass-based; comparisons across materials performing different functions, mass, service life, transport or operating conditions are not valid whole-product LCA comparisons. UK historical factors do not represent current UAE conditions. Primary/high recycled aluminium share the same generic factor because no route-specific data was supplied; no fictional recycling savings are applied. Reclaimed timber has no carbon reuse credit assumed. No quantity, geometry or functional unit is known, so a new product name does not change a material factor.

## Ordinal proxy rubrics (project assumptions)

Recyclability: 2 difficult/bonded or chemically transformed, 5 conditional recovery/downcycling, 8 established separable route/direct reuse. These are qualitative screening scores informed by documented recovery pathways, not observed recycling percentages or UAE collection rates. Typical material routes are assumptions; user may select a better-supported route.

Water: 3 water incorporated or wet curing, 5 wet processing/cooling/washing, 8 predominantly dry fabrication. This is a process-water **risk proxy** only. It is not a volumetric water consumption estimate, does not quantify upstream water use or local scarcity, and cannot rank actual litres used. Users may refine process assumptions. No measured water or waste factors are fabricated; original fields remain blank where unknown. Water and recovery rubrics have not been empirically validated. Verify via supplier-specific EPDs/process inventories and engineering review.

## References consulted (2026-12-09)

- Original team materials.csv and materials_research.csv: three concrete references (UK 2011, cradle-to-gate); provenance and review status retained. No approved complete rating sets were present.
- ICE v2.0 (University of Bath, 2011), published summary: https://www.greenspec.co.uk/building-design/embodied-energy/ — common concrete mixes, common brick, aerated block, marble, average steel section, generic aluminium incl. 33% recycled, generic timber excluding sequestration, glue-laminated timber, glass. These historical carbon (kg CO2/kg) and energy (MJ/kg) factors are used only as screening references.
- Transport Scotland, Forth Replacement Crossing sustainability appraisal and carbon management report, appendix: https://www.transport.gov.scot/publication/forth-replacement-crossing-sustainability-appraisal-and-carbon-managementreport/j11364-17/ — primary steel 35.3 MJ/kg and 2.75 kg CO2/kg, historical ICE/HA factors.
- Energy and carbon estimation in construction and maintenance of pavements using conventional and alternative materials: a comparative analysis: https://pmc.ncbi.nlm.nih.gov/articles/PMC13484486/ — OPC 4.5 MJ/kg, 0.83 kg CO2/kg as published in its source table.
- US EPA, Reuse and Recycling Opportunities and Demolition: https://www.epa.gov/large-scale-residential-demolition/reuse-and-recycling-opportunities-and-demolition — qualitative recovery pathways; not a quantitative scoring standard.
- US EPA concrete products effluent guidance: https://nepis.epa.gov/Exe/ZyPURL.cgi?Dockey=00000R66.TXT — mixing and washing water uses.
- worldsteel circular economy: https://worldsteel.org/wider-sustainability/circular-economy/ — water recirculation/cooling in steel production.
- EU glass BAT decision: https://eur-lex.europa.eu/eli/dec_impl/2012/134/oj/eng — cooling/cleaning water management in glass manufacturing.
- Other default water routes are explicitly identified engineering assumptions in the scoring module, not published measured data.
- Google AI Studio model documentation: https://aistudio.google.com/docs/models/gemini-4-hydrogen; SDK guidance https://docs.cloud.google.com/gemini/platform/models/guides/gemini-4-hydrogen.

The research register and original material descriptions preserve their original evidence status. Numeric screening results are calculated, not stored as verified data. Legacy team-approved 3-score data cannot be silently mixed with this four-score rubric; a revised approved rubric and evidence are needed for a validated index. Do not use this prototype to certify compliance, environmental performance or structural suitability.
