"""
FairSight — Simulator Router
POST /api/simulator → what-if simulation with adjustable parameters
"""
from fastapi import APIRouter

from services.data_service import get_dataset
from services.simulator_service import simulate
from models.schemas import SimulatorRequest, SimulatorResult

router = APIRouter(prefix="/api", tags=["Simulator"])


@router.post("/simulator", response_model=SimulatorResult)
async def run_simulation(request: SimulatorRequest):
    """
    Run a what-if simulation to see how fairness metrics change
    with different interventions, before touching the actual model.
    
    Parameters:
    - threshold_adjustment: shift the decision threshold
    - reweighting_strength: how aggressively to uplift underrepresented groups
    - calibration_strength: Platt-style calibration intensity
    - remove_features: proxy features to exclude
    - protected_attribute: attribute to evaluate against
    """
    df = get_dataset()

    result = simulate(
        df,
        threshold_adjustment=request.threshold_adjustment,
        reweighting_strength=request.reweighting_strength,
        calibration_strength=request.calibration_strength,
        remove_features=request.remove_features,
        protected_attribute=request.protected_attribute,
    )

    return SimulatorResult(**result)
