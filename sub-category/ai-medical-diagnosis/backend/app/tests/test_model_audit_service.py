"""app/services/model_audit_service.py — pure aggregation logic only
(`_agreement_rate`, `_counts_to_breakdown`). `get_model_audit_summary`
itself needs a real Postgres session (it uses DISTINCT ON) and is covered
by the project's DB-backed integration tests instead, same split as
risk_service.classify (pure) vs. generate_risk_assessment (DB-backed).
"""
from app.services.model_audit_service import _agreement_rate, _counts_to_breakdown


def test_agreement_rate_excludes_uncertain_from_denominator():
    # 3 agree, 1 disagree, 5 uncertain — rate is 3/4, not 3/9: an
    # "uncertain" review is neither a hit nor a miss (§ module docstring).
    assert _agreement_rate(agrees=3, disagrees=1) == 0.75


def test_agreement_rate_is_none_with_no_decisive_reviews():
    assert _agreement_rate(agrees=0, disagrees=0) is None


def test_agreement_rate_all_agree_is_one():
    assert _agreement_rate(agrees=5, disagrees=0) == 1.0


def test_agreement_rate_all_disagree_is_zero():
    assert _agreement_rate(agrees=0, disagrees=5) == 0.0


def test_counts_to_breakdown_sums_reviewed_count_including_uncertain():
    result = _counts_to_breakdown({"agrees": 7, "disagrees": 2, "uncertain": 1})
    assert result.reviewed_count == 10
    assert result.agrees_count == 7
    assert result.disagrees_count == 2
    assert result.uncertain_count == 1
    assert result.agreement_rate == round(7 / 9, 4)


def test_counts_to_breakdown_handles_missing_keys_as_zero():
    # A condition/confidence bucket that only ever saw "agrees" never gets
    # a KeyError for the other two counters.
    result = _counts_to_breakdown({"agrees": 4})
    assert result.reviewed_count == 4
    assert result.disagrees_count == 0
    assert result.uncertain_count == 0
    assert result.agreement_rate == 1.0


def test_counts_to_breakdown_empty_is_all_zero_and_no_rate():
    result = _counts_to_breakdown({})
    assert result.reviewed_count == 0
    assert result.agreement_rate is None
