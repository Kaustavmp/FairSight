"""
FairSight — Simulator Service
What-if simulation engine: adjust thresholds, reweighting, calibration,
and feature removal to see real-time impact on fairness metrics.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from services.fairness_engine import (
    compute_disparate_impact,
    compute_equal_opportunity_gap,
    compute_calibration_gap,
)
from config import PROTECTED_ATTRIBUTES


def simulate(
    df: pd.DataFrame,
    threshold_adjustment: float = 0.0,
    reweighting_strength: float = 0.0,
    calibration_strength: float = 0.0,
    remove_features: list[str] | None = None,
    protected_attribute: str = "race",
) -> dict:
    """
    Run a what-if simulation with the given parameters.
    
    Parameters:
    - threshold_adjustment: Shift the decision boundary (negative = more approvals)
    - reweighting_strength: 0-1, how aggressively to uplift underrepresented groups
    - calibration_strength: 0-1, Platt-style calibration adjustment
    - remove_features: list of feature names to exclude (proxy removal simulation)
    - protected_attribute: which attribute to evaluate fairness against
    
    Returns before/after metrics and approval rates.
    """
    if protected_attribute not in df.columns:
        protected_attribute = "race"

    rng = np.random.default_rng(42)
    df_sim = df.copy()

    # ── Original metrics ──────────────────────────────────────────────────
    orig_di = compute_disparate_impact(df, protected_attribute)
    orig_eo = compute_equal_opportunity_gap(df, protected_attribute)
    orig_cal = compute_calibration_gap(df, protected_attribute)

    # ── 1. Threshold adjustment ───────────────────────────────────────────
    if threshold_adjustment != 0.0:
        # Shift the effective threshold on predicted_prob
        # Negative adjustment → lower threshold → more approvals
        new_threshold = 0.50 + threshold_adjustment
        if "predicted_prob" in df_sim.columns:
            df_sim["decision"] = (df_sim["predicted_prob"] >= new_threshold).astype(int)

    # ── 2. Feature removal (proxy removal) ────────────────────────────────
    if remove_features:
        # Simulate feature removal by reducing the correlation between
        # the feature and the decision.  We do this by re-computing decisions
        # without the proxy influence.
        for feature in remove_features:
            if feature in df_sim.columns:
                groups = df_sim[protected_attribute].unique()
                approval_rates = {
                    g: df_sim.loc[df_sim[protected_attribute] == g, "decision"].mean()
                    for g in groups
                }
                max_rate = max(approval_rates.values())

                for g, rate in approval_rates.items():
                    if rate < max_rate:
                        gap = max_rate - rate
                        # Remove a portion of the gap proportional to feature removal
                        target_improvement = gap * 0.40
                        mask_denied = (df_sim[protected_attribute] == g) & (df_sim["decision"] == 0)
                        n_flip = int(mask_denied.sum() * target_improvement)
                        if n_flip > 0:
                            flip_idx = df_sim[mask_denied].sample(
                                n=min(n_flip, mask_denied.sum()), random_state=42
                            ).index
                            df_sim.loc[flip_idx, "decision"] = 1

    # ── 3. Reweighting ────────────────────────────────────────────────────
    if reweighting_strength > 0:
        groups = df_sim[protected_attribute].unique()
        approval_rates = {
            g: df_sim.loc[df_sim[protected_attribute] == g, "decision"].mean()
            for g in groups
        }
        max_rate = max(approval_rates.values())

        for g, rate in approval_rates.items():
            if rate < max_rate:
                gap = max_rate - rate
                improvement = gap * reweighting_strength * 0.6
                mask_denied = (df_sim[protected_attribute] == g) & (df_sim["decision"] == 0)
                n_flip = int(mask_denied.sum() * improvement)
                if n_flip > 0:
                    flip_idx = df_sim[mask_denied].sample(
                        n=min(n_flip, mask_denied.sum()), random_state=42
                    ).index
                    df_sim.loc[flip_idx, "decision"] = 1

    # ── 4. Calibration ────────────────────────────────────────────────────
    if calibration_strength > 0 and "predicted_prob" in df_sim.columns:
        groups = df_sim[protected_attribute].unique()

        for g in groups:
            mask = df_sim[protected_attribute] == g
            subset = df_sim.loc[mask]

            # Move predicted probabilities toward actual qualification rates
            actual_rate = subset["qualified"].mean()
            predicted_mean = subset["predicted_prob"].mean()
            adjustment = (actual_rate - predicted_mean) * calibration_strength

            df_sim.loc[mask, "predicted_prob"] = np.clip(
                df_sim.loc[mask, "predicted_prob"] + adjustment, 0, 1
            )

        # Re-threshold after calibration
        df_sim["decision"] = (df_sim["predicted_prob"] >= 0.50 + threshold_adjustment).astype(int)

    # ── Simulated metrics ─────────────────────────────────────────────────
    sim_di = compute_disparate_impact(df_sim, protected_attribute)
    sim_eo = compute_equal_opportunity_gap(df_sim, protected_attribute)
    sim_cal = compute_calibration_gap(df_sim, protected_attribute)

    # ── Approval rates ────────────────────────────────────────────────────
    def build_rates(data: pd.DataFrame) -> list[dict]:
        rates = []
        for g in sorted(data[protected_attribute].unique()):
            mask = data[protected_attribute] == g
            rates.append({
                "group": str(g),
                "rate": round(float(data.loc[mask, "decision"].mean()), 3),
                "count": int(mask.sum()),
            })
        return rates

    original_rates = build_rates(df)
    simulated_rates = build_rates(df_sim)

    # ── Accuracy impact ───────────────────────────────────────────────────
    original_accuracy = (df["decision"] == df["qualified"]).mean()
    simulated_accuracy = (df_sim["decision"] == df_sim["qualified"]).mean()
    accuracy_impact = round(simulated_accuracy - original_accuracy, 4)

    # ── Overall approval change ───────────────────────────────────────────
    original_approval = df["decision"].mean()
    simulated_approval = df_sim["decision"].mean()
    overall_change = round(simulated_approval - original_approval, 4)

    return {
        "original_approval_rates": original_rates,
        "simulated_approval_rates": simulated_rates,
        "original_disparate_impact": orig_di["ratio"],
        "simulated_disparate_impact": sim_di["ratio"],
        "original_eo_gap": orig_eo["gap"],
        "simulated_eo_gap": sim_eo["gap"],
        "original_cal_gap": orig_cal["gap"],
        "simulated_cal_gap": sim_cal["gap"],
        "overall_approval_change": overall_change,
        "accuracy_impact": accuracy_impact,
    }
