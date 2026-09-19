"""Pure-logic tests for app/services/visit_state.py (audit finding G-01,
closed this session). No DB — `Visit` is instantiated directly and its
`.status` attribute inspected, since `set_status`/`cancel` never query
anything, mirroring test_risk_service.py's "pure function, direct unit
test" pattern.
"""
import pytest

from app.core.exceptions import AppError
from app.models.visit import Visit
from app.services import visit_state


def _visit(status: str) -> Visit:
    return Visit(condition_type="heart_disease", status=status)


@pytest.mark.parametrize(
    "from_status,to_status",
    [
        (visit_state.DRAFT, visit_state.DATA_COLLECTION),
        (visit_state.DATA_COLLECTION, visit_state.READY_FOR_PREDICTION),
        # Not a one-way ratchet: a new symptom recommending an unmet test
        # correctly moves a visit backward from READY_FOR_PREDICTION to
        # DATA_COLLECTION — see visit_state.py's module docstring.
        (visit_state.READY_FOR_PREDICTION, visit_state.DATA_COLLECTION),
        (visit_state.DATA_COLLECTION, visit_state.DRAFT),
    ],
)
def test_set_status_moves_freely_between_non_terminal_states(from_status, to_status):
    visit = _visit(from_status)
    visit_state.set_status(visit, to_status)
    assert visit.status == to_status


@pytest.mark.parametrize("terminal_status", [visit_state.PREDICTED, visit_state.CANCELLED])
def test_set_status_is_sticky_once_terminal(terminal_status):
    visit = _visit(terminal_status)
    visit_state.set_status(visit, visit_state.DATA_COLLECTION)
    assert visit.status == terminal_status  # unchanged


def test_set_status_rejects_an_unrecognized_status():
    visit = _visit(visit_state.DRAFT)
    with pytest.raises(visit_state.InvalidTransitionError):
        visit_state.set_status(visit, "not_a_real_status")
    assert visit.status == visit_state.DRAFT  # untouched by the rejected call


@pytest.mark.parametrize(
    "status", [visit_state.DRAFT, visit_state.DATA_COLLECTION, visit_state.READY_FOR_PREDICTION]
)
def test_cancel_succeeds_from_any_non_terminal_status(status):
    visit = _visit(status)
    visit_state.cancel(visit)
    assert visit.status == visit_state.CANCELLED


def test_cancel_is_idempotent_when_already_cancelled():
    visit = _visit(visit_state.CANCELLED)
    visit_state.cancel(visit)  # must not raise
    assert visit.status == visit_state.CANCELLED


def test_cancel_rejects_a_visit_that_already_has_a_prediction():
    visit = _visit(visit_state.PREDICTED)
    with pytest.raises(AppError) as exc_info:
        visit_state.cancel(visit)
    assert exc_info.value.code == "VISIT_ALREADY_PREDICTED"
    assert visit.status == visit_state.PREDICTED  # unchanged
