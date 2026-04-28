"""
FairSight — Bias Detection Suite
═══════════════════════════════════════════════════════════════════════════
Inspect datasets and AI models for hidden discrimination before deployment.

Main FastAPI application entry point.
"""
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import pandas as pd
import io

from config import ALLOWED_ORIGINS
from services.data_service import get_dataset, reload_dataset, get_dataset_info
from models.schemas import DatasetInfo

# Import routers
from routers.overview import router as overview_router
from routers.fairness import router as fairness_router
from routers.alerts import router as alerts_router
from routers.remediation import router as remediation_router
from routers.simulator import router as simulator_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize the dataset on startup."""
    print("⚡ FairSight — Initializing dataset...")
    df = get_dataset()
    print(f"✅ Dataset loaded: {len(df)} rows, {len(df.columns)} columns")
    info = get_dataset_info()
    print(f"   Protected attributes: {info['protected_attributes_found']}")
    print(f"   Decision column: {info['decision_column']}")
    print("🚀 FairSight backend is ready!")
    yield
    print("👋 FairSight shutting down.")


app = FastAPI(
    title="FairSight — Bias Detection Suite",
    description=(
        "Inspect datasets and AI models for hidden discrimination before deployment. "
        "Provides disparate impact analysis, proxy variable detection, "
        "remediation recommendations, and what-if simulation."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Mount routers ─────────────────────────────────────────────────────────
app.include_router(overview_router)
app.include_router(fairness_router)
app.include_router(alerts_router)
app.include_router(remediation_router)
app.include_router(simulator_router)


# ── Root endpoint ─────────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
async def root():
    return {
        "name": "FairSight — Bias Detection Suite",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "overview": "/api/overview",
            "fairness_metrics": "/api/fairness-metrics",
            "alerts": "/api/alerts",
            "remediation": "/api/remediation",
            "simulator": "/api/simulator",
            "dataset_info": "/api/dataset/info",
            "upload_dataset": "/api/dataset/upload",
            "docs": "/docs",
        },
    }


# ── Dataset management endpoints ─────────────────────────────────────────
@app.get("/api/dataset/info", response_model=DatasetInfo, tags=["Dataset"])
async def dataset_info():
    """Return metadata about the currently loaded dataset."""
    info = get_dataset_info()
    return DatasetInfo(**info)


@app.post("/api/dataset/upload", response_model=DatasetInfo, tags=["Dataset"])
async def upload_dataset(file: UploadFile = File(...)):
    """
    Upload a custom CSV dataset.
    
    Required columns:
    - At least one protected attribute (gender, race, age, disability)
    - A 'decision' column (0/1)
    - A 'qualified' column (0/1) for EO and calibration metrics
    - A 'predicted_prob' column (0–1) for calibration and scatter plots
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")

    try:
        contents = await file.read()
        df = pd.read_csv(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV: {str(e)}")

    # Validate required columns
    required = ["decision"]
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Missing required columns: {missing}. Must have at least 'decision'."
        )

    protected_found = [c for c in ["gender", "race", "age", "disability"] if c in df.columns]
    if not protected_found:
        raise HTTPException(
            status_code=400,
            detail="No protected attributes found. Include at least one of: gender, race, age, disability."
        )

    # Add missing optional columns with defaults
    if "qualified" not in df.columns:
        df["qualified"] = df["decision"]  # assume decision = qualification if not provided
    if "predicted_prob" not in df.columns:
        df["predicted_prob"] = df["decision"].astype(float)

    reload_dataset(df)
    info = get_dataset_info()
    return DatasetInfo(**info)


@app.post("/api/dataset/reset", tags=["Dataset"])
async def reset_dataset():
    """Reset to the built-in sample dataset."""
    reload_dataset(None)
    info = get_dataset_info()
    return {"message": "Dataset reset to sample data.", "info": info}


# ── Run with uvicorn ──────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
