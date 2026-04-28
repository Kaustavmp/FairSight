"""
FairSight — Fairness Engine
Core fairness metric computations: disparate impact, equal opportunity gap,
calibration gap, and per-group breakdowns.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from typing import Optional

from config import (
    DI_CRITICAL_THRESHOLD,
    DI_WARNING_THRESHOLD,
    EO_CRITICAL_THRESHOLD,
    EO_WARNING_THRESHOLD,
    CAL_CRITICAL_THRESHOLD,
    CAL_WARNING_THRESHOLD,
)
from models.enums import MetricStatus


# ═══════════════════════════════════════════════════════════════════════════
# Disparate Impact
# ═══════════════════════════════════════════════════════════════════════════

def compute_disparate_impact(
    df: pd.DataFrame,
    protected_attr: str,
    decision_col: str = "decision",
    reference_group: Optional[str] = None,
) -> dict:
    """
    Compute disparate impact ratio.

    DI = P(decision=1 | unprivileged) / P(decision=1 | privileged)

    Returns the minimum DI across all group comparisons (worst-case).
    """
    groups = df[protected_attr].unique()
    approval_rates = {}

    for g in groups:
        mask = df[protected_attr] == g
        n_group = mask.sum()
        if n_group == 0:
            continue
        approval_rates[g] = df.loc[mask, decision_col].mean()

    if not approval_rates:
        return {"ratio": 1.0, "status": MetricStatus.PASSING, "group_rates": {}}

    # Reference group = highest approval rate (privileged)
    if reference_group is None or reference_group not in approval_rates:
        reference_group = max(approval_rates, key=approval_rates.get)

    ref_rate = approval_rates[reference_group]
    if ref_rate == 0:
        return {"ratio": 0.0, "status": MetricStatus.CRITICAL, "group_rates": approval_rates, "reference_group": reference_group}

    # Compute DI for each non-reference group
    di_ratios = {}
    for g, rate in approval_rates.items():
        if g == reference_group:
            di_ratios[g] = 1.0
        else:
            di_ratios[g] = rate / ref_rate

    min_di = min(di_ratios.values())

    if min_di < DI_CRITICAL_THRESHOLD:
        status = MetricStatus.CRITICAL
    elif min_di < DI_WARNING_THRESHOLD:
        status = MetricStatus.NEEDS_REVIEW
    else:
        status = MetricStatus.PASSING

    return {
        "ratio": round(min_di, 3),
        "status": status,
        "group_rates": {g: round(r, 3) for g, r in approval_rates.items()},
        "group_di_ratios": {g: round(r, 3) for g, r in di_ratios.items()},
        "reference_group": reference_group,
    }


# ═══════════════════════════════════════════════════════════════════════════
# Equal Opportunity Gap
# ═══════════════════════════════════════════════════════════════════════════

def compute_equal_opportunity_gap(
    df: pd.DataFrame,
    protected_attr: str,
    decision_col: str = "decision",
    qualification_col: str = "qualified",
    reference_group: Optional[str] = None,
) -> dict:
    """
    Equal Opportunity Gap = |TPR_privileged − TPR_unprivileged|

    TPR = P(decision=1 | qualified=1, group)
    """
    groups = df[protected_attr].unique()
    tpr_by_group = {}

    for g in groups:
        mask = (df[protected_attr] == g) & (df[qualification_col] == 1)
        n_qualified = mask.sum()
        if n_qualified == 0:
            continue
        tpr_by_group[g] = df.loc[mask, decision_col].mean()

    if not tpr_by_group:
        return {"gap": 0.0, "status": MetricStatus.PASSING, "tpr_by_group": {}}

    if reference_group is None or reference_group not in tpr_by_group:
        reference_group = max(tpr_by_group, key=tpr_by_group.get)

    ref_tpr = tpr_by_group[reference_group]

    gaps = {}
    for g, tpr in tpr_by_group.items():
        gaps[g] = abs(ref_tpr - tpr)

    max_gap = max(gaps.values())

    if max_gap > EO_CRITICAL_THRESHOLD:
        status = MetricStatus.CRITICAL
    elif max_gap > EO_WARNING_THRESHOLD:
        status = MetricStatus.NEEDS_REVIEW
    else:
        status = MetricStatus.PASSING

    return {
        "gap": round(max_gap, 3),
        "status": status,
        "tpr_by_group": {g: round(v, 3) for g, v in tpr_by_group.items()},
        "gaps": {g: round(v, 3) for g, v in gaps.items()},
        "reference_group": reference_group,
    }


# ═══════════════════════════════════════════════════════════════════════════
# Calibration Gap
# ═══════════════════════════════════════════════════════════════════════════

def compute_calibration_gap(
    df: pd.DataFrame,
    protected_attr: str,
    predicted_col: str = "predicted_prob",
    qualification_col: str = "qualified",
    n_bins: int = 10,
) -> dict:
    """
    Calibration Gap: measures how well predictions match reality
    across demographic groups.

    Bins predicted probabilities and compares actual positive rate
    per bin across groups.
    """
    groups = df[protected_attr].unique()
    calibrations = {}

    for g in groups:
        mask = df[protected_attr] == g
        subset = df.loc[mask]
        if len(subset) < 20:
            continue

        bins = pd.cut(subset[predicted_col], bins=n_bins, labels=False, duplicates="drop")
        if bins.isna().all():
            continue

        bin_stats = subset.groupby(bins).agg(
            predicted_mean=(predicted_col, "mean"),
            actual_mean=(qualification_col, "mean"),
            count=(qualification_col, "count"),
        )
        # Weighted average calibration error for this group
        total = bin_stats["count"].sum()
        if total == 0:
            continue
        weighted_error = (
            (bin_stats["predicted_mean"] - bin_stats["actual_mean"]).abs() *
            bin_stats["count"] / total
        ).sum()

        calibrations[g] = round(weighted_error, 4)

    if not calibrations:
        return {"gap": 0.0, "status": MetricStatus.PASSING, "calibrations": {}}

    # Gap = max difference in calibration error between groups
    cal_values = list(calibrations.values())
    gap = max(cal_values) - min(cal_values)

    if gap > CAL_CRITICAL_THRESHOLD:
        status = MetricStatus.CRITICAL
    elif gap > CAL_WARNING_THRESHOLD:
        status = MetricStatus.NEEDS_REVIEW
    else:
        status = MetricStatus.PASSING

    return {
        "gap": round(gap, 4),
        "status": status,
        "calibrations": calibrations,
    }


# ═══════════════════════════════════════════════════════════════════════════
# Scatter Plot Data (predicted vs actual)
# ═══════════════════════════════════════════════════════════════════════════

def compute_scatter_data(
    df: pd.DataFrame,
    protected_attr: str,
    predicted_col: str = "predicted_prob",
    qualification_col: str = "qualified",
    sample_size: int = 300,
) -> list[dict]:
    """
    Produce scatter-plot data: predicted probability vs. actual qualification,
    color-coded by group.  Downsample for frontend performance.
    """
    sampled = df.sample(n=min(sample_size, len(df)), random_state=42)

    points = []
    for _, row in sampled.iterrows():
        points.append({
            "actual": float(row[qualification_col]),
            "predicted": float(row[predicted_col]),
            "group": str(row[protected_attr]),
        })

    return points


# ═══════════════════════════════════════════════════════════════════════════
# Aggregate Fairness Score (0–100)
# ═══════════════════════════════════════════════════════════════════════════

def compute_overall_fairness_score(
    di_ratio: float,
    eo_gap: float,
    cal_gap: float,
) -> float:
    """
    Combine the three metrics into a single 0-100 score.

    Weights: DI=40%, EO=35%, Calibration=25%
    Each sub-score is scaled so that threshold-passing = 90+
    """
    # DI score: 1.0 → 100, 0.80 → 70, 0.60 → 40
    di_score = min(100, max(0, (di_ratio / 1.0) * 100))

    # EO score: 0.0 gap → 100, 0.15 gap → 50
    eo_score = min(100, max(0, (1 - eo_gap / 0.30) * 100))

    # Cal score: 0.0 gap → 100, 0.12 gap → 60
    cal_score = min(100, max(0, (1 - cal_gap / 0.30) * 100))

    overall = di_score * 0.40 + eo_score * 0.35 + cal_score * 0.25
    return round(overall, 1)


def get_metric_status_label(status: MetricStatus) -> str:
    """Convert MetricStatus enum to display label."""
    return {
        MetricStatus.PASSING: "Passing",
        MetricStatus.NEEDS_REVIEW: "Needs review",
        MetricStatus.CRITICAL: "Critical issue",
    }[status]
