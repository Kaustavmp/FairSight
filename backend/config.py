"""
FairSight — Application Configuration & Constants
"""

# ── Disparate Impact thresholds (EEOC 4/5ths rule) ───────────────────────
DI_CRITICAL_THRESHOLD = 0.80
DI_WARNING_THRESHOLD = 0.90

# ── Equal Opportunity Gap thresholds ──────────────────────────────────────
EO_CRITICAL_THRESHOLD = 0.15
EO_WARNING_THRESHOLD = 0.08

# ── Calibration Gap thresholds ────────────────────────────────────────────
CAL_CRITICAL_THRESHOLD = 0.12
CAL_WARNING_THRESHOLD = 0.06

# ── Proxy detection correlation threshold ─────────────────────────────────
PROXY_CORRELATION_THRESHOLD = 0.15
PROXY_HIGH_THRESHOLD = 0.35

# ── Protected attributes recognized by the system ────────────────────────
PROTECTED_ATTRIBUTES = ["gender", "race", "age", "disability"]

# ── Feature columns (non-protected) ──────────────────────────────────────
FEATURE_COLUMNS = [
    "credit_score", "zip_code", "income", "education",
    "employment_years", "debt_ratio", "loan_amount",
    "school_name", "neighborhood"
]

# ── CORS Origins ──────────────────────────────────────────────────────────
ALLOWED_ORIGINS = ["*"]

# ── Dataset path ──────────────────────────────────────────────────────────
SAMPLE_DATASET_PATH = "data/sample_dataset.csv"
