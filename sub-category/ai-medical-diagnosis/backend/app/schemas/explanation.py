"""Schemas for the SHAP explanation endpoints (master prompt §34-35, Phase
16). Field names double as part of the wording discipline: this is the
model's own attribution of *its* prediction to input features — "feature
contributed to the model's prediction," never "feature caused the
disease" (enforced in frontend copy too, not just these names).
"""
import uuid
from datetime import datetime

from pydantic import BaseModel


class Contributor(BaseModel):
    feature: str
    shap_value: float


class LocalExplanationResponse(BaseModel):
    prediction_id: uuid.UUID
    base_value: float
    shap_values: dict[str, float]
    top_positive_contributors: list[Contributor]
    top_negative_contributors: list[Contributor]
    created_at: datetime


class FeatureImportance(BaseModel):
    feature: str
    mean_abs_shap: float


class GlobalExplanationResponse(BaseModel):
    condition_type: str
    feature_importance_ranking: list[FeatureImportance]
