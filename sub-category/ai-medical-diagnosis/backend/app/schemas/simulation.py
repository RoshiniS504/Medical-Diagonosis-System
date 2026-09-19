"""Schemas for the what-if prediction simulator (simulation_service.py).
Reuses `Contributor` from the SHAP explanation schema so a simulated
explanation is shaped identically to a real one on the wire.
"""
from pydantic import BaseModel

from app.schemas.explanation import Contributor


class SimulatableFeature(BaseModel):
    feature_name: str
    label: str
    value_type: str  # "numeric" | "categorical"
    unit: str | None
    plausible_min: float | None
    plausible_max: float | None
    allowed_values: list[str] | None
    current_value: float | str | None


class SimulationOptionsResponse(BaseModel):
    condition_type: str
    supported: bool
    baseline_probability: float | None
    features: list[SimulatableFeature]


class SimulationRequest(BaseModel):
    overrides: dict[str, float | str]


class SimulationResponse(BaseModel):
    predicted_class: str
    probability: float
    baseline_probability: float
    probability_delta: float
    confidence_label: str
    uncertainty_state: str
    risk_level: str
    requires_professional_review: bool
    base_value: float | None
    top_positive_contributors: list[Contributor]
    top_negative_contributors: list[Contributor]
