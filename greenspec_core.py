"""Core data and scoring utilities for GreenSpec AI.

The scoring rule intentionally implements the Data Science handoff exactly:
three 1-10 ratings, equal weight, average * 10, one decimal place.
Raw life-cycle data are never converted automatically into these ratings.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
import math
import pandas as pd

RATING_COLUMNS = ("carbon_score", "recyclability_score", "energy_score")
RATING_EVIDENCE_FIELDS = ("rating_source", "rating_method", "rating_reviewed_by", "rating_review_date", "rating_geography", "rating_reference_year", "rating_boundary")
REQUIRED_COLUMNS = {"material_id", "material", *RATING_COLUMNS, "data_status"}


def load_materials(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Materials file not found: {path}")
    df = pd.read_csv(path)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"materials.csv is missing columns: {', '.join(sorted(missing))}")
    if df.empty:
        raise ValueError("materials.csv contains no rows")
    if df["material_id"].isna().any() or df["material_id"].astype(str).str.strip().eq("").any():
        raise ValueError("Every material must have a unique non-empty material_id")
    if df["material_id"].astype(str).duplicated().any():
        raise ValueError("material_id values must be unique")
    if df["material"].isna().any() or df["material"].astype(str).str.strip().eq("").any():
        raise ValueError("Every row must have a material name")

    for col in RATING_COLUMNS:
        original = df[col]
        df[col] = pd.to_numeric(original, errors="coerce")
        invalid = (original.notna() & df[col].isna() & original.astype(str).str.strip().ne("")) | (df[col].notna() & ~df[col].between(1, 10))
        if invalid.any():
            rows = ", ".join(str(i + 2) for i in df.index[invalid])
            raise ValueError(f"{col} must be between 1 and 10 (CSV row(s): {rows})")

    df["data_status"] = df["data_status"].fillna("research_pending").astype(str).str.strip().str.lower()
    return df


def calculate_score(carbon: Any, recyclability: Any, energy: Any) -> float | None:
    """Return the provisional 10-100 material index or None if an input is missing."""
    values = [carbon, recyclability, energy]
    cleaned: list[float] = []
    for value in values:
        if value is None or pd.isna(value):
            return None
        try:
            number = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("Each rating must be numeric and between 1 and 10") from exc
        if not math.isfinite(number) or number < 1 or number > 10:
            raise ValueError("Each rating must be between 1 and 10 inclusive")
        cleaned.append(number)
    return round(sum(cleaned) / 3 * 10, 1)


def rating_evidence(row):
    """Return provenance only for team-approved ratings with documented evidence.

    This is an administrative gate, not independent scientific validation.
    """
    if str(row.get("data_status", "")).strip().lower() != "verified":
        return None
    evidence = {}
    for key in RATING_EVIDENCE_FIELDS:
        value = row.get(key)
        if value is None or pd.isna(value) or not str(value).strip():
            return None
        if str(value).strip().lower() in {"pending", "unknown", "n/a", "none", "not supplied", "demo", "synthetic", "unavailable"}:
            return None
        evidence[key] = str(value).strip()
    return evidence


def approved_ratings(row):
    """Never expose synthetic, provisional or undocumented numerical ratings."""
    if rating_evidence(row) is None:
        return (None, None, None)
    values = []
    for col in RATING_COLUMNS:
        value = row.get(col)
        if value is None or pd.isna(value):
            values.append(None)
        else:
            number = float(value)
            if not math.isfinite(number) or not 1 <= number <= 10:
                raise ValueError("Approved ratings must be within 1–10")
            values.append(number)
    return tuple(values)


def score_material(row: pd.Series | dict[str, Any]) -> float | None:
    return calculate_score(*approved_ratings(row))


def data_status_label(status: str) -> str:
    labels = {
        "demo_only": "Legacy demo inputs — excluded",
        "verified": "Team-verified ratings",
        "research_pending": "Research pending",
        "published_reference_team_review_pending": "Published reference — team review pending",
        "provisional": "Provisional — review required",
    }
    return labels.get(str(status).strip().lower(), str(status).replace("_", " ").title())


def rule_based_suggestions(material: str, process: str, product: str) -> list[dict[str, str]]:
    """Transparent non-LLM suggestions used when no live Gemini API is configured."""
    text = f"{material} {process} {product}".lower()
    suggestions: list[dict[str, str]] = []

    if any(k in text for k in ("concrete", "cement", "mortar", "block", "paving")):
        suggestions.extend([
            {
                "title": "Evaluate lower-clinker binder options",
                "why": "For suitable concrete mixes, assess supplementary cementitious materials such as GGBS or PFA where locally available and permitted by the applicable mix specification.",
                "check": "Confirm local supply, mix design, strength development, curing, durability exposure class and applicable product standards. Do not assume historical reference values prove a benefit for your project.",
            },
            {
                "title": "Assess recycled aggregate content",
                "why": "A controlled proportion of recycled aggregate may reduce demand for virgin aggregate and divert suitable material from disposal.",
                "check": "Check aggregate grading, contamination, absorption, water demand, strength and the relevant concrete specification before substitution.",
            },
        ])
    elif any(k in text for k in ("steel", "metal", "aluminium", "aluminum")):
        suggestions.extend([
            {
                "title": "Request recycled-content and production-route evidence",
                "why": "Compare supplier-specific environmental product declarations and recycled-content claims rather than assuming all products within a metal family are equivalent.",
                "check": "Compare functional performance, alloy/grade, recycled-content evidence, electricity mix, fabrication loss and end-of-life route using the same declared unit and life-cycle boundary.",
            },
            {
                "title": "Design for material efficiency and recovery",
                "why": "Reducing over-specification, offcuts and mixed-material assemblies can support lower material demand and easier recovery.",
                "check": "Engineering must confirm structural capacity, corrosion protection, joining method, fire requirements and service life.",
            },
        ])
    elif any(k in text for k in ("timber", "wood", "clt", "glulam")):
        suggestions.extend([
            {
                "title": "Check responsible sourcing and verified EPDs",
                "why": "Compare traceable sourcing, product-specific EPDs and durability information; stored biogenic carbon alone is not a complete product comparison.",
                "check": "Review forestry-chain evidence, treatment chemicals, moisture protection, fire/acoustic performance, service life and end-of-life assumptions.",
            },
            {
                "title": "Design for durability, repair and disassembly",
                "why": "Long service life and recoverable connections can improve resource efficiency across the building life cycle.",
                "check": "Check structural design, moisture exposure, maintenance, connection details and realistic reuse pathways.",
            },
        ])
    elif any(k in text for k in ("glass", "glazing")):
        suggestions.extend([
            {
                "title": "Compare glazing performance over the building life cycle",
                "why": "Material impacts should be assessed together with thermal, daylight, solar-control and operational-energy performance.",
                "check": "Use the same functional performance (U-value, solar factor, light transmission), pane build-up, frame assumptions and service life.",
            },
            {
                "title": "Investigate recycled cullet and recoverability",
                "why": "Supplier-specific recycled-content and take-back information may support a more circular glass specification.",
                "check": "Check product availability, quality limits, coatings, laminated/insulated assemblies and local collection infrastructure.",
            },
        ])
    elif any(k in text for k in ("brick", "masonry", "aac", "stone")):
        suggestions.extend([
            {
                "title": "Compare alternatives on a functional basis",
                "why": "Compare wall systems by the required structural, thermal, acoustic and fire performance rather than per-kilogram figures alone.",
                "check": "Include thickness, mortar, finishes, transport, installation, maintenance and service life in the functional unit.",
            },
            {
                "title": "Check local sourcing and construction waste",
                "why": "Local availability, breakage rates, modular design and reuse potential can affect overall resource demand.",
                "check": "Obtain project-specific transport distances, wastage rates, supplier EPDs and technical approvals.",
            },
        ])
    else:
        suggestions.extend([
            {
                "title": "Obtain a product-specific environmental declaration",
                "why": "Use a current EPD or equivalent verified life-cycle source with clearly stated declared unit and system boundary.",
                "check": "Ensure product, manufacturing location, reference period, declared unit, PCR and life-cycle modules match the proposed comparison.",
            },
            {
                "title": "Assess durability and end-of-life design",
                "why": "Service life, repairability, separability and realistic recovery routes influence whole-life resource efficiency.",
                "check": "Validate functional performance, maintenance, safety and local recovery infrastructure with a qualified engineer.",
            },
        ])
    return suggestions


def load_regulations(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path).fillna("")
    required = {"jurisdiction", "title", "instrument_type", "summary", "applicability", "source_url", "source_name"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"regulations.csv is missing columns: {', '.join(sorted(missing))}")
    return df
