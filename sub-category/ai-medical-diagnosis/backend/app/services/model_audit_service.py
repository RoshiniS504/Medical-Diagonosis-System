"""Doctor-override model-accuracy audit — a new feature, not part of the
original master prompt.

Every trained model already has offline validation/test-set metrics
(app/ml/registry/<version>/evaluation.json) — but those only measure
accuracy against a historical dataset split, never against real-world
clinical judgment made after deployment. This module turns
`Consultation.ai_agreement` (the doctor's own explicit judgment of whether
their assessment agrees with the AI prediction shown for the same visit)
into an aggregate, doctor-facing "real-world accuracy" signal: how often a
qualified doctor's independent read actually matched the model, broken
down by condition and by the model's own confidence label.

Deliberately doctor-facing and system-wide, not scoped to one doctor's own
patients — every doctor account is already provisioned by an administrator
rather than self-registered (never anonymous), and this is aggregate,
patient-anonymous counts only, never any individual patient's record. No
new admin role exists in this system, and inventing one for a single
report would be disproportionate; opening this to any authenticated
doctor is the appropriately-scoped choice here.
"""
from collections import defaultdict
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.appointment import Appointment
from app.models.consultation import Consultation
from app.models.prediction import Prediction
from app.models.visit import Visit


@dataclass(frozen=True)
class AgreementCounts:
    reviewed_count: int
    agrees_count: int
    disagrees_count: int
    uncertain_count: int
    agreement_rate: float | None


@dataclass(frozen=True)
class ConditionAuditBreakdown(AgreementCounts):
    condition_type: str


@dataclass(frozen=True)
class ConfidenceAuditBreakdown(AgreementCounts):
    confidence_label: str


@dataclass(frozen=True)
class ModelAuditSummary:
    overall: AgreementCounts
    by_condition: list[ConditionAuditBreakdown]
    by_confidence: list[ConfidenceAuditBreakdown]


def _agreement_rate(agrees: int, disagrees: int) -> float | None:
    """Uncertain reviews are excluded from the rate itself (neither a hit
    nor a miss) but still counted in reviewed_count, same spirit as
    excluding INSUFFICIENT_INFORMATION from a forced confidence label
    elsewhere in this project."""
    total = agrees + disagrees
    return round(agrees / total, 4) if total > 0 else None


def _counts_to_breakdown(counts: dict[str, int]) -> AgreementCounts:
    agrees = counts.get("agrees", 0)
    disagrees = counts.get("disagrees", 0)
    uncertain = counts.get("uncertain", 0)
    return AgreementCounts(
        reviewed_count=agrees + disagrees + uncertain,
        agrees_count=agrees,
        disagrees_count=disagrees,
        uncertain_count=uncertain,
        agreement_rate=_agreement_rate(agrees, disagrees),
    )


def get_model_audit_summary(db: Session) -> ModelAuditSummary:
    # Postgres DISTINCT ON, matching this project's existing "Postgres-
    # native, not portable-SQL" convention: the latest Prediction per
    # visit — the one that would have been on screen when the doctor
    # actually reviewed the case — same "latest row is authoritative"
    # rule prediction_service.get_latest_prediction applies per-visit.
    latest_predictions = (
        db.query(Prediction)
        .order_by(Prediction.visit_id, Prediction.created_at.desc())
        .distinct(Prediction.visit_id)
        .subquery()
    )

    rows = (
        db.query(Consultation.ai_agreement, Visit.condition_type, latest_predictions.c.confidence_label)
        .join(Appointment, Consultation.appointment_id == Appointment.id)
        .join(Visit, Appointment.visit_id == Visit.id)
        .join(latest_predictions, latest_predictions.c.visit_id == Visit.id)
        .filter(Consultation.ai_agreement.isnot(None))
        .all()
    )

    overall_counts: dict[str, int] = defaultdict(int)
    by_condition_counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    by_confidence_counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

    for ai_agreement, condition_type, confidence_label in rows:
        overall_counts[ai_agreement] += 1
        by_condition_counts[condition_type][ai_agreement] += 1
        by_confidence_counts[confidence_label][ai_agreement] += 1

    return ModelAuditSummary(
        overall=_counts_to_breakdown(overall_counts),
        by_condition=[
            ConditionAuditBreakdown(condition_type=condition_type, **_counts_to_breakdown(counts).__dict__)
            for condition_type, counts in sorted(by_condition_counts.items())
        ],
        by_confidence=[
            ConfidenceAuditBreakdown(confidence_label=confidence_label, **_counts_to_breakdown(counts).__dict__)
            for confidence_label, counts in sorted(by_confidence_counts.items())
        ],
    )
