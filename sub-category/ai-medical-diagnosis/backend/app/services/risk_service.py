"""Risk Engine (master prompt §37-39, Phase 17, docs/11-confidence-risk.md).
A single flat module — no separate ml-layer/service-layer split like
confidence/SHAP, since this service loads no model artifact at all; it's
pure logic over what Phases 14-16 already computed (`probability`,
`confidence_label`) plus `visits.requires_professional_review` (the
Phase 8 emergency-pattern flag).

**Why no new configurable threshold was added here**, unlike Phases 15/36's
`CONFIDENCE_THRESHOLD_HIGH`/`_MODERATE`: `risk_level` is derived purely from
categories that are *already* thresholded (`confidence_label`) plus the
prediction's sign (`probability >= 0.5`) — introducing a second, separate
numeric threshold here would just be a duplicate, disconnected knob for the
same underlying probability, risking the two silently drifting apart. If a
future need for an independent risk-specific threshold ever arises, add
one then, deliberately — not preemptively.

Generated synchronously inside `prediction_service.run_prediction`, in the
same transaction as the Prediction row, its confidence label, and its SHAP
explanation (NFR-014: "prediction + confidence + risk + SHAP ... are
transactional"). `GET /api/v1/risk/{prediction_id}` is a pure read of the
already-stored row, same pattern as `GET /api/v1/explanations/{prediction_id}`.
"""
import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.prediction import Prediction
from app.models.risk_assessment import RiskAssessment

RISK_LEVELS = ("LOW", "MODERATE", "HIGH", "UNCERTAIN")


@dataclass(frozen=True)
class RiskResult:
    risk_level: str
    requires_professional_review: bool
    reason: str


def classify(probability: float, confidence_label: str, emergency_flagged: bool, is_positive: bool) -> RiskResult:
    """Pure function, condition-agnostic.

    `is_positive` is passed in explicitly rather than derived from
    `probability >= 0.5` — that inference broke the moment `probability`
    started meaning "confidence in whichever class the model actually
    predicted" (app/ml/inference/predict.py's multi-class generalization),
    not always "probability of the positive/disease-present class": a
    92%-confident "Healthy" cbc prediction has `probability=0.92` but is
    obviously LOW risk, not HIGH. The caller (prediction_service.py,
    simulation_service.py) already knows which raw class was predicted and
    which one is that condition's negative/healthy baseline, so it decides
    `is_positive` once, correctly, rather than this function re-deriving
    it wrongly from a number that no longer implies it.

    Precedence (safety-first, matching docs/11-confidence-risk.md exactly):
    1. An emergency-warning symptom pattern already flagged the visit
       (Phase 8) → HIGH risk, review required, regardless of what the
       model itself concluded (§39: no diagnosis attempted for an
       emergency — this assessment explicitly does not lean on the
       prediction's own confidence to decide risk in that case).
    2. LOW confidence or INSUFFICIENT_INFORMATION → UNCERTAIN risk, review
       required. The system must not force a confident-sounding risk
       level out of a prediction it isn't confident in (§27, §37).
    3. Otherwise: HIGH confidence + a positive prediction is HIGH risk;
       HIGH confidence + a negative prediction is LOW risk; anything at
       MODERATE confidence lands in MODERATE risk regardless of direction
       — the model isn't sure enough, either way, to justify a strong LOW
       or HIGH label. `requires_professional_review` is then true whenever
       `risk_level` isn't LOW, **or** the prediction is positive at all
       (even at moderate confidence) — a positive finding is never quietly
       waved through without a review flag, matching §37's "must not
       falsely reassure."
    """
    if emergency_flagged:
        return RiskResult(
            "HIGH",
            True,
            "An emergency-warning symptom pattern was detected during intake; immediate "
            "professional or emergency care is recommended regardless of this prediction.",
        )

    if confidence_label in ("LOW", "INSUFFICIENT_INFORMATION"):
        reason = (
            "Too much input data was missing to assess risk reliably."
            if confidence_label == "INSUFFICIENT_INFORMATION"
            else "The model's confidence in this prediction is too low to assess risk reliably."
        )
        return RiskResult("UNCERTAIN", True, reason)

    is_high_confidence = confidence_label == "HIGH"

    if is_positive and is_high_confidence:
        risk_level = "HIGH"
        reason = "The model predicts the condition is present with high confidence."
    elif not is_positive and is_high_confidence:
        risk_level = "LOW"
        reason = "The model predicts the condition is absent with high confidence."
    else:
        risk_level = "MODERATE"
        reason = (
            "The model predicts the condition is present, but with only moderate confidence."
            if is_positive
            else "The model predicts the condition is absent, but with only moderate confidence."
        )

    requires_review = risk_level != "LOW" or is_positive
    return RiskResult(risk_level, requires_review, reason)


def generate_risk_assessment(
    db: Session, prediction: Prediction, emergency_flagged: bool, is_positive: bool
) -> RiskAssessment:
    """Called only from prediction_service.run_prediction, in the same
    transaction as the Prediction row itself."""
    result = classify(float(prediction.probability), prediction.confidence_label, emergency_flagged, is_positive)
    record = RiskAssessment(
        prediction_id=prediction.id,
        risk_level=result.risk_level,
        requires_professional_review=result.requires_professional_review,
        reason=result.reason,
    )
    db.add(record)
    db.flush()
    return record


def get_risk_assessment(db: Session, prediction_id: uuid.UUID) -> RiskAssessment | None:
    return db.query(RiskAssessment).filter(RiskAssessment.prediction_id == prediction_id).first()
