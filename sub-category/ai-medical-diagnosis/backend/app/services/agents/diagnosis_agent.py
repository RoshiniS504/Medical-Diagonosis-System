"""Diagnosis / Final Decision Agent.

Processes clinical lab panel data and dataset-specific ML model predictions,
calibrated confidence scores, and SHAP feature attributions.
"""
from dataclasses import dataclass
from typing import Any, Dict, Optional
from app.ml.adapters.dataset_registry import DatasetRegistry
from app.services import risk_service


@dataclass
class DiagnosisAgentOutput:
    dataset_name: str
    predicted_class: str
    probability: float
    confidence_label: str
    is_positive: bool
    risk_level: str
    requires_professional_review: bool
    risk_reason: str
    shap_attributions: Optional[Dict[str, float]]
    diagnosis_summary: str


class DiagnosisAgent:
    """Agent 2: Diagnosis / Final Decision Agent."""

    def process(self, dataset_name: str, lab_data: Dict[str, Any], emergency_flagged: bool = False) -> DiagnosisAgentOutput:
        adapter = DatasetRegistry.get(dataset_name)
        if adapter is None:
            # Fallback if unknown dataset
            return DiagnosisAgentOutput(
                dataset_name=dataset_name,
                predicted_class="Unknown",
                probability=0.0,
                confidence_label="INSUFFICIENT_INFORMATION",
                is_positive=False,
                risk_level="UNCERTAIN",
                requires_professional_review=True,
                risk_reason=f"No registered dataset adapter found for dataset: {dataset_name}",
                shap_attributions=None,
                diagnosis_summary=f"Dataset adapter '{dataset_name}' not found.",
            )

        # 1. Run ML prediction via dataset adapter
        pred = adapter.predict(lab_data)

        # 2. Derive risk classification using risk_service
        risk = risk_service.classify(
            probability=pred["probability"],
            confidence_label=pred["confidence_label"],
            emergency_flagged=emergency_flagged,
            is_positive=pred["is_positive"],
        )

        # 3. Create summary narrative
        summary = (
            f"Dataset [{dataset_name.upper()}]: Model predicted '{pred['predicted_class']}' "
            f"with probability {pred['probability']:.2f} ({pred['confidence_label']} confidence). "
            f"Risk classified as {risk.risk_level}."
        )

        return DiagnosisAgentOutput(
            dataset_name=pred["dataset_name"],
            predicted_class=pred["predicted_class"],
            probability=pred["probability"],
            confidence_label=pred["confidence_label"],
            is_positive=pred["is_positive"],
            risk_level=risk.risk_level,
            requires_professional_review=risk.requires_professional_review,
            risk_reason=risk.reason,
            shap_attributions=pred.get("shap_attributions"),
            diagnosis_summary=summary,
        )
