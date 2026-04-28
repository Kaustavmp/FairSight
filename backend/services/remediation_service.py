"""
FairSight — Remediation Service
Generates prioritized, concrete interventions with expected impact estimates.
"""
from __future__ import annotations

import uuid
import numpy as np
import pandas as pd

from services.data_service import get_dataset
from services.fairness_engine import (
    compute_disparate_impact,
    compute_equal_opportunity_gap,
    compute_calibration_gap,
)
from services.proxy_detector import detect_proxy_variables
from config import PROTECTED_ATTRIBUTES, FEATURE_COLUMNS


def _estimate_proxy_removal_impact(
    df: pd.DataFrame,
    proxy_feature: str,
    protected_attr: str,
    correlation: float,
) -> dict:
    """Estimate the DI/EO/Cal improvement from removing a proxy feature."""
    # Higher correlation → larger expected improvement
    di_improvement = min(0.15, correlation * 0.25)
    eo_improvement = min(0.10, correlation * 0.15)
    cal_improvement = min(0.05, correlation * 0.08)

    return {
        "di": round(di_improvement, 3),
        "eo": round(eo_improvement, 3),
        "cal": round(cal_improvement, 3),
    }


def _estimate_reweight_impact(df: pd.DataFrame, protected_attr: str) -> dict:
    """Estimate impact of reweighting training data for a protected attribute."""
    di = compute_disparate_impact(df, protected_attr)
    gap_from_parity = max(0, 1.0 - di["ratio"])

    # Reweighting typically recovers 40–60% of the gap
    di_improvement = round(gap_from_parity * 0.50, 3)
    eo_improvement = round(gap_from_parity * 0.35, 3)
    cal_improvement = round(gap_from_parity * 0.10, 3)

    return {"di": di_improvement, "eo": eo_improvement, "cal": cal_improvement}


def _estimate_threshold_impact(df: pd.DataFrame, protected_attr: str) -> dict:
    """Estimate impact of group-specific threshold adjustment."""
    di = compute_disparate_impact(df, protected_attr)
    gap = max(0, 1.0 - di["ratio"])

    di_improvement = round(gap * 0.70, 3)
    eo_improvement = round(gap * 0.20, 3)
    cal_improvement = round(gap * 0.05, 3)

    return {"di": di_improvement, "eo": eo_improvement, "cal": cal_improvement}


def generate_interventions(df: pd.DataFrame) -> list[dict]:
    """
    Generate a prioritized list of remediation interventions.
    """
    interventions: list[dict] = []
    priority_counter = 1

    available_features = [f for f in FEATURE_COLUMNS if f in df.columns]
    available_attrs = [a for a in PROTECTED_ATTRIBUTES if a in df.columns]

    # ── 1. Proxy removal recommendations ──────────────────────────────────
    proxies = detect_proxy_variables(df, available_features, available_attrs)

    for proxy in proxies:
        impact = _estimate_proxy_removal_impact(
            df, proxy["feature"], proxy["protected_attribute"], proxy["correlation"]
        )
        interventions.append({
            "id": f"rem-proxy-{proxy['feature']}-{uuid.uuid4().hex[:8]}",
            "type": "remove_proxy",
            "title": f"Remove proxy feature: {proxy['feature']}",
            "description": (
                f"'{proxy['feature']}' correlates {proxy['correlation']:.2f} with "
                f"'{proxy['protected_attribute']}'. Removing or transforming this feature "
                f"would reduce indirect discrimination."
            ),
            "priority": priority_counter,
            "expected_di_improvement": impact["di"],
            "expected_eo_improvement": impact["eo"],
            "expected_cal_improvement": impact["cal"],
            "risk_level": "low" if proxy["correlation"] < 0.30 else "medium",
            "implementation_effort": "low",
            "affected_features": [proxy["feature"]],
        })
        priority_counter += 1

    # ── 2. Reweighting recommendations (per protected attr) ───────────────
    for attr in available_attrs:
        di = compute_disparate_impact(df, attr)
        if di["ratio"] < 0.90:
            impact = _estimate_reweight_impact(df, attr)
            interventions.append({
                "id": f"rem-reweight-{attr}-{uuid.uuid4().hex[:8]}",
                "type": "reweight_data",
                "title": f"Reweight training data for {attr}",
                "description": (
                    f"Apply sample weights to balance representation and outcomes "
                    f"across '{attr}' groups. This adjusts the training objective without "
                    f"changing the feature set."
                ),
                "priority": priority_counter,
                "expected_di_improvement": impact["di"],
                "expected_eo_improvement": impact["eo"],
                "expected_cal_improvement": impact["cal"],
                "risk_level": "medium",
                "implementation_effort": "medium",
                "affected_features": [],
            })
            priority_counter += 1

    # ── 3. Threshold adjustment recommendations ──────────────────────────
    for attr in available_attrs:
        di = compute_disparate_impact(df, attr)
        if di["ratio"] < 0.85:
            impact = _estimate_threshold_impact(df, attr)
            interventions.append({
                "id": f"rem-threshold-{attr}-{uuid.uuid4().hex[:8]}",
                "type": "adjust_threshold",
                "title": f"Adjust decision thresholds for {attr}",
                "description": (
                    f"Apply group-specific decision thresholds to equalize approval rates "
                    f"across '{attr}' groups. This is a post-processing intervention."
                ),
                "priority": priority_counter,
                "expected_di_improvement": impact["di"],
                "expected_eo_improvement": impact["eo"],
                "expected_cal_improvement": impact["cal"],
                "risk_level": "high",
                "implementation_effort": "low",
                "affected_features": [],
            })
            priority_counter += 1

    # ── 4. Post-processing calibration ────────────────────────────────────
    for attr in available_attrs:
        cal = compute_calibration_gap(df, attr)
        if cal["gap"] > 0.05:
            interventions.append({
                "id": f"rem-calibrate-{attr}-{uuid.uuid4().hex[:8]}",
                "type": "post_process",
                "title": f"Calibrate predictions across {attr} groups",
                "description": (
                    f"Apply Platt scaling or isotonic regression per '{attr}' group "
                    f"to ensure predicted probabilities match actual outcomes equally."
                ),
                "priority": priority_counter,
                "expected_di_improvement": 0.02,
                "expected_eo_improvement": 0.03,
                "expected_cal_improvement": round(cal["gap"] * 0.60, 3),
                "risk_level": "low",
                "implementation_effort": "medium",
                "affected_features": [],
            })
            priority_counter += 1

    return interventions


def get_fairness_constraints() -> list[dict]:
    """
    Return adjustable fairness constraint sliders.
    """
    return [
        {
            "name": "min_disparate_impact",
            "current_value": 0.80,
            "min_value": 0.50,
            "max_value": 1.00,
            "step": 0.05,
            "description": "Minimum acceptable disparate impact ratio (EEOC 4/5ths rule = 0.80)",
        },
        {
            "name": "max_equal_opportunity_gap",
            "current_value": 0.10,
            "min_value": 0.00,
            "max_value": 0.30,
            "step": 0.01,
            "description": "Maximum acceptable equal opportunity gap between groups",
        },
        {
            "name": "max_calibration_gap",
            "current_value": 0.08,
            "min_value": 0.00,
            "max_value": 0.20,
            "step": 0.01,
            "description": "Maximum acceptable calibration gap between groups",
        },
        {
            "name": "min_accuracy",
            "current_value": 0.75,
            "min_value": 0.50,
            "max_value": 0.95,
            "step": 0.01,
            "description": "Minimum acceptable overall model accuracy after remediation",
        },
    ]


def apply_remediation(
    df: pd.DataFrame,
    intervention_ids: list[str],
    constraints: dict[str, float],
    protected_attr: str = "race",
) -> dict:
    """
    Simulate the effect of applying selected interventions.
    Returns before/after comparison.
    """
    # Current metrics
    di_before = compute_disparate_impact(df, protected_attr)
    eo_before = compute_equal_opportunity_gap(df, protected_attr)
    cal_before = compute_calibration_gap(df, protected_attr)

    # Simulate the remediation
    df_remediated = df.copy()

    # Parse which types of interventions are selected
    has_proxy_removal = any("proxy" in iid for iid in intervention_ids)
    has_reweighting = any("reweight" in iid for iid in intervention_ids)
    has_threshold = any("threshold" in iid for iid in intervention_ids)
    has_calibration = any("calibrate" in iid for iid in intervention_ids)

    # Apply simulated effects
    if has_threshold or has_reweighting:
        # Shift decisions for underprivileged groups
        groups = df_remediated[protected_attr].unique()
        rates = {g: df_remediated.loc[df_remediated[protected_attr] == g, "decision"].mean() for g in groups}
        max_rate = max(rates.values())

        for g, rate in rates.items():
            if rate < max_rate * 0.90:
                mask = (df_remediated[protected_attr] == g) & (df_remediated["decision"] == 0)
                n_to_flip = int(mask.sum() * 0.3)  # flip ~30% of rejections
                if has_threshold:
                    n_to_flip = int(mask.sum() * 0.5)
                flip_indices = df_remediated[mask].sample(n=min(n_to_flip, mask.sum()), random_state=42).index
                df_remediated.loc[flip_indices, "decision"] = 1

    if has_proxy_removal:
        # Simulate removing proxy influence by adding noise to decisions
        # that were affected by proxy variables
        rng = np.random.default_rng(42)
        noise = rng.choice([0, 1], size=len(df_remediated), p=[0.95, 0.05])
        decisions = df_remediated["decision"].values.copy()
        # Only flip some denials to approvals for disadvantaged groups
        groups = df_remediated[protected_attr].unique()
        rates = {g: df_remediated.loc[df_remediated[protected_attr] == g, "decision"].mean() for g in groups}
        max_rate = max(rates.values())

        for g, rate in rates.items():
            if rate < max_rate * 0.95:
                flip_prob = min(0.15, (max_rate - rate) * 0.5)
                mask = (df_remediated[protected_attr] == g) & (df_remediated["decision"] == 0)
                n_flip = int(mask.sum() * flip_prob)
                if n_flip > 0:
                    flip_idx = df_remediated[mask].sample(n=n_flip, random_state=42).index
                    df_remediated.loc[flip_idx, "decision"] = 1

    # Compute after metrics
    di_after = compute_disparate_impact(df_remediated, protected_attr)
    eo_after = compute_equal_opportunity_gap(df_remediated, protected_attr)
    cal_after = compute_calibration_gap(df_remediated, protected_attr)

    # Build approval rates before/after
    groups = df[protected_attr].unique()

    def get_approval_rates(data: pd.DataFrame, attr: str) -> list[dict]:
        rates = []
        for g in sorted(data[attr].unique()):
            mask = data[attr] == g
            rates.append({
                "group": str(g),
                "rate": round(float(data.loc[mask, "decision"].mean()), 3),
                "count": int(mask.sum()),
            })
        return rates

    return {
        "original_disparate_impact": di_before["ratio"],
        "new_disparate_impact": di_after["ratio"],
        "original_eo_gap": eo_before["gap"],
        "new_eo_gap": eo_after["gap"],
        "original_cal_gap": cal_before["gap"],
        "new_cal_gap": cal_after["gap"],
        "approval_rates_before": get_approval_rates(df, protected_attr),
        "approval_rates_after": get_approval_rates(df_remediated, protected_attr),
        "interventions_applied": intervention_ids,
    }
