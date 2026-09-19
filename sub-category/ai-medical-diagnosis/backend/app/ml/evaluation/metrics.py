"""Shared metric computation (master prompt §24-26). Used by
app/ml/training/train.py to produce evaluation.json — every number here
comes from scikit-learn's own computation against real predictions, never
hand-edited or estimated.
"""
from __future__ import annotations

from typing import Any

from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    accuracy_score,
    auc,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)


def compute_metrics(y_true, y_pred, y_proba) -> dict[str, Any]:
    """`y_proba` is the positive-class (disease present) probability."""
    precision_curve, recall_curve, _ = precision_recall_curve(y_true, y_proba)
    pr_auc = auc(recall_curve, precision_curve)

    class_wise = {}
    for label in sorted(set(y_true)):
        class_wise[str(label)] = {
            "precision": float(precision_score(y_true, y_pred, pos_label=label, zero_division=0)),
            "recall": float(recall_score(y_true, y_pred, pos_label=label, zero_division=0)),
            "f1": float(f1_score(y_true, y_pred, pos_label=label, zero_division=0)),
        }

    fraction_of_positives, mean_predicted_value = calibration_curve(y_true, y_proba, n_bins=10, strategy="uniform")

    return {
        # Overall metrics use pos_label=1 ("disease present") implicitly.
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, y_proba)),
        "pr_auc": float(pr_auc),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
        "class_wise": class_wise,
        "brier_score": float(brier_score_loss(y_true, y_proba)),
        "calibration_curve": {
            "fraction_of_positives": fraction_of_positives.tolist(),
            "mean_predicted_value": mean_predicted_value.tolist(),
        },
    }


def compute_multiclass_metrics(y_true, y_pred, proba_matrix, class_labels: list[str]) -> dict[str, Any]:
    """For cbc (9-way Diagnosis) — the ROC-AUC/PR-AUC/Brier-score/
    calibration-curve metrics `compute_metrics` reports don't have a
    single-number multi-class equivalent worth the same trust, so this is
    a genuinely different (not merged) function rather than a binary
    metric forced onto more than two classes. `class_labels` is
    `pipeline.classes_` (in the same order `proba_matrix`'s columns are
    in), so `log_loss` scores against the exact probabilities the model
    actually produced."""
    class_wise = {}
    for label in class_labels:
        class_wise[str(label)] = {
            "precision": float(precision_score(y_true, y_pred, labels=[label], average="micro", zero_division=0)),
            "recall": float(recall_score(y_true, y_pred, labels=[label], average="micro", zero_division=0)),
            "f1": float(f1_score(y_true, y_pred, labels=[label], average="micro", zero_division=0)),
            "support": int((y_true == label).sum()),
        }

    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
        "log_loss": float(log_loss(y_true, proba_matrix, labels=class_labels)),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=class_labels).tolist(),
        "confusion_matrix_labels": [str(label) for label in class_labels],
        "class_wise": class_wise,
    }
