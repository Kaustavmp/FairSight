"""
FairSight — Pydantic schemas for all API request and response models.
"""
from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field


# ═══════════════════════════════════════════════════════════════════════════
# Overview endpoint schemas
# ═══════════════════════════════════════════════════════════════════════════

class ApprovalRate(BaseModel):
    group: str
    rate: float = Field(..., ge=0, le=1, description="Approval rate 0–1")
    count: int = Field(..., description="Total individuals in group")


class FairnessScore(BaseModel):
    metric: str
    score: float = Field(..., ge=0, le=100)
    status: str  # "passing", "needs_review", "critical"
    description: str


class HeatmapCell(BaseModel):
    feature: str
    protected_attribute: str
    correlation: float = Field(..., ge=0, le=1)


class OverviewResponse(BaseModel):
    overall_fairness_score: float = Field(..., ge=0, le=100)
    disparate_impact_ratio: float
    groups_analyzed: int
    group_names: list[str]
    flagged_features: int
    proxy_variables_found: int
    approval_rates: list[ApprovalRate]
    fairness_scores: list[FairnessScore]
    heatmap: list[HeatmapCell]


# ═══════════════════════════════════════════════════════════════════════════
# Fairness Metrics endpoint schemas
# ═══════════════════════════════════════════════════════════════════════════

class GroupMetric(BaseModel):
    group: str
    value: float
    sample_size: int


class ScatterPoint(BaseModel):
    actual: float
    predicted: float
    group: str


class FairnessMetricsResponse(BaseModel):
    protected_attribute: str
    disparate_impact: float
    disparate_impact_status: str
    equal_opportunity_gap: float
    equal_opportunity_status: str
    calibration_gap: float
    calibration_status: str
    group_details: list[GroupMetric]
    scatter_data: list[ScatterPoint]
    reference_group: str
    description: str


# ═══════════════════════════════════════════════════════════════════════════
# Alerts endpoint schemas
# ═══════════════════════════════════════════════════════════════════════════

class Alert(BaseModel):
    id: str
    type: str  # "direct_discrimination" | "proxy_variable"
    severity: str  # "critical" | "warning" | "info"
    title: str
    description: str
    affected_groups: list[str]
    affected_features: list[str]
    metric_value: Optional[float] = None
    threshold: Optional[float] = None
    recommendation: str


class AlertsResponse(BaseModel):
    total_alerts: int
    critical_count: int
    warning_count: int
    info_count: int
    alerts: list[Alert]


# ═══════════════════════════════════════════════════════════════════════════
# Remediation endpoint schemas
# ═══════════════════════════════════════════════════════════════════════════

class Intervention(BaseModel):
    id: str
    type: str  # "remove_proxy" | "reweight_data" | "adjust_threshold" | "post_process"
    title: str
    description: str
    priority: int = Field(..., ge=1, le=5)
    expected_di_improvement: float
    expected_eo_improvement: float
    expected_cal_improvement: float
    risk_level: str
    implementation_effort: str  # "low" | "medium" | "high"
    affected_features: list[str]


class FairnessConstraint(BaseModel):
    name: str
    current_value: float
    min_value: float
    max_value: float
    step: float
    description: str


class RemediationResponse(BaseModel):
    current_disparate_impact: float
    target_disparate_impact: float
    interventions: list[Intervention]
    fairness_constraints: list[FairnessConstraint]


class ApplyRemediationRequest(BaseModel):
    intervention_ids: list[str]
    fairness_constraints: dict[str, float] = Field(
        default_factory=dict,
        description="Map of constraint name → desired value"
    )


class ApplyRemediationResponse(BaseModel):
    original_disparate_impact: float
    new_disparate_impact: float
    original_eo_gap: float
    new_eo_gap: float
    original_cal_gap: float
    new_cal_gap: float
    approval_rates_before: list[ApprovalRate]
    approval_rates_after: list[ApprovalRate]
    interventions_applied: list[str]


# ═══════════════════════════════════════════════════════════════════════════
# Simulator endpoint schemas
# ═══════════════════════════════════════════════════════════════════════════

class SimulatorRequest(BaseModel):
    threshold_adjustment: float = Field(
        default=0.0, ge=-0.5, le=0.5,
        description="Shift the decision threshold (negative = more approvals)"
    )
    reweighting_strength: float = Field(
        default=0.0, ge=0.0, le=1.0,
        description="How aggressively to reweight underrepresented groups (0=none, 1=full)"
    )
    calibration_strength: float = Field(
        default=0.0, ge=0.0, le=1.0,
        description="How much to apply Platt-style calibration (0=none, 1=full)"
    )
    remove_features: list[str] = Field(
        default_factory=list,
        description="Feature names to remove from the model"
    )
    protected_attribute: str = Field(
        default="race",
        description="Protected attribute to evaluate"
    )


class SimulatorResult(BaseModel):
    original_approval_rates: list[ApprovalRate]
    simulated_approval_rates: list[ApprovalRate]
    original_disparate_impact: float
    simulated_disparate_impact: float
    original_eo_gap: float
    simulated_eo_gap: float
    original_cal_gap: float
    simulated_cal_gap: float
    overall_approval_change: float
    accuracy_impact: float = Field(
        ..., description="Estimated accuracy change (negative = accuracy drop)"
    )


# ═══════════════════════════════════════════════════════════════════════════
# Dataset upload schema
# ═══════════════════════════════════════════════════════════════════════════

class DatasetInfo(BaseModel):
    rows: int
    columns: int
    column_names: list[str]
    protected_attributes_found: list[str]
    decision_column: str
    qualification_column: str
