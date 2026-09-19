"""Visit lifecycle state machine (master prompt §44, review-brief §4-5;
`docs/19-risk-register.md`'s "no assessment state machine" finding, closed
here). Deliberately a dependency-free leaf module — it only touches the
`Visit` model, never another service — because `symptom_service`,
`rule_engine_service`, `laboratory_service`, `voice_service`, and
`prediction_service` all need to call into it, and `visit_service` already
depends on every one of *them* (`visit_service.list_visits`/`compare_visits`,
Phase 19). If this lived in `visit_service.py` instead, those five modules
importing it back would be a circular import.

**Five states, not the review brief's original nineteen** — each one is
backed by a real, already-existing guard condition some service already
computes for its own purposes, rather than inventing granularity (e.g. a
separate `VALIDATING` state) with nothing that actually sets or reads it.
`MODEL_UNAVAILABLE` and `VALIDATION_FAILED` from that original state list
are deliberately *not* persisted states here: both are transient
properties of one request (a 503/409 response), not a fact about the
visit's own progress — a visit whose data was already valid stays exactly
that valid whether or not this particular prediction attempt succeeded, so
persisting a "the last attempt failed" state on the visit itself would be
actively misleading on retry. `requires_professional_review` (existing,
§39) is a separate, orthogonal boolean, not folded into this enum, for the
same "don't conflate two different concepts" reason `confidence_label` and
`uncertainty_state` stayed two separate columns in Phase 15.
"""
from app.core.exceptions import AppError
from app.models.visit import Visit

DRAFT = "draft"
DATA_COLLECTION = "data_collection"
READY_FOR_PREDICTION = "ready_for_prediction"
PREDICTED = "predicted"
CANCELLED = "cancelled"

# Order matters for the "what step do I resume at" mapping the frontend
# uses (see frontend/lib/visitResume.ts) — not for guarding transitions
# below, which key off TERMINAL instead.
ALL_STATUSES = (DRAFT, DATA_COLLECTION, READY_FOR_PREDICTION, PREDICTED, CANCELLED)

# Once a visit reaches one of these, nothing may move it again — matches
# this project's own risk-register guard table: "never available once
# COMPLETED" (PREDICTED is this state machine's terminal-success
# equivalent of the review brief's COMPLETED).
TERMINAL = frozenset({PREDICTED, CANCELLED})


class InvalidTransitionError(Exception):
    """Raised only for a genuinely impossible call (an unrecognized status
    string) — moving between the four non-terminal statuses is always
    allowed in either direction, since each one is a *recomputed* fact
    ("is this visit's data currently complete enough to predict?"), not a
    one-way ratchet. A patient adding a new symptom that recommends one
    more, not-yet-entered test correctly moves a visit back from
    READY_FOR_PREDICTION to DATA_COLLECTION — that is the state machine
    working correctly, not a regression bug. Never reachable through a real
    API call (every call site here passes one of this module's own
    constants) — this only guards against a future bug in this codebase
    itself, not bad user input, so it deliberately isn't an `AppError`; the
    global unhandled-exception handler still turns it into a safe 500
    rather than a leaked stack trace if it's ever somehow triggered."""

    def __init__(self, status: str):
        super().__init__(f"{status!r} is not a valid visit status.")
        self.status = status


def set_status(visit: Visit, new_status: str) -> None:
    """Mutates the already-session-tracked `visit` object only — no `db`
    parameter, since there's nothing to query here and SQLAlchemy's unit of
    work picks up the attribute change on the caller's own next
    `db.flush()`/`db.commit()`. Callers own that commit, exactly like every
    other same-transaction field mutation in this codebase (e.g.
    `rule_engine_service.generate_recommendations` setting
    `visit.requires_professional_review` before its own `db.commit()`)."""
    if new_status not in ALL_STATUSES:
        raise InvalidTransitionError(new_status)
    if visit.status in TERMINAL:
        return  # terminal states are sticky — see module docstring
    visit.status = new_status


def cancel(visit: Visit) -> None:
    """Owner-initiated abandonment. Rejected once a visit has already
    reached its terminal success state — matches `set_status`'s own
    stickiness, but raises instead of silently no-op-ing, since a caller
    explicitly asking to cancel deserves to know it didn't happen."""
    if visit.status == PREDICTED:
        raise AppError(
            "VISIT_ALREADY_PREDICTED",
            "This visit already has a prediction and cannot be cancelled.",
            409,
        )
    if visit.status == CANCELLED:
        return  # already cancelled — idempotent, not an error
    visit.status = CANCELLED
