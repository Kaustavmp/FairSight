"""
FairSight — Proxy Variable Detector
Identifies features that appear neutral but encode protected characteristics
(e.g. ZIP code acting as a racial proxy, school name encoding socioeconomic status).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency
from sklearn.preprocessing import LabelEncoder

from config import PROXY_CORRELATION_THRESHOLD, PROXY_HIGH_THRESHOLD


def _cramers_v(x: pd.Series, y: pd.Series) -> float:
    """
    Compute Cramér's V statistic for two categorical variables.
    Returns a value between 0 (no association) and 1 (perfect association).
    """
    # Build a contingency table
    contingency = pd.crosstab(x, y)

    if contingency.shape[0] < 2 or contingency.shape[1] < 2:
        return 0.0

    chi2, _, _, _ = chi2_contingency(contingency)
    n = contingency.sum().sum()

    min_dim = min(contingency.shape[0], contingency.shape[1]) - 1
    if min_dim == 0 or n == 0:
        return 0.0

    return float(np.sqrt(chi2 / (n * min_dim)))


def _point_biserial_like(feature: pd.Series, protected: pd.Series) -> float:
    """
    For a numeric feature and a categorical protected attribute,
    compute a normalized between-group variance measure (eta-squared).
    """
    groups = protected.unique()
    grand_mean = feature.mean()

    ss_between = 0.0
    ss_total = ((feature - grand_mean) ** 2).sum()

    for g in groups:
        mask = protected == g
        group_mean = feature[mask].mean()
        n_g = mask.sum()
        ss_between += n_g * (group_mean - grand_mean) ** 2

    if ss_total == 0:
        return 0.0

    eta_sq = ss_between / ss_total
    return float(np.sqrt(eta_sq))  # return sqrt for a correlation-like scale


def compute_feature_correlations(
    df: pd.DataFrame,
    feature_cols: list[str],
    protected_attrs: list[str],
) -> list[dict]:
    """
    Compute correlation between each feature and each protected attribute.
    Uses Cramér's V for categorical-categorical and eta for numeric-categorical.
    
    Returns a list of dicts: {feature, protected_attribute, correlation}
    """
    results = []

    for feat in feature_cols:
        if feat not in df.columns:
            continue

        for attr in protected_attrs:
            if attr not in df.columns:
                continue

            feat_series = df[feat].copy()
            attr_series = df[attr].copy()

            # Determine if feature is numeric or categorical
            if pd.api.types.is_numeric_dtype(feat_series):
                corr = _point_biserial_like(feat_series, attr_series)
            else:
                corr = _cramers_v(feat_series, attr_series)

            results.append({
                "feature": feat,
                "protected_attribute": attr,
                "correlation": round(corr, 2),
            })

    return results


def detect_proxy_variables(
    df: pd.DataFrame,
    feature_cols: list[str],
    protected_attrs: list[str],
    threshold: float = PROXY_CORRELATION_THRESHOLD,
) -> list[dict]:
    """
    Identify proxy variables — features whose correlation with a protected
    attribute exceeds the threshold.

    Returns list of {feature, protected_attribute, correlation, severity}
    sorted by correlation descending.
    """
    all_corrs = compute_feature_correlations(df, feature_cols, protected_attrs)

    proxies = []
    for item in all_corrs:
        if item["correlation"] >= threshold:
            severity = "critical" if item["correlation"] >= PROXY_HIGH_THRESHOLD else "warning"
            proxies.append({
                **item,
                "severity": severity,
                "description": (
                    f"'{item['feature']}' has a {item['correlation']:.2f} correlation "
                    f"with '{item['protected_attribute']}', potentially acting as a proxy."
                ),
            })

    proxies.sort(key=lambda x: x["correlation"], reverse=True)
    return proxies


def get_heatmap_data(
    df: pd.DataFrame,
    feature_cols: list[str],
    protected_attrs: list[str],
) -> list[dict]:
    """
    Return heatmap data (feature × protected attribute correlation matrix).
    """
    return compute_feature_correlations(df, feature_cols, protected_attrs)
