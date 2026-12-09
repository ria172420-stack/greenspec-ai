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
    score_material,
    approved_ratings,
    rating_evidence,
    data_status_label,
    rule_based_suggestions,
)
from greenspec_ai import (DEFAULT_GEMINI_MODEL, REQUEST_TIMEOUT, generate_gemini_text,
    classify_error, input_snapshot, fingerprint, invalidate_changed, request_recommendations)

from greenspec_assessment import build_assessment, build_pdf_report, regulatory_subset
from greenspec_scoring import screening, WATER_ROUTES, RECOVERY_ROUTES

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
def get_materials(data_revision):
    return load_materials(MATERIALS_FILE)


@st.cache_data(show_spinner=False)
def get_research(data_revision):
    return pd.read_csv(RESEARCH_FILE).fillna("")


@st.cache_data(show_spinner=False)
def get_regulations(data_revision):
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
    return "" if key in ("paste-your-own-gemini-api-key-here", "your-real-gemini-api-key") else key


def find_gemini_model():
    """Allow deployment configuration while keeping a current default model."""
    model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
    try:
        secret_model = st.secrets.get("GEMINI_MODEL", model)
        if isinstance(secret_model, str) and secret_model.strip():
            model = secret_model.strip()
    except Exception:
        pass
    return (model or DEFAULT_GEMINI_MODEL).removeprefix("models/")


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
    if status in ("demo_only", "published_reference_team_review_pending"):
        return '<span class="pill warn">Reference data · estimate only</span>'
    if status == "verified":
        return '<span class="pill">Team-verified</span>'
    return '<span class="pill warn">Research pending</span>'


# --------- LOAD DATA ---------
try:
    import hashlib
    data_revision = hashlib.sha256(b"".join(path.read_bytes() for path in (MATERIALS_FILE, RESEARCH_FILE, REGULATIONS_FILE, ROOT / "greenspec_scoring.py"))).hexdigest()
    materials = get_materials(data_revision)
    regulations = get_regulations(data_revision)
    research = get_research(data_revision)
except Exception as exc:
    st.error(f"The application could not load its data: {exc}")
    st.stop()

materials["display_name"] = materials.apply(lambda r: f"{r['material']} — {r['variant']}", axis=1)
materials["score"] = materials.apply(lambda row: screening(row)["score"], axis=1)
# Also mask any future unapproved values in the downloadable active catalogue.
materials[list(RATING_COLUMNS)] = pd.DataFrame([approved_ratings(row) for _, row in materials.iterrows()], columns=RATING_COLUMNS, index=materials.index)
key_available = bool(find_api_key())
active_model = find_gemini_model()
# Reset connection status if deployment credentials/model change; never store the key itself.
import hashlib
config_id = hashlib.sha256((find_api_key() + "\0" + active_model).encode()).hexdigest()
if st.session_state.get("gemini_config_id") != config_id:
    st.session_state["gemini_config_id"] = config_id
    st.session_state.pop("gemini_status", None)
    st.session_state.pop("last_result", None)

# --------- SIDEBAR ---------
with st.sidebar:
    st.markdown("<div style='font-family:Manrope;font-size:1.35rem;font-weight:800;letter-spacing:-.04em'>🌿 GreenSpec <span style='color:#d9f27b'>AI</span></div>", unsafe_allow_html=True)
    st.caption("Sustainable Design Studio")
    st.divider()
    page = st.radio("WORKSPACE", ["Overview", "Assess a product", "Material explorer", "Regulatory guide", "Method & data"], label_visibility="visible")
    st.divider()
    st.markdown("<div class='smallcaps' style='color:#b8d5c2'>SYSTEM STATUS</div>", unsafe_allow_html=True)
    status = st.session_state.get("gemini_status")
    st.caption(f"Model: {active_model}")
    if key_available:
        st.caption("API key configured · not proof of connection")
        if status:
            label, message = status
            (st.success if label in ("Connection successfully tested", "Gemini request successful") else st.warning)(label)
            st.caption(message)
        else:
            st.info("Connection not yet tested")
        if st.button("Test Gemini connection", use_container_width=True, key="test_gemini_connection"):
            with st.spinner("Testing a real Gemini text request…"):
                try:
                    generate_gemini_text("Reply with a short confirmation: GreenSpec connection OK.", find_api_key(), model=active_model, timeout_seconds=30, max_output_tokens=128)
                    st.session_state["gemini_status"] = ("Connection successfully tested", "Google returned text. Future requests may still fail.")
                except Exception as exc:
                    issue = classify_error(exc)
                    st.session_state["gemini_status"] = (issue.status, issue.message)
            st.rerun()
    else:
        st.caption("API key not configured. Local guidance remains available.")
    st.markdown(f"📊 **Estimated indices** · {int(materials.score.notna().sum())} rows")
    st.markdown(f"📖 **Reference-only entries** · {int(materials.data_status.eq('published_reference_team_review_pending').sum())} rows")
    st.markdown(f"📚 **Research pending** · {int((materials.data_status=='research_pending').sum())} rows")
    st.divider()
    st.caption(f"Build data reviewed: {APP_DATE}\n\nInitial scope: construction and building materials")
    st.caption("Prototype decision support · not certification")


# Preserve the assessment widgets across workspace navigation without sharing across sessions.
if page != "Assess a product":
    for widget_key in ("assessment_product", "assessment_market", "assessment_use", "assessment_material", "assessment_process", "assessment_goals", "assessment_context", "assessment_live", "assessment_custom", "assessment_water_route", "assessment_recovery_route"):
        if widget_key in st.session_state:
            st.session_state[widget_key] = st.session_state[widget_key]

if page == "Overview":
    hero()
    pending_count = int(materials.data_status.ne("verified").sum())
    scored_count = int(materials.data_status.eq("verified").sum())
    c1,c2,c3,c4 = st.columns(4)
    with c1: kpi("Material entries", len(materials), "Starter construction-material catalogue")
    with c2: kpi("Screening indices", len(materials), "All catalogue entries")
    with c3: kpi("Not team-verified", pending_count, "Use estimated screening only")
    with c4: kpi("Guidance records", len(regulations), "UAE · EU · International standards")

    st.write("")
    left,right = st.columns([1.15,.85], gap="large")
    with left:
        st.markdown('<div class="panel"><div class="panel-title">Explore the starter materials portfolio</div><div class="muted">Material entries are grouped by construction-material family. Every entry has a four-indicator screening estimate, with evidence limitations shown.</div></div>', unsafe_allow_html=True)
        cat_counts = materials.groupby("category").size().reset_index(name="Entries")
        fig = px.bar(cat_counts, x="Entries", y="category", orientation="h", text="Entries", color="category", color_discrete_sequence=["#2c7656","#82a95d","#b0c984","#4f8f84","#93b8aa"])
        fig.update_layout(showlegend=False, height=310, margin=dict(l=8,r=8,t=15,b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#355448"), yaxis_title="", xaxis_title="Catalogue entries")
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.markdown('<div class="panel"><div class="panel-title">Data readiness</div><div class="muted">Where the data currently stands</div></div>', unsafe_allow_html=True)
        reference_pending = int(materials.data_status.eq("published_reference_team_review_pending").sum())
        readiness = pd.DataFrame({"Status":["Reference only","Proxy references","Team-reviewed source rows"],"Rows":[reference_pending,pending_count-reference_pending,scored_count]})
        fig2 = px.pie(readiness, names="Status", values="Rows", hole=.66, color="Status", color_discrete_map={"Reference only":"#d6a447","Proxy references":"#87a99a","Team-reviewed source rows":"#28664d"})
        fig2.update_layout(height=260, margin=dict(l=4,r=4,t=5,b=5), paper_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h",y=-.08), font=dict(color="#355448"))
        st.plotly_chart(fig2, use_container_width=True)
        st.info("The index combines published historical references and explicit proxy rubrics. It is an estimate, not a current UAE measurement.")

    st.markdown("### Suggested workflow")
    steps = st.columns(4)
    workflow = [("01", "Choose a material", "Search the starter catalogue and review technical notes."),("02", "Check the evidence", "Inspect data status, units, geography and life-cycle boundary."),("03", "Run the assessment", "See the provisional index and improvement prompts."),("04", "Export & validate", "Download a report and send open checks to the project team.")]
    for col,(num,title,desc) in zip(steps,workflow):
        with col:
            st.markdown(f'<div class="panel"><div class="smallcaps">STEP {num}</div><div class="panel-title">{title}</div><div class="muted">{desc}</div></div>', unsafe_allow_html=True)


elif page == "Assess a product":
    st.markdown("## Product assessment")
    st.markdown("Describe the product and choose a material entry. GreenSpec will combine the available score inputs, raw reference data, technical prompts and jurisdiction guidance.")
    a,b = st.columns(2)
    with a:
        product = st.text_input("Product / component name", placeholder="e.g. External wall panel", key="assessment_product")
        market = st.selectbox("Target market / project location", ["UAE — Dubai", "UAE — Other emirate", "European Union", "International / exploratory"], key="assessment_market")
        product_use = st.selectbox("Intended application", ["Building structure", "External wall / façade", "Internal wall / partition", "Flooring / paving", "Roofing", "Glazing", "Other building component"], key="assessment_use")
    with b:
        selected_label = st.selectbox("Main material / variant (or closest analog for a custom material)", materials.display_name.tolist(), key="assessment_material")
        custom_material = st.text_input("Custom material name (optional)", key="assessment_custom", help="If not listed, enter the name and choose the closest comparable material above. The result is explicitly an analog estimate.")
        process = st.text_input("Manufacturing / construction process", placeholder="e.g. batching, casting, curing", key="assessment_process")
        goal = st.multiselect("Improvement priorities", ["Lower embodied carbon", "Improve recyclability / recovery", "Reduce energy use", "Reduce water use", "Reduce construction waste", "Improve durability / service life"], default=["Lower embodied carbon", "Improve recyclability / recovery"], key="assessment_goals")
    with st.expander("Refine screening assumptions (optional)"):
        water_route = st.selectbox("Water-use process", list(WATER_ROUTES), key="assessment_water_route")
        recovery_route = st.selectbox("End-of-life recovery route", list(RECOVERY_ROUTES), key="assessment_recovery_route")
        st.caption("These are assumptions for qualitative screening, not measured consumption or recycling rates.")
    context = st.text_area("Additional design context (optional)", placeholder="Location, product performance requirements, specification, supply constraints...", height=85, key="assessment_context")
    live_ai = st.checkbox("Use live Gemini AI when an API key is configured", value=True, key="assessment_live", help="Without a Gemini API key, GreenSpec uses transparent local rule-based guidance. Google may use free-tier prompts to improve its products, so do not enter personal or confidential information.")
    submitted = st.button("🌱 Analyse this design", type="primary", use_container_width=True)
    snapshot = input_snapshot(product, market, product_use, selected_label, process, goal, context, live_ai)
    snapshot.update(data_revision=data_revision, custom_material=custom_material.strip(), water_route=water_route, recovery_route=recovery_route)
    assessment_id = fingerprint(snapshot)
    if invalidate_changed(st.session_state, snapshot):
        st.info("Product details changed. Analyse this design again to refresh your assessment and recommendations.")

    if submitted:
        if not product.strip() or not process.strip():
            st.error("Please enter a product name and manufacturing / construction process.")
        else:
            material_id = materials[materials.display_name.eq(selected_label)].iloc[0].material_id
            result = build_assessment(materials, regulations, material_id, snapshot, assessment_id)
            if "last_result" not in st.session_state:
                st.session_state["last_result"] = result

    if "last_result" in st.session_state:
        result = st.session_state["last_result"]
        st.divider()
        st.markdown("### Your design snapshot")
        st.markdown(f"**{escape(result['product'])}** · {escape(result['material'])} — {escape(result['variant'])}")
        st.caption(f"{result['market']} · {result['product_use']} · {result['process']} | Priorities: {', '.join(result['goal']) or 'None selected'}")
        st.caption(result["rating_status"])
        st.info("Estimated sustainability screening · 1–10 per indicator, higher is better. Carbon and energy use reference factors; water and recyclability are qualitative proxies, not measured consumption or recycling rates.")
        with st.expander("Rating methodology and provenance", expanded=False):
            st.write(result["scoring_method"])
            for field, evidence in result["rating_evidence"].items():
                st.markdown(f"**{field.title()}**")
                for key, value in evidence.items():
                    st.write(f"{key.replace('_', ' ').title()}: {value}")
        metric_cols = [*st.columns(3), *st.columns(3)]
        metric_values = [
            ("Overall sustainability score", f"{result['score']:.1f}/100"),
            ("Carbon impact (estimated)", f"{result['carbon']:.1f}/10"),
            ("Recyclability (proxy)", f"{result['recyclability']:.1f}/10"),
            ("Energy efficiency (estimated)", f"{result['energy']:.1f}/10"),
            ("Water consumption (proxy)", f"{result['water']:.1f}/10"),
            ("Waste reference", f"{result['raw_waste']} kg/kg" if result["raw_waste"] is not None else "Not measured"),
        ]
        for col,(label,value) in zip(metric_cols,metric_values):
            with col:
                st.metric(label,value)

        pleft,pright = st.columns([1,1], gap="large")
        with pleft:
            st.markdown("#### Indicator profile")
            indicator_values = pd.DataFrame({"Indicator":["Carbon","Recyclability","Energy","Water"],"Rating":[result["carbon"],result["recyclability"],result["energy"],result["water"]]})
            fig = go.Figure(go.Scatterpolar(r=indicator_values.Rating.tolist(), theta=indicator_values.Indicator.tolist(), fill="toself", line=dict(color="#2b7959",width=3), fillcolor="rgba(109,166,124,.25)"))
            fig.update_layout(polar=dict(radialaxis=dict(visible=True,range=[0,10],tickfont=dict(color="#698174")), angularaxis=dict(tickfont=dict(color="#355448"))), showlegend=False, height=300, margin=dict(l=35,r=35,t=30,b=25), paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig,use_container_width=True)
            st.caption("Index = (C + R + E + W) / 4 × 10. Four equally weighted estimates; not a measured footprint.")
        with pright:
            st.markdown("#### Available raw reference data")
            st.caption(result["raw_data_status"])
            if all(result[k] is None for k in ("raw_carbon", "raw_energy", "raw_water", "raw_waste")):
                st.info("No product-specific raw measurements supplied. The screening score uses the disclosed historical material analog.")
            else:
                st.metric("Embodied carbon reference", f"{result['raw_carbon']} kg CO₂/kg" if result["raw_carbon"] is not None else "Not supplied")
                st.metric("Embodied energy reference", f"{result['raw_energy']} MJ/kg" if result["raw_energy"] is not None else "Not supplied")
                st.metric("Water consumption reference", f"{result['raw_water']} L/kg" if result["raw_water"] is not None else "Not supplied")
                st.metric("Waste generation reference", f"{result['raw_waste']} kg/kg" if result["raw_waste"] is not None else "Not supplied")
                st.caption(f"{result['raw_scope']}. Supplied source: {result['source']}. Reference values are not automatically representative of the selected product or current UAE conditions; compare only with equivalent specifications, declared units, geography, year and scope.")
                if result.get("source_url"):
                    st.markdown(f"[Open source reference]({result['source_url']})")

            st.caption("Measured recyclability and water consumption are not inferred from proxy ratings.")

        st.markdown("#### Improvement ideas")
        st.caption(f"For {result['product']} · {result['material']} — {result['variant']} · {result['product_use']}")
        if result.get("live_ai_requested") and key_available:
            if result.get("gemini_generated") and result.get("recommendation_id") == assessment_id:
                st.success(f"Live recommendations · {result['ai_source']}")
                st.markdown(result["ai_text"], unsafe_allow_html=False)
                with st.expander("Local rule-based guidance (not AI-generated)"):
                    st.write(result["local_text"])
            else:
                st.info("The assessment is ready. Generate recommendations separately using the current design inputs.")
                if result.get("gemini_failed"):
                    st.warning(result.get("ai_error", "Gemini did not complete the request."))
                label = "Retry Gemini recommendations" if result.get("gemini_failed") else "✨ Generate Gemini recommendations"
                if st.button(label, type="primary", key=f"gemini_{assessment_id}_{result.get('ai_attempt', 0)}"):
                    with st.spinner(f"Gemini is analysing {result['product']} and its selected material (up to about {int(REQUEST_TIMEOUT)} seconds)…"):
                        updated, issue = request_recommendations(result, find_api_key(), active_model)
                        if st.session_state.get("last_result", {}).get("assessment_id") == assessment_id:
                            st.session_state["last_result"] = updated
                        if issue:
                            st.session_state["gemini_status"] = (issue.status, issue.message)
                    st.rerun()
                st.markdown("**Local guidance — not AI-generated**")
                st.write(result["local_text"])
        else:
            st.caption("Live Gemini is not configured or was not requested.")
            st.markdown("**Local guidance — not AI-generated**")
            st.write(result["local_text"])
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
    st.write("Search the construction-material starter catalogue, inspect evidence status and compare up to four entries. All catalogue entries have estimated screening indices; source status remains separate.")
    qcol, ccol, scol = st.columns([1.5,1,1])
    with qcol: search = st.text_input("Search materials", placeholder="Search steel, concrete, timber…")
    with ccol: category = st.selectbox("Material family", ["All"] + sorted(materials.category.unique().tolist()))
    with scol: status_filter = st.selectbox("Data status", ["All", "Reference only", "Proxy reference", "Team-reviewed source"])
    shown = materials.copy()
    if search:
        mask = shown[["material","variant","category","description"]].astype(str).agg(" ".join,axis=1).str.contains(search,case=False,na=False)
        shown = shown[mask]
    if category != "All": shown = shown[shown.category.eq(category)]
    if status_filter == "Reference only": shown = shown[shown.data_status.eq("published_reference_team_review_pending")]
    if status_filter == "Proxy reference": shown = shown[shown.data_status.eq("research_pending")]
    if status_filter == "Team-reviewed source": shown = shown[shown.data_status.eq("verified")]
    st.caption(f"Showing {len(shown)} of {len(materials)} material entries")
    display = shown[["material_id","category","material","variant","score","data_status","carbon_kg_co2_per_kg","energy_mj_per_kg","water_l_per_kg","waste_kg_per_kg","geography","life_cycle_boundary","reference_year","raw_data_status"]].copy()
    display["score"] = display.score.apply(lambda x: f"{x:.1f}/100 (estimated)")
    display["data_status"] = display.data_status.apply(data_status_label)
    display = display.rename(columns={"material_id":"ID","category":"Family","material":"Material","variant":"Variant","score":"Estimated index","data_status":"Data status","carbon_kg_co2_per_kg":"kg CO₂/kg","energy_mj_per_kg":"MJ/kg","water_l_per_kg":"Water L/kg","waste_kg_per_kg":"Waste kg/kg","geography":"Geography","life_cycle_boundary":"Boundary","reference_year":"Year","raw_data_status":"Raw evidence status"})
    st.dataframe(display.astype(object).where(pd.notna(display), "Not measured / supplied").astype(str), use_container_width=True, hide_index=True)

    st.markdown("### Compare materials")
    options = materials.display_name.tolist()
    chosen = st.multiselect("Select up to four materials", options, default=options[:3], max_selections=4)
    compare = materials[materials.display_name.isin(chosen)].copy()
    if not compare.empty:
        scorechart = compare[compare.score.notna()][["display_name","score"]].rename(columns={"display_name":"Material","score":"Estimated index"}).copy()
        if not scorechart.empty:
            fig = px.bar(scorechart, x="Estimated index", y="Material", orientation="h", color="Estimated index", color_continuous_scale=["#e8dba9","#93b98c","#28664d"], range_color=[0,100])
            fig.update_layout(height=max(250, 65*len(scorechart)), margin=dict(l=5,r=5,t=15,b=5), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False, xaxis_range=[0,100])
            st.plotly_chart(fig,use_container_width=True)
        else:
            st.info("Choose materials to compare screening estimates.")
        if compare.score.isna().any():
            st.caption("Only comparable screening assumptions should be compared.")
        st.markdown("#### Reference indicators (not a ranking)")
        ref_table = compare[["display_name", "carbon_kg_co2_per_kg", "energy_mj_per_kg", "geography", "reference_year", "life_cycle_boundary", "raw_data_status"]].rename(columns={"display_name":"Material", "carbon_kg_co2_per_kg":"kg CO₂/kg", "energy_mj_per_kg":"MJ/kg", "geography":"Geography", "reference_year":"Year", "life_cycle_boundary":"Boundary", "raw_data_status":"Evidence status"})
        st.dataframe(ref_table.astype(object).where(pd.notna(ref_table), "Not measured / supplied").astype(str), hide_index=True, use_container_width=True)
        st.caption("Do not interpret these raw figures as a ranking: functional performance, geography, age and scope must be comparable.")
        for _,r in compare.iterrows():
            with st.expander(f"{r.material} — {r.variant}"):
                st.write(r.description)
                st.caption(screening(r)["rating_status"])
                for field, evidence in screening(r)["rating_evidence"].items():
                    st.write(f"{field.title()}: {evidence['basis']} — {evidence['reference']}")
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
    st.markdown("### Estimated screening index (v2)")
    st.latex(r"\text{Index} = \frac{C + R + E + W}{4} \times 10")
    st.write("Four equally weighted 1–10 ratings, higher is better. Carbon and energy use a fixed log scale: carbon 0.05–20 kg CO2/kg; energy 0.5–200 MJ/kg. Values outside these anchors are clipped. These are project-defined screening anchors, not standard or regulatory thresholds.")
    st.write("Recovery: 2 difficult, 5 conditional/downcycling, 8 established/separable. Water: 3 incorporated/curing, 5 wet processing/cooling/washing, 8 predominantly dry fabrication. These are ordinal proxies, not measured percentages or litres. Default routes are assumptions; users can refine them.")
    st.warning("This is a preliminary estimate, not a certified LCA or approved scientific scoring method. Historic per-kg references do not establish performance for a functional unit or current UAE production.")
    t1,t2,t3 = st.columns(3)
    with t1: st.metric("All ratings = 1", "10.0/100")
    with t2: st.metric("All ratings = 10", "100.0/100")
    with t3: st.metric("Each indicator weight", "25%")
    st.markdown("### Evidence status");
    status_summary = materials.groupby("data_status").size().reset_index(name="Rows")
    status_summary["Status"] = status_summary.data_status.apply(data_status_label)
    st.dataframe(status_summary[["Status","Rows"]],use_container_width=True,hide_index=True)
    st.markdown("### Research log")
    st.write("The supplied concrete reference rows carry UK geography, cradle-to-gate scope and a 2011 reference year. The initial handoff has no water, waste or measured recyclability values. Check each row’s source and review status before using it; historical references are not automatically representative of current UAE production.")
    st.dataframe(research[["material_id","material","variant","embodied_carbon_kg_CO2_per_kg","embodied_energy_MJ_per_kg","life_cycle_boundary","geography","reference_year","data_status","engineering_review_status"]],use_container_width=True,hide_index=True)
    st.markdown("### Data rules enforced in this build")
    rules = [
        "Missing raw factors use a documented material-family analog, not zero or random values.",
        "Ratings outside 1–10 or non-numeric values are rejected at data load / calculation.",
        "Raw reference figures remain separate from their derived log-scale screening scores.",
        "Legacy three-indicator approved ratings are not silently mixed into the new four-indicator rubric.",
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
