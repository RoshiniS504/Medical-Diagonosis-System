"""SHAP explanation orchestration (master prompt §34-35, Phase 16,
docs/10-xai-methodology.md). DB-aware layer over
app/ml/explainability/shap_explainer.py — same split as
app/services/prediction_service.py over app/ml/inference/predict.py.

Local explanations are generated synchronously from within
`prediction_service.run_prediction` (NFR-014 groups prediction +
confidence + SHAP into one transactional write) and persisted; reading one
back is a pure lookup, never a recomputation. Global explanations are
precomputed once per trained model version at training time
(`train_<condition>.py`) and read directly from that version's file
artifact — `get_global_explanation` never touches the database.
"""
import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.ml.explainability import shap_explainer
from app.models.prediction import Prediction
from app.models.prediction_explanation import PredictionExplanation


def generate_local_explanation(
    db: Session,
    prediction: Prediction,
    model_name: str,
    feature_columns: list[str],
    values: dict[str, float | str | None],
) -> PredictionExplanation:
    """Called only from prediction_service.run_prediction, in the same
    request/transaction as the Prediction row itself — never lazily on
    first read (see module docstring)."""
    try:
        result = shap_explainer.explain_local(model_name, feature_columns, values)
    except shap_explainer.NoTrainedModelError as exc:
        # A model was just used to predict successfully, so this should be
        # unreachable in practice — it only happens for a model trained
        # before Phase 16 existed (docs/19-risk-register.md). Surfaced as a
        # clear error, never silently skipped so the prediction "succeeds"
        # without the explanation FR-015 promises for every prediction.
        raise AppError("NO_SHAP_BACKGROUND", str(exc), 503) from exc

    record = PredictionExplanation(
        prediction_id=prediction.id,
        explanation_type="local",
        shap_values=result,
    )
    db.add(record)
    db.flush()
    return record


def get_local_explanation(db: Session, prediction_id: uuid.UUID) -> PredictionExplanation | None:
    return (
        db.query(PredictionExplanation)
        .filter(
            PredictionExplanation.prediction_id == prediction_id,
            PredictionExplanation.explanation_type == "local",
        )
        .order_by(PredictionExplanation.created_at.desc())
        .first()
    )


def get_global_explanation(model_name: str) -> dict:
    try:
        return shap_explainer.explain_global(model_name)
    except shap_explainer.NoTrainedModelError as exc:
        raise AppError("NO_TRAINED_MODEL", str(exc), 503) from exc
