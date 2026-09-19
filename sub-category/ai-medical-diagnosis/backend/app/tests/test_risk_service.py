"""app/services/risk_service.py (Phase 17, master prompt §37-39, updated
for the multi-class generalization in app/ml/inference/predict.py). Pure
logic, no DB/model loading — `is_positive` is passed explicitly rather
than derived from `probability >= 0.5` since "probability" now means
"confidence in whichever class was predicted," which isn't always the
positive/disease-present class (see risk_service.classify's docstring).
"""
from app.services import risk_service


def test_emergency_flag_overrides_everything_else():
    # Even a confidently-negative prediction must not suppress the
    # emergency signal (§39: no diagnosis attempted, no false reassurance).
    result = risk_service.classify(
        probability=0.95, confidence_label="HIGH", emergency_flagged=True, is_positive=False
    )
    assert result.risk_level == "HIGH"
    assert result.requires_professional_review is True
    assert "emergency" in result.reason.lower()


def test_low_confidence_is_uncertain_risk():
    result = risk_service.classify(
        probability=0.9, confidence_label="LOW", emergency_flagged=False, is_positive=True
    )
    assert result.risk_level == "UNCERTAIN"
    assert result.requires_professional_review is True
    assert "confidence" in result.reason.lower()


def test_insufficient_information_is_uncertain_risk():
    result = risk_service.classify(
        probability=0.9, confidence_label="INSUFFICIENT_INFORMATION", emergency_flagged=False, is_positive=True
    )
    assert result.risk_level == "UNCERTAIN"
    assert result.requires_professional_review is True
    assert "missing" in result.reason.lower()


def test_high_confidence_positive_is_high_risk_and_requires_review():
    result = risk_service.classify(
        probability=0.9, confidence_label="HIGH", emergency_flagged=False, is_positive=True
    )
    assert result.risk_level == "HIGH"
    assert result.requires_professional_review is True


def test_high_confidence_negative_is_low_risk_and_no_review():
    result = risk_service.classify(
        probability=0.95, confidence_label="HIGH", emergency_flagged=False, is_positive=False
    )
    assert result.risk_level == "LOW"
    assert result.requires_professional_review is False


def test_moderate_confidence_positive_is_moderate_risk_but_still_requires_review():
    # A positive finding is never quietly waved through, even at only
    # moderate confidence (§37: must not falsely reassure).
    result = risk_service.classify(
        probability=0.7, confidence_label="MODERATE", emergency_flagged=False, is_positive=True
    )
    assert result.risk_level == "MODERATE"
    assert result.requires_professional_review is True


def test_moderate_confidence_negative_is_moderate_risk_and_still_requires_review():
    # Any non-LOW risk_level requires review regardless of direction —
    # MODERATE confidence is never confident enough to waive review either
    # way (this is what `risk_level != "LOW" or is_positive` actually
    # reduces to, since risk_level == "MODERATE" already makes the first
    # operand true on its own).
    result = risk_service.classify(
        probability=0.7, confidence_label="MODERATE", emergency_flagged=False, is_positive=False
    )
    assert result.risk_level == "MODERATE"
    assert result.requires_professional_review is True


def test_high_confidence_healthy_multiclass_prediction_is_low_risk_not_high():
    # The exact regression this signature change fixes: a 92%-confident
    # "Healthy" cbc prediction has a high `probability` number but must
    # never read as HIGH risk just because the number is large.
    result = risk_service.classify(
        probability=0.92, confidence_label="HIGH", emergency_flagged=False, is_positive=False
    )
    assert result.risk_level == "LOW"
    assert result.requires_professional_review is False
