"""What-if prediction simulator — a new, deliberately transient feature.

Lets a patient see how changing one of their own lab values would have
changed the model's prediction. No new Prediction, RiskAssessment, or
PredictionExplanation row is ever written — this is a hypothetical
projection, not a new diagnostic result for the patient's record. It
reuses the exact same pure functions the real pipeline uses
(`predict_module.predict`, `confidence_service.classify`,
`risk_service.classify`, `shap_explainer.explain_local`) so a simulated
result can never be computed by different logic than a real one would be.

All four conditions in this system qualify: every model feature maps 1:1
onto a lab test a patient can plausibly imagine changing (cholesterol-like
liver enzymes, thyroid hormone levels, CBC panel values, HbA1c/glucose/
BMI...). Diabetes's `hypertension`/`heart_disease` history flags are
excluded even though they come from a lab-like entry: they're a true/false
answer converted to a 0.0/1.0 numeric feature by a rule specific to
`feature_mapping_diabetes.build_feature_vector` (kept in a *separate* dict
there, `_TRUE_FALSE_LAB_TEST_TO_FEATURE`, precisely so it's easy to leave
out here), not a plain passthrough like every feature actually offered.

cbc is this system's one multi-class condition (9-way Diagnosis) — nothing
here is binary-specific, since `predict_module.predict()` and
`risk_service.classify()` already generalize to it (see their own
docstrings).
"""
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.ml.explainability import shap_explainer
from app.ml.inference import predict as predict_module
from app.ml.inference.feature_mapping_cbc import LAB_TEST_TO_FEATURE as _CBC_LAB_TEST_TO_FEATURE
from app.ml.inference.feature_mapping_diabetes import LAB_TEST_TO_FEATURE as _DIABETES_LAB_TEST_TO_FEATURE
from app.ml.inference.feature_mapping_liver import LAB_TEST_TO_FEATURE as _LIVER_LAB_TEST_TO_FEATURE
from app.ml.inference.feature_mapping_thyroid import LAB_TEST_TO_FEATURE as _THYROID_LAB_TEST_TO_FEATURE
from app.models.patient import Patient
from app.models.prediction import Prediction
from app.services import confidence_service, laboratory_service, prediction_service, risk_service

SIMULATABLE_CONDITIONS = {"diabetes", "liver", "thyroid", "cbc"}

_LAB_TEST_TO_FEATURE_BY_CONDITION: dict[str, dict[str, str]] = {
    "diabetes": dict(_DIABETES_LAB_TEST_TO_FEATURE),
    "liver": dict(_LIVER_LAB_TEST_TO_FEATURE),
    "thyroid": dict(_THYROID_LAB_TEST_TO_FEATURE),
    "cbc": dict(_CBC_LAB_TEST_TO_FEATURE),
}


@dataclass(frozen=True)
class SimulatableFeature:
    feature_name: str
    label: str
    value_type: str
    unit: str | None
    plausible_min: float | None
    plausible_max: float | None
    allowed_values: list[str] | None
    current_value: float | str | None


@dataclass(frozen=True)
class SimulationOptions:
    condition_type: str
    supported: bool
    baseline_probability: float | None
    features: list[SimulatableFeature]


@dataclass(frozen=True)
class SimulationResult:
    predicted_class: str
    probability: float
    baseline_probability: float
    probability_delta: float
    confidence_label: str
    uncertainty_state: str
    risk_level: str
    requires_professional_review: bool
    base_value: float | None
    top_positive_contributors: list[dict]
    top_negative_contributors: list[dict]


def get_options(db: Session, patient: Patient, prediction: Prediction) -> SimulationOptions:
    """`prediction` must already be ownership-checked by the caller (see
    `prediction_service.get_owned_prediction`) — this function trusts it."""
    visit = prediction.visit
    if visit.condition_type not in SIMULATABLE_CONDITIONS:
        return SimulationOptions(
            condition_type=visit.condition_type, supported=False, baseline_probability=None, features=[]
        )

    base_values, _ = prediction_service.build_feature_vector_for_visit(db, visit)
    reference_config = laboratory_service.get_reference_config(visit.condition_type)
    lab_test_to_feature = _LAB_TEST_TO_FEATURE_BY_CONDITION[visit.condition_type]

    features = []
    for test_name, feature_name in lab_test_to_feature.items():
        test_config = reference_config.get(test_name, {})
        features.append(
            SimulatableFeature(
                feature_name=feature_name,
                label=test_name,
                value_type=test_config.get("value_type", "numeric"),
                unit=test_config.get("unit"),
                plausible_min=test_config.get("plausible_min"),
                plausible_max=test_config.get("plausible_max"),
                allowed_values=test_config.get("allowed_values"),
                current_value=base_values.get(feature_name),
            )
        )

    return SimulationOptions(
        condition_type=visit.condition_type,
        supported=True,
        baseline_probability=float(prediction.probability),
        features=features,
    )


def simulate(
    db: Session, patient: Patient, prediction: Prediction, overrides: dict[str, float | str]
) -> SimulationResult:
    """`prediction` must already be ownership-checked by the caller."""
    visit = prediction.visit
    if visit.condition_type not in SIMULATABLE_CONDITIONS:
        raise AppError(
            "SIMULATION_NOT_SUPPORTED",
            f"The what-if simulator is not available for condition_type='{visit.condition_type}'.",
            409,
        )

    base_values, feature_columns = prediction_service.build_feature_vector_for_visit(db, visit)
    allowed_features = set(_LAB_TEST_TO_FEATURE_BY_CONDITION[visit.condition_type].values())

    invalid_keys = set(overrides) - allowed_features
    if invalid_keys:
        raise AppError(
            "INVALID_SIMULATION_FEATURE",
            f"These fields cannot be simulated: {', '.join(sorted(invalid_keys))}.",
            422,
        )

    simulated_values = {**base_values, **overrides}

    try:
        generic_class, class_probabilities = predict_module.predict(
            visit.condition_type, feature_columns, simulated_values
        )
    except predict_module.NoTrainedModelError as exc:
        raise AppError("NO_TRAINED_MODEL", str(exc), 503) from exc
    except (ValueError, KeyError) as exc:
        raise AppError(
            "SIMULATION_FAILED", "Could not compute a simulated prediction with those values.", 422
        ) from exc

    probability = class_probabilities[generic_class]
    predicted_class = prediction_service.label_for_prediction(visit.condition_type, generic_class)

    completeness = sum(1 for v in simulated_values.values() if v is not None) / len(feature_columns)
    confidence_label, uncertainty_state = confidence_service.classify(probability, completeness)
    risk_result = risk_service.classify(
        probability,
        confidence_label,
        visit.requires_professional_review,
        prediction_service.is_positive_class(visit.condition_type, generic_class),
    )

    try:
        explanation = shap_explainer.explain_local(visit.condition_type, feature_columns, simulated_values)
        base_value = explanation["base_value"]
        top_positive = explanation["top_positive_contributors"]
        top_negative = explanation["top_negative_contributors"]
    except shap_explainer.NoTrainedModelError:
        base_value, top_positive, top_negative = None, [], []

    baseline_probability = float(prediction.probability)
    return SimulationResult(
        predicted_class=predicted_class,
        probability=probability,
        baseline_probability=baseline_probability,
        probability_delta=probability - baseline_probability,
        confidence_label=confidence_label,
        uncertainty_state=uncertainty_state,
        risk_level=risk_result.risk_level,
        requires_professional_review=risk_result.requires_professional_review,
        base_value=base_value,
        top_positive_contributors=top_positive,
        top_negative_contributors=top_negative,
    )
