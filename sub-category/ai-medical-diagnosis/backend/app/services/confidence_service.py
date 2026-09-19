"""Confidence Engine (master prompt §36) plus the confidence half of
Uncertainty-Aware Prediction (§27). A separate, config-driven service, as
§36 requires — no threshold is hardcoded here or anywhere else; all three
come from `app.core.config.settings`
(`CONFIDENCE_THRESHOLD_HIGH`/`CONFIDENCE_THRESHOLD_MODERATE`/
`COMPLETENESS_THRESHOLD_INSUFFICIENT`, see `.env.example`).

**Scope note** (docs/11-confidence-risk.md): this module produces
`confidence_label` and `uncertainty_state` only. The 5th §27 state,
HIGH-RISK / REVIEW REQUIRED, is deliberately left to Phase 17's Risk
Service, which is the one that will combine this module's output with
`visits.requires_professional_review` (the existing emergency-pattern
flag set at symptom intake, Phase 8) and a predicted-positive-class
escalation rule. Folding that in here would mean doing Phase 17's job with
a design that doesn't exist yet — the same "don't build ahead of the real
capability" discipline the rest of this project has followed throughout.

**Why `confidence_score` is not the raw positive-class probability**: this
is binary classification, so "the probability margin between the top two
classes" (docs/11-confidence-risk.md) reduces to a single number —
`max(p, 1 - p)`, the calibrated probability of whichever class the model
actually predicted. Thresholding the raw positive-class probability
directly would be a real bug: a probability of 0.1 is a *confident
negative* prediction (equivalent in strength to a 0.9 positive one), not a
"low confidence" one, and the naive reading of an earlier draft of
docs/11-confidence-risk.md could have been misread that way. Fixed in that
doc alongside this implementation.
"""
from app.core.config import settings

CONFIDENCE_LABELS = ("HIGH", "MODERATE", "LOW", "INSUFFICIENT_INFORMATION")
UNCERTAINTY_STATES = ("CONFIDENT", "MODERATE_CONFIDENCE", "UNCERTAIN", "INSUFFICIENT_INFORMATION")

# 1:1 per label — see the module docstring for why the 5th §27 state
# (HIGH-RISK / REVIEW REQUIRED) isn't part of this mapping.
_UNCERTAINTY_BY_CONFIDENCE = {
    "HIGH": "CONFIDENT",
    "MODERATE": "MODERATE_CONFIDENCE",
    "LOW": "UNCERTAIN",
    "INSUFFICIENT_INFORMATION": "INSUFFICIENT_INFORMATION",
}


def confidence_score(probability: float) -> float:
    """The calibrated probability of whichever class was actually
    predicted. See the module docstring for why this, not the raw
    positive-class `probability`, is what gets thresholded."""
    return max(probability, 1.0 - probability)


def classify(probability: float, feature_completeness: float) -> tuple[str, str]:
    """Returns `(confidence_label, uncertainty_state)` for a prediction's
    calibrated `probability` (of the positive class) and the feature
    vector's `feature_completeness` ratio (§27's missing-data-completeness
    criterion). Never forces a confident-sounding label when too much
    input data was missing — returns INSUFFICIENT_INFORMATION for both
    fields instead, regardless of how strong the raw probability was."""
    if feature_completeness < settings.completeness_threshold_insufficient:
        return "INSUFFICIENT_INFORMATION", "INSUFFICIENT_INFORMATION"

    score = confidence_score(probability)
    if score >= settings.confidence_threshold_high:
        label = "HIGH"
    elif score >= settings.confidence_threshold_moderate:
        label = "MODERATE"
    else:
        label = "LOW"
    return label, _UNCERTAINTY_BY_CONFIDENCE[label]
