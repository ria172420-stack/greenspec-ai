from __future__ import annotations

import os
import json
from io import BytesIO
from pathlib import Path
from datetime import date, datetime
from xml.sax.saxutils import escape

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether

from greenspec_core import (
    RATING_COLUMNS,
    load_materials,
    load_regulations,
    calculate_score,
    data_status_label,
    rule_based_suggestions,
)
from greenspec_ai import DEFAULT_GEMINI_MODEL, generate_gemini_text

ROOT = Path(__file__).resolve().parent
MATERIALS_FILE = ROOT / "materials.csv"
RESEARCH_FILE = ROOT / "materials_research.csv"
REGULATIONS_FILE = ROOT / "regulations.csv"
APP_DATE = "8 December 2026"

st.set_page_config(
    page_title="GreenSpec AI | Sustainable Design Studio",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------- VISUAL SYSTEM ---------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
:root { --gs-ink:#18362d; --gs-muted:#66786f; --gs-green:#1f7658; --gs-lime:#d9f27b; --gs-cream:#f6f8f1; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background: radial-gradient(circle at 86% 4%, rgba(217,242,123,.18), transparent 24%), #f7f9f5; color:var(--gs-ink); }
.block-container { padding-top:1.3rem; padding-bottom:3rem; max-width:1440px; }
[data-testid="stSidebar"] { background:linear-gradient(180deg,#173d32 0%,#102c25 100%); }
[data-testid="stSidebar"] * { color:#eef6ed !important; }
[data-testid="stSidebar"] [data-testid="stRadio"] label { border-radius:12px; padding:7px 10px; }
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background:rgba(255,255,255,.09); }
[data-testid="stSidebar"] hr { border-color:rgba(255,255,255,.18); }
h1,h2,h3 { font-family:'Manrope',sans-serif !important; letter-spacing:-.035em; color:#18362d; }
h1 { font-weight:800 !important; }
h2,h3 { font-weight:750 !important; }
.hero { background:linear-gradient(125deg,#153d31 0%,#236b50 62%,#8bba57 150%); color:white; padding:30px 32px; border-radius:26px; position:relative; overflow:hidden; margin:3px 0 22px 0; box-shadow:0 16px 44px rgba(24,54,45,.13); }
.hero:after { content:'✳'; position:absolute; right:35px; top:-45px; font-size:190px; color:rgba(255,255,255,.07); transform:rotate(16deg); }
.hero h1 { color:white !important; font-size:2.55rem; margin:0; line-height:1.1; }
.hero p { color:rgba(255,255,255,.82); max-width:720px; margin:.65rem 0 0 0; font-size:1rem; }
.eyebrow { color:#d9f27b; text-transform:uppercase; letter-spacing:.16em; font-weight:800; font-size:.72rem; margin-bottom:11px; }
.pill { display:inline-block; padding:5px 11px; border-radius:999px; font-size:.73rem; font-weight:700; background:#e5f4e7; color:#226344; margin-right:5px; }
.pill.warn { background:#fff1d6; color:#8c5b09; }
.pill.dark { background:rgba(255,255,255,.13); color:white; border:1px solid rgba(255,255,255,.22); }
.kpi { background:white; border:1px solid #e5ece4; border-radius:18px; padding:17px 18px; box-shadow:0 4px 18px rgba(20,53,41,.045); min-height:112px; }
.kpi .k-label { color:#6d8075; font-size:.79rem; font-weight:600; }
.kpi .k-number { color:#18392e; font-family:'Manrope',sans-serif; font-size:1.8rem; font-weight:800; letter-spacing:-.04em; margin-top:5px; }
.kpi .k-note { color:#819187; font-size:.72rem; margin-top:3px; }
.panel { background:white; border:1px solid #e4ebe3; border-radius:20px; padding:20px 22px; box-shadow:0 5px 20px rgba(20,53,41,.035); }
.panel-title { font-family:'Manrope',sans-serif; font-weight:800; color:#1b3d31; font-size:1.08rem; margin-bottom:8px; }
.muted { color:#718078; font-size:.88rem; }
.smallcaps { font-size:.72rem; letter-spacing:.12em; text-transform:uppercase; color:#698174; font-weight:800; }
div[data-testid="stMetric"] { background:white; border:1px solid #e4ebe3; padding:14px 16px; border-radius:16px; }
.stButton>button, .stDownloadButton>button, button[kind="primary"] { border-radius:12px; border:0; min-height:42px; font-weight:700; }
.stButton>button[kind="primary"], button[kind="primary"] { background:#1e7053; }
.stButton>button:hover, .stDownloadButton>button:hover { border-color:#79a88b; color:#174d39; }
[data-testid="stForm"] { background:white; border:1px solid #e5ece4; border-radius:18px; padding:20px; }
[data-testid="stExpander"] { background:white; border:1px solid #e5ece4; border-radius:14px; }
[data-testid="stDataFrame"] { border:1px solid #e5ece4; border-radius:14px; overflow:hidden; }
hr { border-color:#e2eae1; }
div[data-testid="stAlert"] { border-radius:14px; }
footer { visibility:hidden; }
</style>
""", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def get_materials():
    return load_materials(MATERIALS_FILE)


@st.cache_data(show_spinner=False)
def get_research():
    return pd.read_csv(RESEARCH_FILE).fillna("")


@st.cache_data(show_spinner=False)
def get_regulations():
    return load_regulations(REGULATIONS_FILE)


def find_api_key():
    """Read the Gemini API key from the environment or Streamlit secrets."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    try:
        secret_key = st.secrets.get("GEMINI_API_KEY", key)
        if isinstance(secret_key, str) and secret_key.strip():
            key = secret_key.strip()
    except Exception:
        pass
    return key


def find_gemini_model():
    """Allow deployment configuration while keeping a current default model."""
    model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
    try:
        secret_model = st.secrets.get("GEMINI_MODEL", model)
        if isinstance(secret_model, str) and secret_model.strip():
            model = secret_model.strip()
    except Exception:
        pass
    return model or DEFAULT_GEMINI_MODEL


def ai_suggestions(product: str, material: str, variant: str, process: str, market: str, raw_context: str, design_context: str, goals: list[str], use_live: bool, timeout_seconds: float = 25.0):
    key = find_api_key()
    if use_live and key:
        model = find_gemini_model()
        prompt = f"""Prepare a concise preliminary sustainable design review.
Product: {product}
Material: {material} — {variant}
Process: {process}
Target market: {market}
Available source context: {raw_context}
User design context: {design_context or 'Not supplied'}
Improvement priorities: {', '.join(goals) if goals else 'Not specified'}

Return:
1. Two practical material/process improvement options.
2. One likely environmental benefit for each, written qualitatively unless source data supports a number.
3. One technical trade-off and validation check for each.
4. Three questions the project team should ask its supplier/engineer.
5. A short caution explaining what is not known.

Rules: do not invent environmental figures, ratings, EPDs, certifications or legal conclusions. Do not claim legal compliance. Explicitly distinguish general guidance from verified data. For construction products, note that alternatives must meet intended strength, safety, durability, fire, moisture and code requirements. Do not derive scores from the available raw carbon/energy values. Keep it readable and practical."""
        try:
            answer = generate_gemini_text(prompt, key, model=model, timeout_seconds=timeout_seconds)
            return answer, f"Gemini API · {model}"
        except Exception as exc:
            fallback = rule_based_suggestions(material, process, product)
            text = format_rule_suggestions(fallback)
            # Show a concise diagnostic without ever echoing the configured key.
            detail = str(exc).replace(key, "[API KEY REDACTED]").replace("\n", " ").strip()[:220]
            diagnostic = f"{type(exc).__name__}: {detail}" if detail else type(exc).__name__
            return text + f"\n\nGemini API request failed ({diagnostic}). Showing local rule-based guidance instead.", "Local fallback · Gemini unavailable"
    fallback = rule_based_suggestions(material, process, product)
    return format_rule_suggestions(fallback), "Rule-based guidance · no live AI request"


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
        ("carbon_kg_co2_per_kg", "Historical reference embodied carbon", "kg CO2/kg"),
        ("energy_mj_per_kg", "Historical reference embodied energy", "MJ/kg"),
        ("water_l_per_kg", "Water use reference", "L/kg"),
        ("waste_kg_per_kg", "Waste reference", "kg/kg"),
    ]
    for key, label, unit in raw_fields:
        value = row.get(key)
        if pd.notna(value):
            bits.append(f"{label}: {value} {unit}")
    for key, label in (("life_cycle_boundary", "Boundary"), ("geography", "Geography"), ("reference_year", "Reference year")):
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
    if result.get("is_demo"):
        story.append(Paragraph("DEMO DATA — SYNTHETIC TEST RATINGS. NOT VERIFIED SUSTAINABILITY RESULTS.", ParagraphStyle(name="GSDemo", parent=styles["Heading2"], textColor=colors.HexColor("#955b00"), fontSize=10)))
    status = data_status_label(result.get("data_status", ""))
    score = f"{result['score']:.1f}/100" if result.get("score") is not None else "Score pending — missing rating inputs"
    rows = [
        ["Assessment field", "Result"],
        ["Product", result.get("product", "")],
        ["Selected material", f"{result.get('material', '')} — {result.get('variant', '')}"],
        ["Process", result.get("process", "")],
        ["Target market", result.get("market", "")],
        ["Rating data status", status],
        ["Provisional material index", score],
        ["Carbon rating", f"{result.get('carbon', '')}/10" if pd.notna(result.get('carbon')) else "Pending"],
        ["Recyclability rating", f"{result.get('recyclability', '')}/10" if pd.notna(result.get('recyclability')) else "Pending"],
        ["Energy rating", f"{result.get('energy', '')}/10" if pd.notna(result.get('energy')) else "Pending"],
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
    story.extend([table, Paragraph("Raw source indicators", styles["GSSub"])])
    raw_rows = [["Metric", "Value", "Context"]]
    raw_rows.append(["Embodied carbon", f"{result.get('raw_carbon') if result.get('raw_carbon') is not None else 'Not supplied'} kg CO2/kg", "Historical source value; not a final design comparison"])
    raw_rows.append(["Embodied energy", f"{result.get('raw_energy') if result.get('raw_energy') is not None else 'Not supplied'} MJ/kg", "Historical source value; not a final design comparison"])
    raw_rows.append(["Water consumption", f"{result.get('raw_water') if result.get('raw_water') is not None else 'Not supplied'} L/kg", "Blank values remain unknown; do not treat as zero"])
    raw_rows.append(["Waste generation", f"{result.get('raw_waste') if result.get('raw_waste') is not None else 'Not supplied'} kg/kg", "Blank values remain unknown; do not treat as zero"])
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
        "The supplied 1–10 ratings are synthetic demo inputs until replaced and approved by the project team. "
        "Raw carbon and energy references supplied for three concrete variants are historical UK cradle-to-gate "
        "values from 2011 and require engineering review. Missing indicators remain unknown, not zero. "
        "AI/rule-based recommendations require technical validation and comparable product-specific evidence. "
        "Regulatory applicability depends on product family, use, market, entity and current implementing requirements."
    )
    story.append(Paragraph(escape(limitations), styles["GSBody"]))
    doc.build(story)
    return buffer.getvalue()


def hero():
    st.markdown(f"""
    <div class="hero">
      <div class="eyebrow">GreenSpec AI · Design intelligence studio</div>
      <h1>Make better materials<br/>decisions. By design.</h1>
      <p>Explore construction-material options, review preliminary sustainability signals, and get practical improvement guidance — with the evidence and uncertainty kept visible.</p>
      <div style="margin-top:17px"><span class="pill dark">15 material entries</span><span class="pill dark">UAE · EU · International guide</span><span class="pill dark">Gemini API-ready</span></div>
    </div>
    """, unsafe_allow_html=True)


def kpi(label, number, note):
    st.markdown(f'<div class="kpi"><div class="k-label">{escape(label)}</div><div class="k-number">{escape(str(number))}</div><div class="k-note">{escape(note)}</div></div>', unsafe_allow_html=True)


def status_chip(status: str) -> str:
    if status == "demo_only":
        return '<span class="pill warn">Demo ratings</span>'
    if status == "verified":
        return '<span class="pill">Team-verified</span>'
    return '<span class="pill warn">Research pending</span>'


# --------- LOAD DATA ---------
try:
    materials = get_materials()
    regulations = get_regulations()
    research = get_research()
except Exception as exc:
    st.error(f"The application could not load its data: {exc}")
    st.stop()

materials["display_name"] = materials.apply(lambda r: f"{r['material']} — {r['variant']}", axis=1)
materials["score"] = materials.apply(lambda r: calculate_score(r["carbon_score"], r["recyclability_score"], r["energy_score"]), axis=1)
key_available = bool(find_api_key())

# --------- SIDEBAR ---------
with st.sidebar:
    st.markdown("<div style='font-family:Manrope;font-size:1.35rem;font-weight:800;letter-spacing:-.04em'>🌿 GreenSpec <span style='color:#d9f27b'>AI</span></div>", unsafe_allow_html=True)
    st.caption("Sustainable Design Studio")
    st.divider()
    page = st.radio("WORKSPACE", ["Overview", "Assess a product", "Material explorer", "Regulatory guide", "Method & data"], label_visibility="visible")
    st.divider()
    st.markdown("<div class='smallcaps' style='color:#b8d5c2'>SYSTEM STATUS</div>", unsafe_allow_html=True)
    st.markdown(f"{'🟢' if key_available else '⚪'} **Gemini API** · {'Configured' if key_available else 'Not configured'}")
    st.caption(f"Model: {find_gemini_model()}")
    if key_available:
        if st.button("Test Gemini connection", use_container_width=True, key="test_gemini_connection"):
            with st.spinner("Checking Gemini API connection..."):
                try:
                    test_reply = generate_gemini_text(
                        "Reply with exactly: GreenSpec Gemini connection successful.",
                        find_api_key(),
                        model=find_gemini_model(),
                        timeout_seconds=15.0,
                    )
                    st.success(test_reply[:180])
                except Exception as exc:
                    st.error(f"Gemini connection failed: {type(exc).__name__}: {str(exc)[:240]}")
    else:
        st.caption("Add GEMINI_API_KEY to enable live AI. Local guidance remains available.")
    st.markdown(f"🧪 **Demo ratings** · {int((materials.data_status=='demo_only').sum())} rows")
    st.markdown(f"📚 **Research pending** · {int((materials.data_status=='research_pending').sum())} rows")
    st.divider()
    st.caption(f"Build data reviewed: {APP_DATE}\n\nInitial scope: construction and building materials")
    st.caption("Prototype decision support · not certification")


if page == "Overview":
    hero()
    demo_count = int((materials.data_status == "demo_only").sum())
    pending_count = int((materials.data_status == "research_pending").sum())
    scored_count = int(materials.score.notna().sum())
    c1,c2,c3,c4 = st.columns(4)
    with c1: kpi("Material entries", len(materials), "Starter construction-material catalogue")
    with c2: kpi("Ratings available", scored_count, "All currently synthetic demo ratings")
    with c3: kpi("Research pending", pending_count, "No approved rating supplied yet")
    with c4: kpi("Guidance records", len(regulations), "UAE · EU · International standards")

    st.write("")
    left,right = st.columns([1.15,.85], gap="large")
    with left:
        st.markdown('<div class="panel"><div class="panel-title">Explore the starter materials portfolio</div><div class="muted">Material entries are grouped by construction-material family. A score appears only when all three required 1–10 ratings are present.</div></div>', unsafe_allow_html=True)
        cat_counts = materials.groupby("category").size().reset_index(name="Entries")
        fig = px.bar(cat_counts, x="Entries", y="category", orientation="h", text="Entries", color="category", color_discrete_sequence=["#2c7656","#82a95d","#b0c984","#4f8f84","#93b8aa"])
        fig.update_layout(showlegend=False, height=310, margin=dict(l=8,r=8,t=15,b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#355448"), yaxis_title="", xaxis_title="Catalogue entries")
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.markdown('<div class="panel"><div class="panel-title">Data readiness</div><div class="muted">Where the data currently stands</div></div>', unsafe_allow_html=True)
        readiness = pd.DataFrame({"Status":["Synthetic demo ratings","Research pending"],"Rows":[demo_count,pending_count]})
        fig2 = px.pie(readiness, names="Status", values="Rows", hole=.66, color="Status", color_discrete_map={"Synthetic demo ratings":"#d6a447","Research pending":"#87a99a"})
        fig2.update_layout(height=260, margin=dict(l=4,r=4,t=5,b=5), paper_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h",y=-.08), font=dict(color="#355448"))
        st.plotly_chart(fig2, use_container_width=True)
        st.warning("None of the current ratings are approved research scores. The three visible scores are synthetic test values supplied for software integration.")

    st.markdown("### Suggested workflow")
    steps = st.columns(4)
    workflow = [("01", "Choose a material", "Search the starter catalogue and review technical notes."),("02", "Check the evidence", "Inspect data status, units, geography and life-cycle boundary."),("03", "Run the assessment", "See the provisional index and improvement prompts."),("04", "Export & validate", "Download a report and send open checks to the project team.")]
    for col,(num,title,desc) in zip(steps,workflow):
        with col:
            st.markdown(f'<div class="panel"><div class="smallcaps">STEP {num}</div><div class="panel-title">{title}</div><div class="muted">{desc}</div></div>', unsafe_allow_html=True)


elif page == "Assess a product":
    st.markdown("## Product assessment")
    st.markdown("Describe the product and choose a material entry. GreenSpec will combine the available score inputs, raw reference data, technical prompts and jurisdiction guidance.")
    with st.form("assessment_form", clear_on_submit=False):
        a,b = st.columns(2)
        with a:
            product = st.text_input("Product / component name", placeholder="e.g. External wall panel")
            market = st.selectbox("Target market / project location", ["UAE — Dubai", "UAE — Other emirate", "European Union", "International / exploratory"])
            product_use = st.selectbox("Intended application", ["Building structure", "External wall / façade", "Internal wall / partition", "Flooring / paving", "Roofing", "Glazing", "Other building component"])
        with b:
            selected_label = st.selectbox("Main material / variant", materials.display_name.tolist())
            process = st.text_input("Manufacturing / construction process", placeholder="e.g. batching, casting, curing")
            goal = st.multiselect("Improvement priorities", ["Lower embodied carbon", "Improve recyclability / recovery", "Reduce energy use", "Reduce water use", "Reduce construction waste", "Improve durability / service life"], default=["Lower embodied carbon", "Improve recyclability / recovery"])
        context = st.text_area("Additional design context (optional)", placeholder="Location, product performance requirements, specification, supply constraints...", height=85)
        live_ai = st.checkbox("Use live Gemini AI when an API key is configured", value=True, help="Without a Gemini API key, GreenSpec uses transparent local rule-based guidance. Google may use free-tier prompts to improve its products, so do not enter personal or confidential information.")
        submitted = st.form_submit_button("🌱 Analyse this design", type="primary", use_container_width=True)

    if submitted:
        if not product.strip() or not process.strip():
            st.error("Please enter a product name and manufacturing / construction process.")
        else:
            row = materials[materials.display_name.eq(selected_label)].iloc[0]
            score = calculate_score(row.carbon_score, row.recyclability_score, row.energy_score)
            reg_rows = regulatory_subset(regulations, market).to_dict("records")
            raw_context = raw_context_for(row)
            # Show the core assessment immediately. Live Gemini is deliberately
            # moved to a separate action below so a slow API request cannot block
            # the scorecard, charts, regulation screening or report.
            ai_text = format_rule_suggestions(rule_based_suggestions(row.material, process.strip(), product.strip()))
            ai_source = "Local rule-based guidance · instant"
            raw_carbon = None if pd.isna(row.get("carbon_kg_co2_per_kg")) else float(row.get("carbon_kg_co2_per_kg"))
            raw_energy = None if pd.isna(row.get("energy_mj_per_kg")) else float(row.get("energy_mj_per_kg"))
            raw_water = None if pd.isna(row.get("water_l_per_kg")) else float(row.get("water_l_per_kg"))
            raw_waste = None if pd.isna(row.get("waste_kg_per_kg")) else float(row.get("waste_kg_per_kg"))
            raw_scope_parts = [str(row.get(k)) for k in ("life_cycle_boundary","geography","reference_year") if pd.notna(row.get(k)) and str(row.get(k)).strip()]
            result = {
                "product":product.strip(), "market":market, "product_use":product_use, "material":row.material, "variant":row.variant,
                "material_id":row.material_id,"process":process.strip(),"context":context.strip(),"goal":goal,
                "carbon":row.carbon_score,"recyclability":row.recyclability_score,"energy":row.energy_score,
                "score":score,"data_status":row.data_status,"is_demo":row.data_status=="demo_only",
                "raw_carbon":raw_carbon,"raw_energy":raw_energy,"raw_water":raw_water,"raw_waste":raw_waste,"raw_scope":" · ".join(raw_scope_parts) or "Not supplied",
                "source":"" if pd.isna(row.get("source")) else str(row.get("source")),
                "source_url":"" if pd.isna(row.get("source_url")) else str(row.get("source_url")),
                "ai_text":ai_text,"ai_source":ai_source,"regulatory_rows":reg_rows,
                "live_ai_requested":bool(live_ai),"gemini_generated":False,"gemini_failed":False,
            }
            st.session_state["last_result"] = result

    if "last_result" in st.session_state:
        result = st.session_state["last_result"]
        st.divider()
        st.markdown("### Your design snapshot")
        st.markdown(f"**{escape(result['product'])}** · {escape(result['material'])} — {escape(result['variant'])}")
        st.markdown(status_chip(result["data_status"]), unsafe_allow_html=True)
        if result["is_demo"]:
            st.warning("Demo ratings are synthetic test inputs. They are not calculated from the historical carbon/energy measurements and must not be presented as verified sustainability results.")
        elif result["score"] is None:
            st.info("Score pending: one or more required ratings have not been supplied. Missing values are unknown, not zero.")
        metric_cols = st.columns(6)
        metric_values = [
            ("Material index", f"{result['score']:.1f}/100" if result["score"] is not None else "Pending"),
            ("Carbon rating", f"{result['carbon']}/10" if pd.notna(result["carbon"]) else "Pending"),
            ("Recyclability", f"{result['recyclability']}/10" if pd.notna(result["recyclability"]) else "Pending"),
            ("Energy rating", f"{result['energy']}/10" if pd.notna(result["energy"]) else "Pending"),
            ("Water use", f"{result['raw_water']} L/kg" if result["raw_water"] is not None else "Not researched"),
            ("Waste", f"{result['raw_waste']} kg/kg" if result["raw_waste"] is not None else "Not researched"),
        ]
        for col,(label,value) in zip(metric_cols,metric_values):
            with col:
                st.metric(label,value)

        pleft,pright = st.columns([1,1], gap="large")
        with pleft:
            st.markdown("#### Indicator profile")
            indicator_values = pd.DataFrame({"Indicator":["Carbon","Recyclability","Energy"],"Rating":[result["carbon"],result["recyclability"],result["energy"]]}).dropna()
            if indicator_values.empty:
                st.info("No indicator ratings are available yet for this material.")
            else:
                fig = go.Figure(go.Scatterpolar(r=indicator_values.Rating.tolist(), theta=indicator_values.Indicator.tolist(), fill="toself", line=dict(color="#2b7959",width=3), fillcolor="rgba(109,166,124,.25)"))
                fig.update_layout(polar=dict(radialaxis=dict(visible=True,range=[0,10],tickfont=dict(color="#698174")), angularaxis=dict(tickfont=dict(color="#355448"))), showlegend=False, height=300, margin=dict(l=35,r=35,t=30,b=25), paper_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig,use_container_width=True)
            st.caption("Higher ratings represent more favourable performance. The index is a provisional equal-weight calculation, not a measured footprint.")
        with pright:
            st.markdown("#### Available raw reference data")
            if all(result[k] is None for k in ("raw_carbon", "raw_energy", "raw_water", "raw_waste")):
                st.info("No raw carbon or energy reference values are available for this catalogue entry yet.")
            else:
                st.metric("Historical embodied carbon reference", f"{result['raw_carbon']} kg CO₂/kg" if result["raw_carbon"] is not None else "Not supplied")
                st.metric("Historical embodied energy reference", f"{result['raw_energy']} MJ/kg" if result["raw_energy"] is not None else "Not supplied")
                st.metric("Water consumption reference", f"{result['raw_water']} L/kg" if result["raw_water"] is not None else "Not supplied")
                st.metric("Waste generation reference", f"{result['raw_waste']} kg/kg" if result["raw_waste"] is not None else "Not supplied")
                st.caption(f"{result['raw_scope']}. Supplied source: {result['source']}. These are 2011 UK cradle-to-gate references; compare only with equivalent mix, strength, geography and scope.")
                if result.get("source_url"):
                    st.markdown(f"[Open source reference]({result['source_url']})")

        st.markdown("#### Improvement ideas")
        if result.get("live_ai_requested") and key_available:
            if result.get("gemini_generated"):
                st.success(f"Live recommendations generated by {result['ai_source']}.")
            else:
                st.info("Your assessment is ready. Gemini recommendations are optional and run separately so they do not delay your scorecard or report.")
                if result.get("gemini_failed"):
                    st.warning("Gemini did not complete the last request. The local recommendations below are still available; you can retry.")
                button_label = "Retry Gemini recommendations" if result.get("gemini_failed") else "✨ Generate Gemini recommendations"
                if st.button(button_label, type="primary", key="generate_gemini_recommendations"):
                    with st.spinner("Gemini is reviewing your design (maximum about 25 seconds)..."):
                        live_text, live_source = ai_suggestions(
                            result["product"], result["material"], result["variant"], result["process"],
                            result["market"], raw_context_for(materials[materials.material_id.eq(result["material_id"] )].iloc[0]),
                            result["context"], result["goal"], True, timeout_seconds=25.0,
                        )
                    result["ai_text"] = live_text
                    result["ai_source"] = live_source
                    result["gemini_generated"] = live_source.startswith("Gemini API")
                    result["gemini_failed"] = not result["gemini_generated"]
                    st.session_state["last_result"] = result
                    st.rerun()
        elif result.get("live_ai_requested") and not key_available:
            st.caption("Gemini is not configured for this deployment. Showing instant local rule-based guidance instead.")
        else:
            st.caption("Live Gemini was not requested. Showing instant local rule-based guidance.")
        st.caption(f"Guidance source: {result['ai_source']}")
        st.write(result["ai_text"])
        st.markdown("#### Regulatory relevance screening")
        st.caption("This is a relevance guide, not an automated legal compliance decision.")
        for reg in result["regulatory_rows"]:
            with st.expander(reg["title"], expanded=False):
                st.write(reg["summary"])
                st.markdown(f"**Why it may apply:** {reg['applicability']}")
                st.markdown(f"**What to check:** {reg['app_checklist']}")
                st.warning(reg["scope_caveat"])
                st.markdown(f"Source: [{reg['source_name']}]({reg['source_url']})")

        pdf = build_pdf_report(result)
        st.download_button("⬇ Download GreenSpec assessment report (PDF)", data=pdf, file_name="GreenSpec_AI_Assessment_Report.pdf", mime="application/pdf", type="primary")
        st.download_button("Download assessment data (JSON)", data=json.dumps({k:v for k,v in result.items() if k not in ("regulatory_rows",)}, indent=2, default=str), file_name="GreenSpec_Assessment.json", mime="application/json")

        st.markdown("### Help us improve GreenSpec")
        st.caption("Optional usability feedback for the project team. No name, email or personal identifier is requested. Feedback stays in this app session until you download it.")
        with st.form("feedback_form"):
            usefulness = st.slider("How useful was this assessment?", min_value=1, max_value=5, value=3, help="1 = Not useful · 5 = Very useful")
            clarity = st.selectbox("How clear were the scores and recommendations?", ["Very clear", "Mostly clear", "Somewhat unclear", "Very unclear"])
            feedback_note = st.text_area("What should we improve? (optional)", height=70)
            feedback_submitted = st.form_submit_button("Submit feedback")
        if feedback_submitted:
            st.session_state.setdefault("feedback", []).append({
                "submitted_at": datetime.now().isoformat(timespec="seconds"),
                "product": result["product"], "material_id": result["material_id"],
                "usefulness_1_to_5": usefulness, "clarity": clarity, "comment": feedback_note.strip(),
            })
            st.success("Thank you — your feedback has been added to this session.")
        if st.session_state.get("feedback"):
            feedback_df = pd.DataFrame(st.session_state["feedback"])
            st.download_button("Download session feedback (CSV)", data=feedback_df.to_csv(index=False), file_name="GreenSpec_User_Feedback.csv", mime="text/csv")


elif page == "Material explorer":
    st.markdown("## Material explorer")
    st.write("Search the construction-material starter catalogue, inspect evidence status and compare up to four entries. Blank ratings remain pending until the team provides approved inputs.")
    qcol, ccol, scol = st.columns([1.5,1,1])
    with qcol: search = st.text_input("Search materials", placeholder="Search steel, concrete, timber…")
    with ccol: category = st.selectbox("Material family", ["All"] + sorted(materials.category.unique().tolist()))
    with scol: status_filter = st.selectbox("Data status", ["All", "Demo ratings", "Research pending", "Team-verified"])
    shown = materials.copy()
    if search:
        mask = shown[["material","variant","category","description"]].astype(str).agg(" ".join,axis=1).str.contains(search,case=False,na=False)
        shown = shown[mask]
    if category != "All": shown = shown[shown.category.eq(category)]
    if status_filter == "Demo ratings": shown = shown[shown.data_status.eq("demo_only")]
    if status_filter == "Research pending": shown = shown[shown.data_status.eq("research_pending")]
    if status_filter == "Team-verified": shown = shown[shown.data_status.eq("verified")]
    st.caption(f"Showing {len(shown)} of {len(materials)} material entries")
    display = shown[["material_id","category","material","variant","score","data_status","carbon_kg_co2_per_kg","energy_mj_per_kg","water_l_per_kg","waste_kg_per_kg","geography","life_cycle_boundary"]].copy()
    display["score"] = display.score.apply(lambda x: f"{x:.1f}/100" if pd.notna(x) else "Score pending")
    display["data_status"] = display.data_status.apply(data_status_label)
    display = display.rename(columns={"material_id":"ID","category":"Family","material":"Material","variant":"Variant","score":"Index","data_status":"Data status","carbon_kg_co2_per_kg":"kg CO₂/kg","energy_mj_per_kg":"MJ/kg","water_l_per_kg":"Water L/kg","waste_kg_per_kg":"Waste kg/kg","geography":"Geography","life_cycle_boundary":"Boundary"})
    st.dataframe(display, use_container_width=True, hide_index=True)

    st.markdown("### Compare materials")
    options = materials.display_name.tolist()
    chosen = st.multiselect("Select up to four materials", options, default=options[:3], max_selections=4)
    compare = materials[materials.display_name.isin(chosen)].copy()
    if not compare.empty:
        scorechart = compare[compare.score.notna()][["display_name","score"]].rename(columns={"display_name":"Material","score":"Material index"}).copy()
        if not scorechart.empty:
            fig = px.bar(scorechart, x="Material index", y="Material", orientation="h", color="Material index", color_continuous_scale=["#e8dba9","#93b98c","#28664d"], range_color=[0,100])
            fig.update_layout(height=max(250, 65*len(scorechart)), margin=dict(l=5,r=5,t=15,b=5), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False, xaxis_range=[0,100])
            st.plotly_chart(fig,use_container_width=True)
        else:
            st.info("None of the selected materials has all three ratings yet, so there is no score chart to display.")
        if compare.score.isna().any():
            st.caption("Materials with pending ratings are omitted from the score chart. Their missing values are not treated as zero.")
        for _,r in compare.iterrows():
            with st.expander(f"{r.material} — {r.variant}"):
                st.write(r.description)
                st.markdown(f"**Possible design opportunity:** {r.sustainable_design_opportunity}")
                st.markdown(f"**Engineering validation:** {r.engineering_checks}")
                st.markdown(f"**Evidence status:** {data_status_label(r.data_status)}")
                if pd.notna(r.source) and str(r.source).strip():
                    if pd.notna(r.source_url) and str(r.source_url).strip():
                        st.markdown(f"Raw data source: [{r.source}]({r.source_url})")
                    else:
                        st.caption(f"Raw data source: {r.source}")
    d1,d2 = st.columns(2)
    with d1:
        st.download_button("Download materials catalogue (CSV)", data=materials.drop(columns=["display_name","score"],errors="ignore").to_csv(index=False), file_name="GreenSpec_Materials_Catalogue.csv", mime="text/csv")
    with d2:
        st.download_button("Download research log (CSV)", data=research.to_csv(index=False), file_name="GreenSpec_Materials_Research_Log.csv", mime="text/csv")


elif page == "Regulatory guide":
    st.markdown("## Regulatory & standards guide")
    st.write("A curated starter reference for the project's initial construction-material scope. Use it to identify questions and sources to verify; it is not a legal opinion or automatic pass/fail compliance engine.")
    jurisdiction = st.selectbox("Jurisdiction", ["All", "United Arab Emirates", "European Union", "International"])
    subset = regulations if jurisdiction == "All" else regulations[regulations.jurisdiction.eq(jurisdiction)]
    st.caption(f"{len(subset)} reference entries · reviewed 8 December 2026")
    for _,reg in subset.iterrows():
        with st.expander(f"{reg.jurisdiction} · {reg.title}", expanded=False):
            st.markdown(f"<span class='pill'>{escape(reg.instrument_type)}</span> <span class='pill warn'>{escape(reg.review_status)}</span>", unsafe_allow_html=True)
            st.write(reg.summary)
            st.markdown("**Applicability**")
            st.write(reg.applicability)
            st.markdown("**Application checklist**")
            st.write(reg.app_checklist)
            st.warning(reg.scope_caveat)
            st.markdown(f"Source: [{reg.source_name}]({reg.source_url})")
    st.info("For a true compliance conclusion, confirm the latest consolidated legal text, product family, intended use, harmonised specifications, local authority rules and implementing decisions with a qualified compliance professional.")
    st.download_button("Download regulatory reference register (CSV)", data=regulations.to_csv(index=False), file_name="GreenSpec_Regulatory_Reference_Register.csv", mime="text/csv")


elif page == "Method & data":
    st.markdown("## Method, evidence & data quality")
    st.markdown("### Current provisional material index")
    st.latex(r"\text{Material Index} = \frac{C + R + E}{3} \times 10")
    st.write("C = carbon rating, R = recyclability rating, E = energy rating. Each rating must be numeric from 1 to 10; higher is better. The three inputs receive equal one-third weight. The result is rounded to one decimal and ranges from 10 to 100.")
    st.warning("This is the provisional scoring rule supplied by Data Science for integration testing. It is not a standardised LCA score and should not be interpreted as a measured carbon footprint or environmental certification.")
    t1,t2,t3 = st.columns(3)
    with t1: st.metric("All ratings = 1", "10.0/100")
    with t2: st.metric("All ratings = 10", "100.0/100")
    with t3: st.metric("Any rating missing", "Score pending")
    st.markdown("### Evidence status");
    status_summary = materials.groupby("data_status").size().reset_index(name="Rows")
    status_summary["Status"] = status_summary.data_status.apply(data_status_label)
    st.dataframe(status_summary[["Status","Rows"]],use_container_width=True,hide_index=True)
    st.markdown("### Research log")
    st.write("The three concrete raw-data rows are reproduced from the CSV handoff. They carry UK geography, cradle-to-gate scope and a 2011 reference year. Water, waste and recyclability values are blank. The remaining 12 catalogue entries are placeholders for research collection, not researched or verified measurements.")
    st.dataframe(research[["material_id","material","variant","embodied_carbon_kg_CO2_per_kg","embodied_energy_MJ_per_kg","life_cycle_boundary","geography","reference_year","data_status","engineering_review_status"]],use_container_width=True,hide_index=True)
    st.markdown("### Data rules enforced in this build")
    rules = [
        "Missing ratings are treated as unknown and produce Score pending; they are never replaced with zero.",
        "Ratings outside 1–10 or non-numeric values are rejected at data load / calculation.",
        "Raw kg CO₂/kg and MJ/kg figures are displayed separately and are not automatically translated into 1–10 ratings.",
        "Data status distinguishes synthetic demo ratings from research-pending entries.",
        "Comparisons require matching declared unit, geography, reference year, product specification and life-cycle boundary.",
        "Engineering review is required before substituting construction materials or mix designs.",
    ]
    for item in rules: st.markdown(f"- {item}")
    st.markdown("### Standards and source basis")
    st.write("The regulatory guide includes official UAE legislation and Dubai Municipality material, the EU Construction Products Regulation, and international LCA / EPD references. ISO 14040 and ISO 14044 are methodological standards; ISO 14025:2026 is the current EPD standard edition. EN 15804-aligned product category rules can help structure construction-product EPD comparisons.")
    st.download_button("Download all active material data (CSV)",data=materials.drop(columns=["display_name","score"],errors="ignore").to_csv(index=False),file_name="materials.csv",mime="text/csv")
    st.download_button("Download data notes (Markdown)",data=(ROOT/"SOURCES_AND_DATA_NOTES.md").read_text(encoding="utf-8"),file_name="SOURCES_AND_DATA_NOTES.md",mime="text/markdown")

st.divider()
st.markdown("<div style='display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap;color:#839087;font-size:.76rem'><span>GREEN­SPEC AI · Preliminary decision support</span><span>Evidence first · Engineering review always</span></div>", unsafe_allow_html=True)
