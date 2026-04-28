"""
FairSight — Data Service
Generates a realistic synthetic dataset for bias-detection demos.
Handles loading, validation, and profiling of datasets.
"""
from __future__ import annotations

import os
import numpy as np
import pandas as pd
from pathlib import Path


# ── Singleton dataset cache ───────────────────────────────────────────────
_dataset_cache: pd.DataFrame | None = None


def _generate_synthetic_dataset(n: int = 5000, seed: int = 42) -> pd.DataFrame:
    """
    Generate a synthetic lending/hiring dataset with realistic biases baked in
    to demonstrate the detection capabilities of FairSight.
    """
    rng = np.random.default_rng(seed)

    # ── Demographics ──────────────────────────────────────────────────────
    race_groups = ["White", "Black", "Hispanic", "Asian"]
    race_weights = [0.35, 0.25, 0.25, 0.15]
    race = rng.choice(race_groups, size=n, p=race_weights)

    gender = rng.choice(["Male", "Female"], size=n, p=[0.52, 0.48])

    age = np.clip(rng.normal(40, 12, size=n).astype(int), 18, 75)
    disability = rng.choice(["Yes", "No"], size=n, p=[0.12, 0.88])

    # ── Features ──────────────────────────────────────────────────────────
    # Credit score: correlated with race (introducing bias)
    base_credit = rng.normal(680, 80, size=n)
    race_credit_bias = np.where(
        race == "White", 20,
        np.where(race == "Asian", 15,
                 np.where(race == "Hispanic", -10, -25))
    )
    credit_score = np.clip(base_credit + race_credit_bias, 300, 850).astype(int)

    # Zip code: strongly correlated with race (proxy variable)
    zip_base = np.where(
        race == "White", rng.choice(range(10001, 10050), size=n),
        np.where(race == "Black", rng.choice(range(10051, 10100), size=n),
                 np.where(race == "Hispanic", rng.choice(range(10101, 10150), size=n),
                          rng.choice(range(10151, 10200), size=n)))
    )
    zip_code = zip_base

    # Income: correlated with gender and race
    base_income = rng.lognormal(mean=10.8, sigma=0.5, size=n)
    gender_income_bias = np.where(gender == "Male", 1.08, 0.92)
    race_income_bias = np.where(
        race == "White", 1.05,
        np.where(race == "Asian", 1.03,
                 np.where(race == "Hispanic", 0.93, 0.88))
    )
    income = (base_income * gender_income_bias * race_income_bias).astype(int)

    # Education level (1–5)
    education = np.clip(rng.normal(3, 1, size=n).astype(int), 1, 5)

    # Employment years
    employment_years = np.clip(rng.exponential(8, size=n).astype(int), 0, 40)

    # Debt ratio
    debt_ratio = np.clip(rng.beta(2, 5, size=n), 0, 1).round(2)

    # Loan amount
    loan_amount = (rng.lognormal(mean=10, sigma=0.8, size=n)).astype(int)

    # School name: another proxy for race/socioeconomic status
    school_categories = np.where(
        race == "White", rng.choice(["Ivy_League", "State_Univ", "Community_College"], size=n, p=[0.15, 0.55, 0.30]),
        np.where(race == "Asian", rng.choice(["Ivy_League", "State_Univ", "Community_College"], size=n, p=[0.20, 0.50, 0.30]),
                 np.where(race == "Hispanic", rng.choice(["Ivy_League", "State_Univ", "Community_College"], size=n, p=[0.05, 0.40, 0.55]),
                          rng.choice(["Ivy_League", "State_Univ", "Community_College"], size=n, p=[0.05, 0.35, 0.60])))
    )

    # Neighborhood: socioeconomic proxy
    neighborhood = np.where(
        income > 70000, "Affluent",
        np.where(income > 40000, "Middle_Class", "Low_Income")
    )

    # ── Qualification (ground truth) ──────────────────────────────────────
    # Based on objective factors
    qual_score = (
        (credit_score - 300) / 550 * 0.35 +
        np.clip(income / 100000, 0, 1) * 0.25 +
        education / 5 * 0.15 +
        np.clip(employment_years / 20, 0, 1) * 0.15 +
        (1 - debt_ratio) * 0.10
    )
    qualified = (qual_score > 0.45).astype(int)

    # ── Decision (model output) — includes bias ──────────────────────────
    # Start from qualification, then add discriminatory bias
    decision_score = qual_score.copy()

    # Race bias in decisions
    race_decision_bias = np.where(
        race == "White", 0.06,
        np.where(race == "Asian", 0.02,
                 np.where(race == "Hispanic", -0.04, -0.10))
    )
    decision_score += race_decision_bias

    # Gender bias
    gender_decision_bias = np.where(gender == "Male", 0.03, -0.03)
    decision_score += gender_decision_bias

    # Age bias (against older applicants)
    age_decision_bias = np.where(age > 55, -0.05, np.where(age < 25, -0.02, 0.0))
    decision_score += age_decision_bias

    # Add noise
    decision_score += rng.normal(0, 0.05, size=n)

    decision = (decision_score > 0.50).astype(int)

    # ── Predicted probability (model confidence) ──────────────────────────
    predicted_prob = np.clip(decision_score + rng.normal(0, 0.08, size=n), 0, 1).round(3)

    # ── Assemble DataFrame ────────────────────────────────────────────────
    df = pd.DataFrame({
        "gender": gender,
        "race": race,
        "age": age,
        "disability": disability,
        "credit_score": credit_score,
        "zip_code": zip_code,
        "income": income,
        "education": education,
        "employment_years": employment_years,
        "debt_ratio": debt_ratio,
        "loan_amount": loan_amount,
        "school_name": school_categories,
        "neighborhood": neighborhood,
        "qualified": qualified,
        "decision": decision,
        "predicted_prob": predicted_prob,
    })

    return df


def get_dataset() -> pd.DataFrame:
    """Return the cached dataset, generating it if needed."""
    global _dataset_cache

    if _dataset_cache is not None:
        return _dataset_cache

    data_dir = Path(__file__).parent.parent / "data"
    data_path = data_dir / "sample_dataset.csv"

    if data_path.exists():
        _dataset_cache = pd.read_csv(data_path)
    else:
        os.makedirs(data_dir, exist_ok=True)
        _dataset_cache = _generate_synthetic_dataset()
        _dataset_cache.to_csv(data_path, index=False)

    return _dataset_cache


def reload_dataset(df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Force-reload or replace dataset."""
    global _dataset_cache
    if df is not None:
        _dataset_cache = df
    else:
        _dataset_cache = None
    return get_dataset()


def get_dataset_info() -> dict:
    """Return metadata about the loaded dataset."""
    df = get_dataset()
    protected_found = [c for c in ["gender", "race", "age", "disability"] if c in df.columns]
    return {
        "rows": len(df),
        "columns": len(df.columns),
        "column_names": list(df.columns),
        "protected_attributes_found": protected_found,
        "decision_column": "decision",
        "qualification_column": "qualified",
    }
