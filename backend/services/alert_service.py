"""
FairSight — Alert Service
Generates priority-ordered alerts for direct discrimination and proxy variable issues.
"""
from __future__ import annotations

import uuid
import pandas as pd

from models.enums import Severity, AlertType
from services.fairness_engine import (
    compute_disparate_impact,
    compute_equal_opportunity_gap,
    compute_calibration_gap,
)
from services.proxy_detector import detect_proxy_variables
from config import (
    DI_CRITICAL_THRESHOLD,
    DI_WARNING_THRESHOLD,
    EO_CRITICAL_THRESHOLD,
    EO_WARNING_THRESHOLD,
    PROTECTED_ATTRIBUTES,
    FEATURE_COLUMNS,
)


def generate_alerts(df: pd.DataFrame) -> list[dict]:
    """
    Analyze the dataset and generate a prioritized list of alerts.
    Combines direct discrimination detection with proxy variable detection.
    """
    alerts: list[dict] = []

    # ── 1. Direct discrimination alerts (per protected attribute) ─────────
    for attr in PROTECTED_ATTRIBUTES:
        if attr not in df.columns:
            continue

        # Disparate impact alerts
        di_result = compute_disparate_impact(df, attr)
        di_ratio = di_result["ratio"]
        group_rates = di_result.get("group_rates", {})
        ref_group = di_result.get("reference_group", "")

        if di_ratio < DI_CRITICAL_THRESHOLD:
            # Find the most disadvantaged group
            worst_group = min(group_rates, key=group_rates.get)
            alerts.append({
                "id": f"di-{attr}-{uuid.uuid4().hex[:8]}",
                "type": AlertType.DIRECT_DISCRIMINATION.value,
                "severity": Severity.CRITICAL.value,
                "title": f"Critical Disparate Impact on {attr.title()}",
                "description": (
                    f"The disparate impact ratio for '{attr}' is {di_ratio:.2f}, "
                    f"well below the EEOC 4/5ths threshold of 0.80. "
                    f"Group '{worst_group}' has an approval rate of "
                    f"{group_rates.get(worst_group, 0):.1%} compared to "
                    f"'{ref_group}' at {group_rates.get(ref_group, 0):.1%}."
                ),
                "affected_groups": [worst_group, ref_group],
                "affected_features": [],
                "metric_value": di_ratio,
                "threshold": DI_CRITICAL_THRESHOLD,
                "recommendation": (
                    f"Review decision criteria for bias against '{worst_group}'. "
                    f"Consider threshold adjustments or reweighting training data."
                ),
            })
        elif di_ratio < DI_WARNING_THRESHOLD:
            worst_group = min(group_rates, key=group_rates.get)
            alerts.append({
                "id": f"di-{attr}-{uuid.uuid4().hex[:8]}",
                "type": AlertType.DIRECT_DISCRIMINATION.value,
                "severity": Severity.WARNING.value,
                "title": f"Disparate Impact Warning on {attr.title()}",
                "description": (
                    f"The disparate impact ratio for '{attr}' is {di_ratio:.2f}, "
                    f"approaching the 0.80 threshold."
                ),
                "affected_groups": list(group_rates.keys()),
                "affected_features": [],
                "metric_value": di_ratio,
                "threshold": DI_WARNING_THRESHOLD,
                "recommendation": f"Monitor {attr} disparate impact closely.",
            })

        # Equal opportunity alerts
        eo_result = compute_equal_opportunity_gap(df, attr)
        eo_gap = eo_result["gap"]

        if eo_gap > EO_CRITICAL_THRESHOLD:
            tpr_data = eo_result.get("tpr_by_group", {})
            worst_eo_group = min(tpr_data, key=tpr_data.get) if tpr_data else ""
            alerts.append({
                "id": f"eo-{attr}-{uuid.uuid4().hex[:8]}",
                "type": AlertType.DIRECT_DISCRIMINATION.value,
                "severity": Severity.CRITICAL.value,
                "title": f"Equal Opportunity Violation on {attr.title()}",
                "description": (
                    f"Qualified individuals from '{worst_eo_group}' are {eo_gap:.1%} "
                    f"less likely to be approved than qualified individuals from other groups."
                ),
                "affected_groups": list(tpr_data.keys()),
                "affected_features": [],
                "metric_value": eo_gap,
                "threshold": EO_CRITICAL_THRESHOLD,
                "recommendation": (
                    "Ensure qualified applicants receive equal consideration "
                    "regardless of group membership."
                ),
            })
        elif eo_gap > EO_WARNING_THRESHOLD:
            alerts.append({
                "id": f"eo-{attr}-{uuid.uuid4().hex[:8]}",
                "type": AlertType.DIRECT_DISCRIMINATION.value,
                "severity": Severity.WARNING.value,
                "title": f"Equal Opportunity Gap on {attr.title()}",
                "description": f"An equal opportunity gap of {eo_gap:.1%} was detected for '{attr}'.",
                "affected_groups": list(eo_result.get("tpr_by_group", {}).keys()),
                "affected_features": [],
                "metric_value": eo_gap,
                "threshold": EO_WARNING_THRESHOLD,
                "recommendation": "Review model for potential equal opportunity issues.",
            })

    # ── 2. Proxy variable alerts ──────────────────────────────────────────
    available_features = [f for f in FEATURE_COLUMNS if f in df.columns]
    available_attrs = [a for a in PROTECTED_ATTRIBUTES if a in df.columns]

    proxies = detect_proxy_variables(df, available_features, available_attrs)

    for proxy in proxies:
        alerts.append({
            "id": f"proxy-{proxy['feature']}-{proxy['protected_attribute']}-{uuid.uuid4().hex[:8]}",
            "type": AlertType.PROXY_VARIABLE.value,
            "severity": proxy["severity"],
            "title": f"Proxy Variable Detected: {proxy['feature']}",
            "description": proxy["description"],
            "affected_groups": [],
            "affected_features": [proxy["feature"]],
            "metric_value": proxy["correlation"],
            "threshold": 0.15,
            "recommendation": (
                f"Consider removing or transforming '{proxy['feature']}' to prevent "
                f"indirect discrimination via '{proxy['protected_attribute']}'."
            ),
        })

    # ── 3. Sort by priority: critical > warning > info ────────────────────
    severity_order = {Severity.CRITICAL.value: 0, Severity.WARNING.value: 1, Severity.INFO.value: 2}
    alerts.sort(key=lambda a: (severity_order.get(a["severity"], 99), -(a.get("metric_value") or 0)))

    return alerts
