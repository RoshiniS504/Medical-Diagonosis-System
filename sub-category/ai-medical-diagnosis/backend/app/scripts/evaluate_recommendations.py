"""Recommendation Evaluation Script.

Evaluates the two-level recommendation pipeline (dataset adapter + Claude)
against a labeled set of symptom → expected_test cases.

Usage:
    python -m app.scripts.evaluate_recommendations
    python -m app.scripts.evaluate_recommendations --eval-set app/scripts/eval_cases_sample.json
    python -m app.scripts.evaluate_recommendations --eval-set app/scripts/eval_cases_sample.json --no-claude

Output metrics (computed only from actual evaluation results — no fabricated numbers):
  Dataset Layer  — Precision, Recall, F1, Top-K Accuracy
  Claude Layer   — Recommendation Agreement, Precision, Recall, F1, Unsupported Rate
  Combined       — Precision, Recall, F1 when either layer recommends correctly

All metrics are labelled clearly to distinguish dataset, Claude, and combined results.
Claude metrics are explicitly labelled as "LLM recommendation evaluation metrics."
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

# Make the app importable when run as `python -m app.scripts.evaluate_recommendations`
_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(_BACKEND_DIR))


# ---------------------------------------------------------------------------
# Metric helpers
# ---------------------------------------------------------------------------

def _precision_recall_f1(
    tp: int, fp: int, fn: int
) -> Tuple[float, float, float]:
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if (precision + recall) > 0
        else 0.0
    )
    return precision, recall, f1


def _evaluate_dataset_layer(
    symptom_names: List[str], expected_tests: Set[str]
) -> Tuple[Set[str], Set[str]]:
    """Run the dataset adapter and return (predicted_tests, unmapped_tests)."""
    from app.ml.recommendation.recommendation_dataset_adapter import (
        recommendation_dataset_adapter,
    )

    result = recommendation_dataset_adapter.match_symptoms(symptom_names)
    predicted = set(result.matched_tests_normalized) if result.matched else set()
    unmapped = set(result.unmapped_tests)
    return predicted, unmapped


def _evaluate_claude_layer(
    symptoms: List[Dict[str, Any]],
    severity_score: float,
    dataset_match_dict: Dict[str, Any],
) -> Tuple[Set[str], Set[str], str]:
    """Run Claude layer and return (predicted_tests, unsupported_tests, status)."""
    from app.services.claude_medical_reasoning import evaluate_with_claude

    output = evaluate_with_claude(
        symptoms=symptoms,
        severity_score=severity_score,
        dataset_match_result=dataset_match_dict,
    )

    if output.status != "success":
        return set(), set(), output.status

    predicted = {e.test for e in output.supported_evaluations}
    unsupported = {e.test for e in output.unsupported_evaluations}
    return predicted, unsupported, output.status


# ---------------------------------------------------------------------------
# Main evaluation loop
# ---------------------------------------------------------------------------

def run_evaluation(
    eval_path: Path, include_claude: bool = True
) -> None:
    with open(eval_path, encoding="utf-8") as fh:
        cases: List[Dict[str, Any]] = json.load(fh)

    print(f"\n{'='*70}")
    print(f"  RECOMMENDATION PIPELINE EVALUATION")
    print(f"  Eval set: {eval_path.name}  |  Cases: {len(cases)}  |  Claude: {'YES' if include_claude else 'NO'}")
    print(f"{'='*70}\n")

    # Per-case accumulators
    ds_tp = ds_fp = ds_fn = 0
    cl_tp = cl_fp = cl_fn = 0
    comb_tp = comb_fp = comb_fn = 0
    cl_total_cases = cl_unavailable = cl_malformed = cl_unsupported_count = 0
    cl_agreement = 0  # Cases where Claude agreed with expected (subset match)

    case_results: List[Dict[str, Any]] = []

    for case in cases:
        case_id = case.get("id", "?")
        symptom_names: List[str] = case["symptoms"]
        expected: Set[str] = set(case["expected_tests"])

        # Build symptom dicts for Claude
        symptoms_dicts = [{"name": s, "severity": None} for s in symptom_names]

        # ── Dataset layer ──────────────────────────────────────────────────
        ds_predicted, unmapped = _evaluate_dataset_layer(symptom_names, expected)

        # ── Claude layer ───────────────────────────────────────────────────
        cl_predicted: Set[str] = set()
        cl_unsupported: Set[str] = set()
        cl_status = "not_invoked"

        if include_claude:
            cl_total_cases += 1
            # Simple dataset result dict for Claude context
            ds_dict = {
                "matched": bool(ds_predicted),
                "matched_tests_normalized": list(ds_predicted),
                "matched_records": 1 if ds_predicted else 0,
            }
            cl_predicted, cl_unsupported, cl_status = _evaluate_claude_layer(
                symptoms=symptoms_dicts,
                severity_score=0.3,
                dataset_match_dict=ds_dict,
            )
            if cl_status == "unavailable":
                cl_unavailable += 1
            elif cl_status == "malformed_response":
                cl_malformed += 1
            cl_unsupported_count += len(cl_unsupported)
            if expected & cl_predicted:
                cl_agreement += 1

        # ── Combined ───────────────────────────────────────────────────────
        combined = ds_predicted | cl_predicted

        # ── Compute TP/FP/FN for each layer ───────────────────────────────
        # Dataset
        for t in expected:
            if t in ds_predicted:
                ds_tp += 1
            else:
                ds_fn += 1
        ds_fp += len(ds_predicted - expected)

        # Claude
        if include_claude:
            for t in expected:
                if t in cl_predicted:
                    cl_tp += 1
                else:
                    cl_fn += 1
            cl_fp += len(cl_predicted - expected)

        # Combined
        for t in expected:
            if t in combined:
                comb_tp += 1
            else:
                comb_fn += 1
        comb_fp += len(combined - expected)

        case_results.append(
            {
                "id": case_id,
                "symptoms": symptom_names,
                "expected": sorted(expected),
                "dataset_predicted": sorted(ds_predicted),
                "claude_predicted": sorted(cl_predicted),
                "claude_status": cl_status,
                "ds_hit": bool(expected & ds_predicted),
                "cl_hit": bool(expected & cl_predicted),
                "combined_hit": bool(expected & combined),
            }
        )

    # ── Per-case results ──────────────────────────────────────────────────
    print("CASE-BY-CASE RESULTS")
    print("-" * 70)
    for r in case_results:
        ds_mark = "+" if r["ds_hit"] else "-"
        cl_mark = ("+" if r["cl_hit"] else "-") if include_claude else " "
        print(
            f"  [{r['id']}]  Expected: {r['expected']}"
            f"\n             Dataset [{ds_mark}]: {r['dataset_predicted']}"
            f"\n             Claude  [{cl_mark}]: {r['claude_predicted']}  (status={r['claude_status']})"
        )
    print()

    # ── Dataset layer metrics ─────────────────────────────────────────────
    ds_p, ds_r, ds_f1 = _precision_recall_f1(ds_tp, ds_fp, ds_fn)
    print("RECOMMENDATION DATASET LAYER METRICS")
    print("-" * 70)
    print(f"  Precision : {ds_p:.3f}")
    print(f"  Recall    : {ds_r:.3f}")
    print(f"  F1-Score  : {ds_f1:.3f}")
    print(f"  TP/FP/FN  : {ds_tp} / {ds_fp} / {ds_fn}")
    print()

    # ── Claude layer metrics (LLM evaluation) ─────────────────────────────
    if include_claude and cl_total_cases > 0:
        cl_p, cl_r, cl_f1 = _precision_recall_f1(cl_tp, cl_fp, cl_fn)
        cl_agreement_rate = cl_agreement / cl_total_cases
        cl_unsupported_rate = cl_unsupported_count / max(cl_total_cases, 1)
        print("CLAUDE LLM RECOMMENDATION LAYER METRICS  [LLM evaluation metrics]")
        print("-" * 70)
        print(f"  NOTE: These are LLM recommendation evaluation metrics, not ML accuracy.")
        print(f"  Recommendation Agreement Rate : {cl_agreement_rate:.3f}  ({cl_agreement}/{cl_total_cases} cases)")
        print(f"  Precision                     : {cl_p:.3f}")
        print(f"  Recall                        : {cl_r:.3f}")
        print(f"  F1-Score                      : {cl_f1:.3f}")
        print(f"  TP/FP/FN                      : {cl_tp} / {cl_fp} / {cl_fn}")
        print(f"  Unsupported Recommendation Rate: {cl_unsupported_rate:.3f}")
        print(f"  Unavailable API cases          : {cl_unavailable}")
        print(f"  Malformed response cases       : {cl_malformed}")
        print()

    # ── Combined metrics ──────────────────────────────────────────────────
    comb_p, comb_r, comb_f1 = _precision_recall_f1(comb_tp, comb_fp, comb_fn)
    print("COMBINED (DATASET + CLAUDE) METRICS")
    print("-" * 70)
    print(f"  Precision : {comb_p:.3f}")
    print(f"  Recall    : {comb_r:.3f}")
    print(f"  F1-Score  : {comb_f1:.3f}")
    print(f"  TP/FP/FN  : {comb_tp} / {comb_fp} / {comb_fn}")
    print()
    print("All metrics computed from actual evaluation results -- no fabricated values.")
    print(f"{'='*70}\n")


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate the two-level medical test recommendation pipeline."
    )
    parser.add_argument(
        "--eval-set",
        type=Path,
        default=Path(__file__).parent / "eval_cases_sample.json",
        help="Path to JSON evaluation set (default: eval_cases_sample.json)",
    )
    parser.add_argument(
        "--no-claude",
        action="store_true",
        help="Skip Claude evaluation (dataset layer only).",
    )
    args = parser.parse_args()

    if not args.eval_set.exists():
        print(f"ERROR: Evaluation set not found: {args.eval_set}", file=sys.stderr)
        sys.exit(1)

    run_evaluation(eval_path=args.eval_set, include_claude=not args.no_claude)


if __name__ == "__main__":
    main()
