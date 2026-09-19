"""app/services/confidence_service.py (Phase 15, master prompt §27/§36).

Uses the settings defaults directly (CONFIDENCE_THRESHOLD_HIGH=0.75,
CONFIDENCE_THRESHOLD_MODERATE=0.55, COMPLETENESS_THRESHOLD_INSUFFICIENT=0.75
— no .env file exists in this test environment, so pydantic-settings falls
back to app/core/config.py's class defaults) rather than monkeypatching
them, so this suite also doubles as a check that those specific default
values behave as documented in docs/11-confidence-risk.md.
"""
from app.core.config import settings
from app.services import confidence_service


def test_defaults_match_documented_thresholds():
    # If these ever drift from docs/11-confidence-risk.md's worked example,
    # every other assertion below (which relies on these exact numbers)
    # would need updating too — asserted explicitly so that drift is
    # caught here first, not as a confusing failure in an unrelated test.
    assert settings.confidence_threshold_high == 0.75
    assert settings.confidence_threshold_moderate == 0.55
    assert settings.completeness_threshold_insufficient == 0.75


def test_confidence_score_is_symmetric_around_the_decision_boundary():
    # A raw probability of 0.1 is just as confident a (negative) prediction
    # as 0.9 is a (positive) one — thresholding raw probability directly,
    # instead of confidence_score, would wrongly call 0.1 "low confidence".
    assert confidence_service.confidence_score(0.9) == confidence_service.confidence_score(0.1)
    assert confidence_service.confidence_score(0.5) == 0.5


def test_high_confidence_positive_and_negative_predictions():
    assert confidence_service.classify(0.9, 1.0) == ("HIGH", "CONFIDENT")
    assert confidence_service.classify(0.1, 1.0) == ("HIGH", "CONFIDENT")


def test_moderate_confidence():
    assert confidence_service.classify(0.65, 1.0) == ("MODERATE", "MODERATE_CONFIDENCE")


def test_low_confidence():
    assert confidence_service.classify(0.52, 1.0) == ("LOW", "UNCERTAIN")


def test_high_threshold_boundary_is_inclusive():
    assert confidence_service.classify(0.75, 1.0)[0] == "HIGH"
    assert confidence_service.classify(0.749999, 1.0)[0] == "MODERATE"


def test_moderate_threshold_boundary_is_inclusive():
    assert confidence_service.classify(0.55, 1.0)[0] == "MODERATE"
    assert confidence_service.classify(0.549999, 1.0)[0] == "LOW"


def test_insufficient_information_overrides_a_strong_probability():
    # Even a near-certain raw probability must not be presented as HIGH
    # confidence when too much input data was missing (§27) — this is the
    # exact scenario docs/19-risk-register.md documents for parkinsons when
    # DFA/D2 both fail to converge (16/22 ≈ 0.727 feature completeness).
    assert confidence_service.classify(0.99, 16 / 22) == ("INSUFFICIENT_INFORMATION", "INSUFFICIENT_INFORMATION")


def test_completeness_threshold_boundary_is_exclusive():
    # feature_completeness == the threshold itself is *not* insufficient —
    # matches parkinsons' best-case 18/22 ≈ 0.818 comfortably clearing it,
    # and documents that the comparison is strictly "<", not "<=".
    assert confidence_service.classify(0.9, 0.75)[0] != "INSUFFICIENT_INFORMATION"
    assert confidence_service.classify(0.9, 18 / 22)[0] != "INSUFFICIENT_INFORMATION"
