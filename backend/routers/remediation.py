"""
FairSight — Remediation Router
GET  /api/remediation       → get prioritized interventions
POST /api/remediation/apply → apply selected interventions and see impact
"""
from fastapi import APIRouter, Query

from services.data_service import get_dataset
from services.fairness_engine import compute_disparate_impact
from services.remediation_service import (
    generate_interventions,
    get_fairness_constraints,
    apply_remediation,
)
from models.schemas import (
    RemediationResponse,
    ApplyRemediationRequest,
    ApplyRemediationResponse,
)

router = APIRouter(prefix="/api", tags=["Remediation"])


@router.get("/remediation", response_model=RemediationResponse)
async def get_remediation():
    """
    Return prioritized remediation interventions with expected impact estimates.
    
    Intervention types:
    - remove_proxy: Remove features acting as demographic proxies
    - reweight_data: Reweight training samples to balance outcomes
    - adjust_threshold: Group-specific decision threshold tuning
    - post_process: Post-processing calibration
    """
    df = get_dataset()

    interventions = generate_interventions(df)
    constraints = get_fairness_constraints()

    di = compute_disparate_impact(df, "race")

    return RemediationResponse(
        current_disparate_impact=di["ratio"],
        target_disparate_impact=0.80,
        interventions=interventions,
        fairness_constraints=constraints,
    )


@router.post("/remediation/apply", response_model=ApplyRemediationResponse)
async def apply_remediation_endpoint(
    request: ApplyRemediationRequest,
    protected_attr: str = Query(default="race"),
):
    """
    Apply selected interventions and return before/after fairness comparison.
    """
    df = get_dataset()

    result = apply_remediation(
        df,
        intervention_ids=request.intervention_ids,
        constraints=request.fairness_constraints,
        protected_attr=protected_attr,
    )

    return ApplyRemediationResponse(**result)
