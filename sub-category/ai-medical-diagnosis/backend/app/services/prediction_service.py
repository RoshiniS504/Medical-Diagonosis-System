"""Runs the ML prediction step (master prompt §31-33) once a visit's
recommended lab tests are all valid. Never retrains; never fakes a
prediction if no model is registered yet (app.ml.inference.predict.NoTrainedModelError
is surfaced as a clear 503, not a fabricated result).

Four conditions are wired up: diabetes, liver, thyroid, cbc — all lab-based
(no voice/acoustic condition in this system). `_build_feature_vector` is
the single dispatch point.

`cbc` is this system's one genuinely multi-class condition (9-way
Diagnosis, not present/absent) — `app.ml.inference.predict.predict()`
returns every class's probability, and `_is_positive_class` below is what
lets `risk_service` (which only understands "is this a bad finding")
generalize to it: "Healthy" is the negative/baseline class, any of the
other 8 diagnoses counts as positive.

Phase 16 (SHAP, `app/services/shap_service.py`) and Phase 17 (Risk engine,
`app/services/risk_service.py`): the local explanation and risk assessment
are both generated in the same transaction as the Prediction row itself
(NFR-014 groups prediction + confidence + risk + SHAP into one
transactional write) — see `run_prediction`'s flush-then-generate-then-commit
sequencing below.
"""
import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.ml.inference import predict as predict_module
from app.ml.inference.feature_mapping_cbc import build_feature_vector as build_cbc_feature_vector
from app.ml.inference.feature_mapping_diabetes import build_feature_vector as build_diabetes_feature_vector
from app.ml.inference.feature_mapping_liver import build_feature_vector as build_liver_feature_vector
from app.ml.inference.feature_mapping_thyroid import build_feature_vector as build_thyroid_feature_vector
from app.ml.preprocessing.pipeline_cbc import FEATURE_COLUMNS as CBC_FEATURE_COLUMNS
from app.ml.preprocessing.pipeline_diabetes import FEATURE_COLUMNS as DIABETES_FEATURE_COLUMNS
from app.ml.preprocessing.pipeline_liver import FEATURE_COLUMNS as LIVER_FEATURE_COLUMNS
from app.ml.preprocessing.pipeline_thyroid import FEATURE_COLUMNS as THYROID_FEATURE_COLUMNS
from app.models.model_version import ModelVersion
from app.models.patient import Patient
from app.models.prediction import Prediction
from app.models.visit import Visit
from app.services import (
    audit_service,
    confidence_service,
    laboratory_service,
    risk_service,
    shap_service,
    visit_state,
)

# Maps predict.py's generic class labels onto condition-specific,
# human-readable prediction labels for the doctor-facing API response and
# PDF report — never shown to the patient directly (see the
# patient-disclosure redaction in app/api/routes/predictions.py).
# cbc's raw class labels (e.g. "Iron deficiency anemia") are already
# human-readable, so it has no entry here — label_for_prediction() falls
# through to the raw string unchanged.
_CONDITION_LABELS: dict[str, dict[str, str]] = {
    "diabetes": {"positive": "diabetes_present", "negative": "no_diabetes"},
    "liver": {"positive": "liver_disease_present", "negative": "no_liver_disease"},
    "thyroid": {"positive": "thyroid_abnormality_detected", "negative": "no_thyroid_abnormality"},
}

# The negative/baseline class per condition, for risk_service's
# "is this a bad finding" question — see module docstring.
_NEGATIVE_CLASS: dict[str, str] = {
    "diabetes": "negative",
    "liver": "negative",
    "thyroid": "negative",
    "cbc": "Healthy",
}


def _is_data_ready(db: Session, visit: Visit) -> bool:
    """The Data Validation gate (master prompt's pipeline: ... -> Data
    Validation -> ML Prediction) — every recommended lab test must be
    valid before a prediction can run."""
    return laboratory_service.recommended_tests_all_valid(db, visit)


def _build_feature_vector(db: Session, visit: Visit):
    laboratory_results = laboratory_service.get_results_for_visit(db, visit)

    if visit.condition_type == "diabetes":
        return build_diabetes_feature_vector(visit.patient, laboratory_results), DIABETES_FEATURE_COLUMNS

    if visit.condition_type == "liver":
        return build_liver_feature_vector(visit.patient, laboratory_results), LIVER_FEATURE_COLUMNS

    if visit.condition_type == "thyroid":
        return build_thyroid_feature_vector(visit.patient, laboratory_results), THYROID_FEATURE_COLUMNS

    if visit.condition_type == "cbc":
        return build_cbc_feature_vector(visit.patient, laboratory_results), CBC_FEATURE_COLUMNS

    raise AppError(
        "CONDITION_NOT_YET_SUPPORTED",
        f"Predictions for '{visit.condition_type}' are not implemented yet.",
        501,
    )


def build_feature_vector_for_visit(db: Session, visit: Visit) -> tuple[dict[str, float | str | None], list[str]]:
    """Public wrapper around `_build_feature_vector` for callers that need
    the same feature values a real prediction would use, without running
    one — currently only `simulation_service`'s what-if simulator, which
    starts from a visit's real values and overrides a subset of them."""
    vector, feature_columns = _build_feature_vector(db, visit)
    return vector.values, feature_columns


def label_for_prediction(condition_type: str, generic_class: str) -> str:
    labels = _CONDITION_LABELS.get(condition_type)
    if labels is None:
        return generic_class
    return labels.get(generic_class, generic_class)


def is_positive_class(condition_type: str, generic_class: str) -> bool:
    """Whether `generic_class` is a "bad finding" for this condition, for
    risk_service — never inferred from the probability number itself (see
    risk_service.classify's docstring for why that broke for cbc)."""
    return generic_class != _NEGATIVE_CLASS.get(condition_type, "negative")


def run_prediction(db: Session, visit: Visit, ip_address: str | None = None) -> Prediction:
    if not _is_data_ready(db, visit):
        raise AppError(
            "LABORATORY_DATA_INCOMPLETE",
            "All recommended tests must have valid laboratory results before a prediction can be generated.",
            409,
        )

    feature_vector, feature_columns = _build_feature_vector(db, visit)

    try:
        generic_class, class_probabilities = predict_module.predict(
            visit.condition_type, feature_columns, feature_vector.values
        )
    except predict_module.NoTrainedModelError as exc:
        raise AppError("NO_TRAINED_MODEL", str(exc), 503)

    probability = class_probabilities[generic_class]
    predicted_class = label_for_prediction(visit.condition_type, generic_class)

    model_version = predict_module.current_model_version(visit.condition_type)
    model_version_row = db.query(ModelVersion).filter(ModelVersion.version == model_version).first()

    confidence_label, uncertainty_state = confidence_service.classify(probability, feature_vector.completeness)

    record = Prediction(
        visit_id=visit.id,
        model_version_id=model_version_row.id if model_version_row else None,
        model_version=model_version,
        predicted_class=predicted_class,
        probability=probability,
        class_probabilities={
            label_for_prediction(visit.condition_type, cls): p for cls, p in class_probabilities.items()
        },
        feature_completeness=feature_vector.completeness,
        missing_features=feature_vector.missing_features,
        confidence_label=confidence_label,
        uncertainty_state=uncertainty_state,
    )

    try:
        db.add(record)
        db.flush()  # assigns record.id without committing, so the rows below can reference it
        risk_service.generate_risk_assessment(
            db,
            record,
            visit.requires_professional_review,
            is_positive_class(visit.condition_type, generic_class),
        )
        shap_service.generate_local_explanation(
            db, record, visit.condition_type, feature_columns, feature_vector.values
        )
        visit_state.set_status(visit, visit_state.PREDICTED)
        audit_service.log_action(
            db,
            user_id=visit.patient.user_id,
            action="prediction_generated",
            resource_type="prediction",
            resource_id=record.id,
            ip_address=ip_address,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(record)
    return record


def get_latest_prediction(db: Session, visit: Visit) -> Prediction | None:
    return (
        db.query(Prediction)
        .filter(Prediction.visit_id == visit.id)
        .order_by(Prediction.created_at.desc())
        .first()
    )


def get_owned_prediction(db: Session, patient: Patient, prediction_id: uuid.UUID) -> Prediction:
    """Ownership-scoped fetch for GET /api/v1/explanations/{prediction_id} —
    same 404-not-403 pattern as visit_service.get_owned_visit (never
    confirm to the caller that another patient's prediction exists)."""
    prediction = (
        db.query(Prediction)
        .join(Visit, Prediction.visit_id == Visit.id)
        .filter(Prediction.id == prediction_id, Visit.patient_id == patient.id)
        .first()
    )
    if prediction is None:
        raise AppError("PREDICTION_NOT_FOUND", "Prediction not found.", 404)
    return prediction
