"""
FairSight — Fairness Metrics Router
GET /api/fairness-metrics?protected_attr=race → detailed fairness breakdown
"""
from fastapi import APIRouter, Query

from services.data_service import get_dataset
from services.fairness_engine import (
    compute_disparate_impact,
    compute_equal_opportunity_gap,
    compute_calibration_gap,
    compute_scatter_data,
)
from models.schemas import FairnessMetricsResponse

router = APIRouter(prefix="/api", tags=["Fairness Metrics"])


@router.get("/fairness-metrics", response_model=FairnessMetricsResponse)
async def get_fairness_metrics(
    protected_attr: str = Query(
        default="race",
        description="Protected attribute to evaluate: gender, race, age, disability"
    ),
    decision_type: str = Query(
        default="decision",
        description="Column name for the decision outcome"
    ),
):
    """
    Compute and return detailed fairness metrics for a specific protected attribute.
    
    Returns:
    - Disparate impact ratio with 4/5ths rule evaluation
    - Equal opportunity gap (TPR parity)
    - Calibration gap (prediction-reality alignment)
    - Scatter plot data (predicted vs actual qualifications)
    - Per-group breakdown
    """
    df = get_dataset()

    if protected_attr not in df.columns:
        protected_attr = "race"

    if decision_type not in df.columns:
        decision_type = "decision"

    # ── Compute all three metrics ─────────────────────────────────────────
    di_result = compute_disparate_impact(df, protected_attr, decision_type)
    eo_result = compute_equal_opportunity_gap(df, protected_attr, decision_type)
    cal_result = compute_calibration_gap(df, protected_attr)
    scatter = compute_scatter_data(df, protected_attr)

    # ── Per-group details ─────────────────────────────────────────────────
    group_details = []
    for group in sorted(df[protected_attr].unique()):
        mask = df[protected_attr] == group
        group_details.append({
            "group": str(group),
            "value": round(float(df.loc[mask, decision_type].mean()), 3),
            "sample_size": int(mask.sum()),
        })

    # ── Description ───────────────────────────────────────────────────────
    description = (
        f"Fairness analysis for '{protected_attr}' across {len(group_details)} groups. "
        f"Reference group (highest approval): {di_result.get('reference_group', 'N/A')}. "
    )

    if di_result["ratio"] < 0.80:
        description += "⚠️ The 4/5ths rule is violated — this may indicate illegal discrimination. "
    if eo_result["gap"] > 0.10:
        description += "Qualified individuals face significantly unequal treatment across groups. "
    if cal_result["gap"] > 0.08:
        description += "Model predictions are not equally calibrated across groups."

    return FairnessMetricsResponse(
        protected_attribute=protected_attr,
        disparate_impact=di_result["ratio"],
        disparate_impact_status=di_result["status"].value,
        equal_opportunity_gap=eo_result["gap"],
        equal_opportunity_status=eo_result["status"].value,
        calibration_gap=cal_result["gap"],
        calibration_status=cal_result["status"].value,
        group_details=group_details,
        scatter_data=scatter,
        reference_group=di_result.get("reference_group", ""),
        description=description,
    )
