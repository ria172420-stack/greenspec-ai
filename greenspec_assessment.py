"""Pure assessment and PDF helpers, shared by the app and regression tests."""
from io import BytesIO
from datetime import date
from xml.sax.saxutils import escape
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from greenspec_core import data_status_label, rule_based_suggestions
from greenspec_scoring import screening

def format_rule_suggestions(items):
    parts = ["These are practical prompts for further review, not verified impact claims or live AI output."]
    for i, item in enumerate(items, 1):
        parts.append(f"\n{i}. {item['title']}\nPotential direction: {item['why']}\nEngineering / evidence check: {item['check']}")
    return "\n".join(parts)


def regulatory_subset(regs: pd.DataFrame, market: str) -> pd.DataFrame:
    if market == "UAE — Dubai":
        return regs[regs["jurisdiction"].isin(["United Arab Emirates", "International"])]
    if market == "UAE — Other emirate":
        return regs[regs["jurisdiction"].isin(["United Arab Emirates", "International"]) & ~regs["title"].str.contains("Al Sa'fat", case=False, na=False)]
    if market == "European Union":
        return regs[regs["jurisdiction"].isin(["European Union", "International"])]
    return regs[regs["jurisdiction"].eq("International")]


def raw_context_for(row: pd.Series) -> str:
    bits = []
    raw_fields = [
        ("carbon_kg_co2_per_kg", "Reference embodied carbon", "kg CO2/kg"),
        ("energy_mj_per_kg", "Reference embodied energy", "MJ/kg"),
        ("water_l_per_kg", "Water use reference", "L/kg"),
        ("waste_kg_per_kg", "Waste reference", "kg/kg"),
    ]
    for key, label, unit in raw_fields:
        value = row.get(key)
        if pd.notna(value):
            bits.append(f"{label}: {value} {unit}")
    for key, label in (("life_cycle_boundary", "Boundary"), ("geography", "Geography"), ("reference_year", "Reference year"), ("source", "Source"), ("raw_data_status", "Evidence status")):
        value = row.get(key)
        if pd.notna(value) and str(value).strip():
            bits.append(f"{label}: {value}")
    if not bits:
        bits.append("No material-specific numeric environmental data supplied for this entry.")
    return "; ".join(bits)


def build_pdf_report(result: dict) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=17*mm, leftMargin=17*mm, topMargin=16*mm, bottomMargin=16*mm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="GSBody", parent=styles["BodyText"], fontName="Helvetica", fontSize=8.5, leading=12, textColor=colors.HexColor("#31463b"), spaceAfter=4))
    styles.add(ParagraphStyle(name="GSSub", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=colors.HexColor("#1f6047"), spaceBefore=10, spaceAfter=6))
    styles.add(ParagraphStyle(name="GSSmall", parent=styles["BodyText"], fontSize=7, leading=9, textColor=colors.HexColor("#67776e")))
    story = [
        Paragraph("GREENSPEC AI", ParagraphStyle(name="GSHero", parent=styles["Title"], fontName="Helvetica-Bold", textColor=colors.HexColor("#184c38"), fontSize=22, leading=25)),
        Paragraph("Sustainable Product Design Review", styles["Heading2"]),
        Paragraph(f"Generated {escape(date.today().isoformat())} · Initial construction-material scope", styles["GSSmall"]),
        Spacer(1, 8),
    ]
    status = data_status_label(result.get("data_status", ""))
    score = f"{result['score']:.1f}/100 (estimated)"
    rows = [
        ["Assessment field", "Result"],
        ["Product", result.get("product", "")],
        ["Selected material", f"{result.get('material', '')} — {result.get('variant', '')}"],
        ["Process", result.get("process", "")],
        ["Intended application", result.get("product_use", "")],
        ["Improvement priorities", ", ".join(result.get("goal", []))],
        ["Target market", result.get("market", "")],
        ["Rating data status", result.get("rating_status", status)],
        ["Estimated sustainability index", score],
        ["Carbon rating", f"{result.get('carbon', '')}/10" if pd.notna(result.get('carbon')) else "Not measured / supplied"],
        ["Recyclability rating", f"{result.get('recyclability', '')}/10" if pd.notna(result.get('recyclability')) else "Not measured / supplied"],
        ["Energy efficiency score", f"{result['energy']}/10"],
        ["Water consumption proxy score", f"{result['water']}/10"],
    ]
    table = Table([[Paragraph(escape(str(c)), styles["GSBody"]) for c in row] for row in rows], colWidths=[48*mm, 122*mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0,0),(-1,0), colors.HexColor("#1f6047")),
        ("TEXTCOLOR", (0,0),(-1,0), colors.white),
        ("GRID", (0,0),(-1,-1), .35, colors.HexColor("#d6e1d7")),
        ("ROWBACKGROUNDS", (0,1),(-1,-1), [colors.white, colors.HexColor("#f3f7f0")]),
        ("VALIGN", (0,0),(-1,-1), "TOP"),
        ("LEFTPADDING", (0,0),(-1,-1), 7), ("RIGHTPADDING", (0,0),(-1,-1), 7),
        ("TOPPADDING", (0,0),(-1,-1), 5), ("BOTTOMPADDING", (0,0),(-1,-1), 5),
    ]))
    story.extend([table, Paragraph("Scoring methodology", styles["GSSub"])])
    story.append(Paragraph("Index = (carbon + recyclability + energy + water) / 4 x 10. All four ratings are 1-10, higher is better. Carbon and energy use log-normalised reference factors; recovery and water use qualitative route rubrics. This is a project-defined estimate, not a measured environmental impact.", styles["GSBody"]))
    for key, value in (result.get("rating_evidence") or {}).items():
        story.append(Paragraph(escape(key.title()), styles["GSSub"]))
        for field, detail in value.items():
            story.append(Paragraph(escape(f"{field}: {detail}"), styles["GSBody"]))
    story.append(Paragraph("Raw source indicators", styles["GSSub"]))
    story.append(Paragraph(escape(result.get("raw_data_status", "Research pending")), styles["GSBody"]))
    raw_rows = [["Metric", "Value", "Context"]]
    raw_rows.append(["Embodied carbon", f"{result['raw_carbon']} kg CO2/kg" if result.get("raw_carbon") is not None else "Not measured / supplied", "Source reference; not a final design comparison"])
    raw_rows.append(["Embodied energy", f"{result['raw_energy']} MJ/kg" if result.get("raw_energy") is not None else "Not measured / supplied", "Source reference; not a final design comparison"])
    raw_rows.append(["Water consumption", f"{result['raw_water']} L/kg" if result.get("raw_water") is not None else "Not measured / supplied", "Blank values remain unknown; do not treat as zero"])
    raw_rows.append(["Waste generation", f"{result['raw_waste']} kg/kg" if result.get("raw_waste") is not None else "Not measured / supplied", "Blank values remain unknown; do not treat as zero"])
    raw_rows.append(["Recyclability measurement", "Not measured / supplied", "No measured recyclability value supplied in the active catalogue"])
    raw_rows.append(["Boundary / geography / year", result.get("raw_scope", "Not supplied"), "Check comparability before use"])
    rawtable = Table([[Paragraph(escape(str(c)), styles["GSBody"]) for c in row] for row in raw_rows], colWidths=[40*mm, 48*mm, 82*mm])
    rawtable.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e7f0e6")),("GRID",(0,0),(-1,-1),.35,colors.HexColor("#d6e1d7")),("VALIGN",(0,0),(-1,-1),"TOP"),("PADDING",(0,0),(-1,-1),6)]))
    story.append(rawtable)
    if result.get("source"):
        if result.get("source_url"):
            story.append(Paragraph(f'Raw data source: <link href="{escape(str(result.get("source_url")))}" color="#1f7658">{escape(str(result.get("source")))}</link>', styles["GSSmall"]))
        else:
            story.append(Paragraph(f"Raw data source: {escape(str(result.get('source')))}", styles["GSSmall"]))
    story.append(Paragraph("Design improvement guidance", styles["GSSub"]))
    story.append(Paragraph(escape(result.get("ai_source", "")), styles["GSSmall"]))
    for line in result.get("ai_text", "").splitlines():
        if line.strip():
            story.append(Paragraph(escape(line), styles["GSBody"]))
    story.append(Paragraph("Regulatory relevance screening", styles["GSSub"]))
    for reg in result.get("regulatory_rows", []):
        story.append(KeepTogether([
            Paragraph(f"<b>{escape(reg.get('title',''))}</b>", styles["GSBody"]),
            Paragraph(escape(reg.get("applicability", "")), styles["GSBody"]),
            Paragraph(f'Source: <link href="{escape(reg.get("source_url", ""))}" color="#1f7658">{escape(reg.get("source_name", "official reference"))}</link>', styles["GSSmall"]),
            Spacer(1, 4),
        ]))
    story.append(Paragraph("Important limitations", styles["GSSub"]))
    limitations = (
        "This report is a preliminary decision-support output, not a formal life-cycle assessment, "
        "environmental product declaration, certification, legal opinion or regulatory compliance determination. "
        "Legacy synthetic ratings are excluded. Estimated reference factors and ordinal proxies are not team-approved measurements. "
        "Raw carbon and energy references supplied for three concrete variants are historical UK cradle-to-gate "
        "values from 2011 and require engineering review. Missing indicators remain unknown, not zero. "
        "AI/rule-based recommendations require technical validation and comparable product-specific evidence. "
        "Regulatory applicability depends on product family, use, market, entity and current implementing requirements."
    )
    story.append(Paragraph(escape(limitations), styles["GSBody"]))
    doc.build(story)
    return buffer.getvalue()


def build_assessment(materials, regulations, material_id, snapshot, assessment_id):
    product, market, product_use = (snapshot[k] for k in ("product", "market", "product_use"))
    process, goal, context, live_ai = (snapshot[k] for k in ("process", "goal", "context", "live_ai_requested"))
    row = materials[materials.material_id.eq(material_id)].iloc[0]
    ratings = screening(row, snapshot)
    custom = snapshot.get("custom_material", "").strip()
    material_name = custom or row.material
    variant = f"Reference analog: {row.material} — {row.variant}" if custom else row.variant
    reg_rows = regulatory_subset(regulations, market).to_dict("records")
    raw_context = raw_context_for(row)
    # Show the core assessment immediately. Live Gemini is deliberately
    # moved to a separate action below so a slow API request cannot block
    # the scorecard, charts, regulation screening or report.
    ai_text = format_rule_suggestions(rule_based_suggestions(material_name, process.strip(), product.strip()))
    ai_source = "Local rule-based guidance · instant"
    raw_carbon = None if pd.isna(row.get("carbon_kg_co2_per_kg")) else float(row.get("carbon_kg_co2_per_kg"))
    raw_energy = None if pd.isna(row.get("energy_mj_per_kg")) else float(row.get("energy_mj_per_kg"))
    raw_water = None if pd.isna(row.get("water_l_per_kg")) else float(row.get("water_l_per_kg"))
    raw_waste = None if pd.isna(row.get("waste_kg_per_kg")) else float(row.get("waste_kg_per_kg"))
    raw_scope_parts = [str(row.get(k)) for k in ("life_cycle_boundary","geography","reference_year") if pd.notna(row.get(k)) and str(row.get(k)).strip()]
    result = {
        "product":product.strip(), "market":market, "product_use":product_use, "material":material_name, "variant":variant,
        "material_id":row.material_id,"process":process.strip(),"context":context.strip(),"goal":list(goal),
        **ratings, "data_status":row.data_status,"is_demo":False, "custom_material":custom, "water_route":snapshot.get("water_route", "Typical material route"), "recovery_route":snapshot.get("recovery_route", "Typical material route"),
        "raw_data_status":str(row.get("raw_data_status", "Research pending")),
        "raw_carbon":raw_carbon,"raw_energy":raw_energy,"raw_water":raw_water,"raw_waste":raw_waste,"raw_scope":" · ".join(raw_scope_parts) or "Not supplied",
        "source":"" if pd.isna(row.get("source")) else str(row.get("source")),
        "source_url":"" if pd.isna(row.get("source_url")) else str(row.get("source_url")),
        "ai_text":ai_text,"ai_source":ai_source,"regulatory_rows":reg_rows,
        "live_ai_requested":bool(live_ai),"gemini_generated":False,"gemini_failed":False,
        "assessment_id":assessment_id,"recommendation_id":None,"local_text":ai_text,"raw_context":raw_context, "engineering_checks":str(row.get("engineering_checks", "")), "design_opportunity":str(row.get("sustainable_design_opportunity", "")), "ai_attempt":0,
    }
    if custom:
        for k in ("raw_carbon","raw_energy","raw_water","raw_waste"): result[k]=None
        result.update(raw_scope="No product-specific measurements supplied", source="", source_url="", raw_context="No product-specific raw data. See explicitly selected analog in rating evidence.", raw_data_status="Custom material — analog estimate")
    return result
