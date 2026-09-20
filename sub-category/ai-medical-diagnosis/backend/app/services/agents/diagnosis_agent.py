"""Diagnosis / Final Decision Agent (Agent 2).

Processes medical test parameters, laboratory values, dataset-specific ML model predictions,
calibrated confidence scores, and SHAP feature attributions.
"""
from dataclasses import dataclass
from typing import Any, Dict, Optional
from app.ml.adapters.dataset_registry import DatasetRegistry
from app.services import risk_service


@dataclass
class DiagnosisAgentOutput:
    agent: str = "diagnosis"
    status: str = "success"  # "success", "no_dataset", "invalid_input", "error"
    dataset_name: str = "unknown"
    predicted_class: str = "Unknown"
    probability: float = 0.0
    confidence_label: str = "INSUFFICIENT_INFORMATION"
    uncertainty_state: str = "INSUFFICIENT_INFORMATION"
    is_positive: bool = False
    risk_level: str = "UNCERTAIN"
    requires_professional_review: bool = True
    risk_reason: str = ""
    feature_completeness: float = 0.0
    shap_attributions: Optional[Dict[str, float]] = None
    diagnosis_summary: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent": self.agent,
            "status": self.status,
            "dataset_name": self.dataset_name,
            "predicted_class": self.predicted_class,
            "probability": round(self.probability, 4),
            "confidence_label": self.confidence_label,
            "uncertainty_state": self.uncertainty_state,
            "is_positive": self.is_positive,
            "risk_level": self.risk_level,
            "requires_professional_review": self.requires_professional_review,
            "risk_reason": self.risk_reason,
            "feature_completeness": round(self.feature_completeness, 2),
            "shap_attributions": self.shap_attributions,
            "diagnosis_summary": self.diagnosis_summary,
        }


class DiagnosisAgent:
    """Agent 2: Diagnosis / Final Decision Agent."""

    def process(
        self, dataset_name: str, lab_data: Optional[Dict[str, Any]] = None, emergency_flagged: bool = False
    ) -> DiagnosisAgentOutput:
        dataset_key = (dataset_name or "unknown").strip().lower()
        adapter = DatasetRegistry.get(dataset_key)

        if adapter is None:
            return DiagnosisAgentOutput(
                agent="diagnosis",
                status="no_dataset",
                dataset_name=dataset_key,
                predicted_class="Dataset Unavailable",
                probability=0.0,
                confidence_label="INSUFFICIENT_INFORMATION",
                uncertainty_state="INSUFFICIENT_INFORMATION",
                is_positive=False,
                risk_level="UNCERTAIN",
                requires_professional_review=True,
                risk_reason=f"No registered dataset adapter or ML model artifact found for '{dataset_key}'.",
                feature_completeness=0.0,
                shap_attributions=None,
                diagnosis_summary=f"Dataset adapter '{dataset_key}' is not yet available in the registry.",
            )

        clean_lab_data = lab_data if isinstance(lab_data, dict) else {}

        # 1. Run ML prediction via dataset adapter
        try:
            pred = adapter.predict(clean_lab_data)
        except Exception as e:
            return DiagnosisAgentOutput(
                agent="diagnosis",
                status="error",
                dataset_name=dataset_key,
                predicted_class="Inference Error",
                probability=0.0,
                confidence_label="INSUFFICIENT_INFORMATION",
                uncertainty_state="INSUFFICIENT_INFORMATION",
                is_positive=False,
                risk_level="UNCERTAIN",
                requires_professional_review=True,
                risk_reason=f"Inference error during ML evaluation: {str(e)}",
                feature_completeness=0.0,
                shap_attributions=None,
                diagnosis_summary=f"Failed to compute prediction for dataset '{dataset_key}': {str(e)}",
            )

        # 2. Derive risk classification using risk_service
        risk = risk_service.classify(
            probability=pred["probability"],
            confidence_label=pred["confidence_label"],
            emergency_flagged=emergency_flagged,
            is_positive=pred["is_positive"],
        )

        # 3. Formulate diagnosis summary narrative
        summary = (
            f"Dataset [{pred['dataset_name'].upper()}]: Model predicted '{pred['predicted_class']}' "
            f"with probability {pred['probability']:.2f} ({pred['confidence_label']} confidence). "
            f"Risk classified as {risk.risk_level}."
        )

        return DiagnosisAgentOutput(
            agent="diagnosis",
            status="success",
            dataset_name=pred["dataset_name"],
            predicted_class=str(pred["predicted_class"]),
            probability=float(pred["probability"]),
            confidence_label=str(pred["confidence_label"]),
            uncertainty_state=str(pred.get("uncertainty_state", "UNCERTAIN")),
            is_positive=bool(pred["is_positive"]),
            risk_level=str(risk.risk_level),
            requires_professional_review=bool(risk.requires_professional_review),
            risk_reason=str(risk.reason),
            feature_completeness=float(pred.get("feature_completeness", 0.0)),
            shap_attributions=pred.get("shap_attributions"),
            diagnosis_summary=summary,
        )
