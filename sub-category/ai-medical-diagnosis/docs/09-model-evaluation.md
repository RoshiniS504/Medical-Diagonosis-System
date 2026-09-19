# 09. Model Evaluation

**Status: template only — the training code exists (`backend/app/ml/`,
`backend/app/ml/README.md`) but has not been executed in this environment
(no Python interpreter in this sandbox).** Every value below is a
placeholder (`—`). Master prompt §24/§80: never fabricate results. Run each
condition's training script from `backend/` and replace every `—` below
with its printed output — this file is only considered "filled in" once
that's done. All three conditions (heart_disease/diabetes/parkinsons) have
their own section below since the multi-disease expansion's Sub-phases
A/B/C.

## heart_disease

Run `python -m app.ml.training.train_heart_disease`.

### Model comparison

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | Training Time | Inference Time |
|---|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression | — | — | — | — | — | — | — |
| Random Forest | — | — | — | — | — | — | — |
| Gradient Boosting | — | — | — | — | — | — | — |

### Selected model

**TBD** — justification will cite this table plus interpretability,
stability, reproducibility, and deployment suitability (§23), not accuracy
alone.

### Class-wise metrics (selected model)

| Class | Precision | Recall | F1 |
|---|---:|---:|---:|
| 0 (no disease) | — | — | — |
| 1 (disease present) | — | — | — |

### Additional evaluation

- Confusion matrix: TBD
- PR-AUC: TBD
- Calibration (Brier score, reliability diagram): TBD — see
  `08-ml-methodology.md`
- Fairness across available demographic groups (`Age`, `Sex`): TBD, subject
  to the sample-size caveat in `19-risk-register.md` — §60 requires explicit
  documentation of this limitation if groups are too small for a meaningful
  comparison, not a fabricated fairness claim.
- SHAP global feature importance ranking (Phase 16, `10-xai-methodology.md`):
  TBD — `train_heart_disease.py` prints and saves this
  (`shap_global.json`); paste the printed ranking here.

## diabetes

Run `python -m app.ml.training.train_diabetes`.

### Model comparison

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | Training Time | Inference Time |
|---|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression | — | — | — | — | — | — | — |
| Random Forest | — | — | — | — | — | — | — |
| Gradient Boosting | — | — | — | — | — | — | — |

### Selected model

**TBD**.

### Class-wise metrics (selected model)

| Class | Precision | Recall | F1 |
|---|---:|---:|---:|
| 0 (no diabetes) | — | — | — |
| 1 (diabetes present) | — | — | — |

### Additional evaluation

- Confusion matrix: TBD
- PR-AUC: TBD
- Calibration (Brier score, reliability diagram): TBD
- Fairness across `Age`: TBD. This dataset's population caveat
  (`06-dataset.md`: exclusively adult female Pima Indian heritage patients)
  means fairness/generalization *across other demographics* cannot be
  evaluated at all from this data — documented as a limitation, not
  glossed over.
- SHAP global feature importance ranking (Phase 16, `10-xai-methodology.md`):
  TBD — `train_diabetes.py` prints and saves this (`shap_global.json`);
  paste the printed ranking here.

## parkinsons

Run `python -m app.ml.training.train_parkinsons`. **Read this section's
numbers with the subject-count caveat in mind**: 195 recordings but only
31 subjects — even a well-executed grouped split (`08-ml-methodology.md`)
means the effective validation/test sample size is a handful of *people*,
not dozens.

### Model comparison

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | Training Time | Inference Time |
|---|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression | — | — | — | — | — | — | — |
| Random Forest | — | — | — | — | — | — | — |
| Gradient Boosting | — | — | — | — | — | — | — |

### Selected model

**TBD**.

### Class-wise metrics (selected model)

| Class | Precision | Recall | F1 |
|---|---:|---:|---:|
| 0 (no parkinsons indicators) | — | — | — |
| 1 (parkinsons indicators present) | — | — | — |

### Additional evaluation

- Confusion matrix: TBD
- PR-AUC: TBD
- Calibration (Brier score, reliability diagram): TBD
- Subject count actually used per split (train/validation/test): TBD —
  `train_parkinsons.py` prints this; a split with very few *subjects* (as
  opposed to rows) in validation/test would make these metrics
  correspondingly noisy, documented explicitly rather than presented as
  precise.
- Fairness: not evaluable — no demographic columns exist in this dataset
  at all.
- SHAP global feature importance ranking (Phase 16, `10-xai-methodology.md`):
  TBD — `train_parkinsons.py` prints and saves this (`shap_global.json`);
  paste the printed ranking here. Note the RPDE/spread1/spread2/PPE
  asymmetry documented in that script: this ranking is computed from real
  measured values for those 4 features (the training CSV's own columns),
  while any given *patient's* local explanation always scores them from an
  imputed value, since new recordings can never compute them
  (`voice_feature_extraction.py`).

## Clinical validation

**None, for any of the three conditions.** No clinical validation has been
performed or is claimed for heart_disease, diabetes, or parkinsons. This
evaluation is a retrospective offline metric report on public research
datasets only (§24, §81).
