"""
FairSight — Overview Router
GET /api/overview → at-a-glance fairness scorecard
"""
from fastapi import APIRouter

from services.data_service import get_dataset
from services.fairness_engine import (
    compute_disparate_impact,
    compute_equal_opportunity_gap,
    compute_calibration_gap,
    compute_overall_fairness_score,
    get_metric_status_label,
)
from services.proxy_detector import get_heatmap_data, detect_proxy_variables
from config import PROTECTED_ATTRIBUTES, FEATURE_COLUMNS
from models.schemas import OverviewResponse

router = APIRouter(prefix="/api", tags=["Overview"])


@router.get("/overview", response_model=OverviewResponse)
async def get_overview():
    """
    Return the at-a-glance fairness scorecard:
    - Overall fairness score (0–100)
    - Disparate impact ratio
    - Groups analyzed
    - Flagged features / proxy variables
    - Approval rates by demographic group
    - Model fairness scores (DI, EO, Calibration)
    - Dataset quality heatmap
    """
    df = get_dataset()

    available_attrs = [a for a in PROTECTED_ATTRIBUTES if a in df.columns]
    available_features = [f for f in FEATURE_COLUMNS if f in df.columns]

    # ── Collect all unique groups ─────────────────────────────────────────
    all_groups = set()
    for attr in available_attrs:
        all_groups.update(str(v) for v in df[attr].unique().tolist())

    # ── Primary metric: race (most common fairness evaluation) ────────────
    primary_attr = "race" if "race" in df.columns else available_attrs[0]

    di_result = compute_disparate_impact(df, primary_attr)
    eo_result = compute_equal_opportunity_gap(df, primary_attr)
    cal_result = compute_calibration_gap(df, primary_attr)

    overall_score = compute_overall_fairness_score(
        di_result["ratio"], eo_result["gap"], cal_result["gap"]
    )

    # ── Proxy detection ───────────────────────────────────────────────────
    proxies = detect_proxy_variables(df, available_features, available_attrs)
    flagged_features = len(set(p["feature"] for p in proxies))

    # ── Approval rates by demographic group ───────────────────────────────
    approval_rates = []
    for attr in available_attrs:
        for group in sorted(df[attr].unique()):
            mask = df[attr] == group
            rate = df.loc[mask, "decision"].mean()
            count = int(mask.sum())
            # Avoid duplicates if same group name across attributes
            if not any(ar["group"] == str(group) for ar in approval_rates):
                approval_rates.append({
                    "group": str(group),
                    "rate": round(float(rate), 3),
                    "count": count,
                })

    # ── Fairness scores ───────────────────────────────────────────────────
    di_score_value = round(min(100, max(0, (di_result["ratio"] / 1.0) * 100)), 1)
    eo_score_value = round(min(100, max(0, (1 - eo_result["gap"] / 0.30) * 100)), 1)
    cal_score_value = round(min(100, max(0, (1 - cal_result["gap"] / 0.30) * 100)), 1)

    fairness_scores = [
        {
            "metric": "Disparate impact",
            "score": di_score_value,
            "status": di_result["status"].value,
            "description": f"DI ratio of {di_result['ratio']:.2f} — {'below' if di_result['ratio'] < 0.80 else 'at or above'} the 4/5ths threshold",
        },
        {
            "metric": "Equal opportunity",
            "score": eo_score_value,
            "status": eo_result["status"].value,
            "description": f"EO gap of {eo_result['gap']:.1%} between best and worst performing groups",
        },
        {
            "metric": "Calibration",
            "score": cal_score_value,
            "status": cal_result["status"].value,
            "description": f"Calibration gap of {cal_result['gap']:.1%} across groups",
        },
    ]

    # ── Heatmap data ──────────────────────────────────────────────────────
    heatmap = get_heatmap_data(df, available_features, available_attrs)

    return OverviewResponse(
        overall_fairness_score=overall_score,
        disparate_impact_ratio=di_result["ratio"],
        groups_analyzed=len(all_groups),
        group_names=sorted(all_groups),
        flagged_features=flagged_features,
        proxy_variables_found=len(proxies),
        approval_rates=approval_rates,
        fairness_scores=fairness_scores,
        heatmap=heatmap,
    )
