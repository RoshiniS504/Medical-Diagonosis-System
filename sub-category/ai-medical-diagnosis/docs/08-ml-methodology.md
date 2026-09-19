# 08. ML Methodology

Implemented in Phases 10–13 as real, runnable code under `backend/app/ml/`
(see `backend/app/ml/README.md` for the exact commands — one per
condition: `train_heart_disease.py`, `train_diabetes.py`). This document
describes what that code does; results land in `09-model-evaluation.md`
once it's actually executed against the real dataset — no numbers are
pre-filled here (master prompt §91). Everything below describes
heart_disease and diabetes identically except where noted (diabetes has no
categorical features, so its pipeline skips the one-hot step entirely).

## Pipeline

```
Raw data → Validation → Missing-value handling → Encoding → Scaling (where
appropriate) → Feature ordering → Model
```

The fitted `Pipeline` object (preprocessing + estimator) is serialized as one
artifact so inference can never diverge from training preprocessing (§31).

**Two different roles for missing-value handling.** At training time, each
condition's `train_{condition}.py` drops rows with a genuinely missing
*target* value (rare/nonexistent for both current datasets — `HeartDisease`
and `Outcome` are complete columns) and lets the pipeline's own
`SimpleImputer` handle missing *features* — including the zero-as-missing
sentinel values in `Cholesterol`/`RestingBP` (heart_disease) and
`Glucose`/`BloodPressure`/`SkinThickness`/`Insulin`/`BMI` (diabetes), which
are corrected to real `NaN` before the pipeline ever sees them
(`dataset_heart_disease.py`/`dataset_diabetes.py`). At **inference** time
this same imputer does further real, load-bearing work whenever a
patient's profile or lab entries are incomplete for a given prediction
request — see `feature_mapping_heart_disease.py`/`feature_mapping_diabetes.py`
and `docs/19-risk-register.md`. (An earlier version of this project, built
around the raw UCI heart-disease file, had two features — `cp`/`slope` —
*permanently* missing from every request; the switch to `heart.csv`
resolved that structural gap, so the imputer's inference-time role today is
about incomplete data entry, not an unfixable design limitation.)

## Data leakage review (§20)

Explicitly checked before training:

- **Target leakage**: none of heart_disease's 11 or diabetes's 8 features
  are derived from or recorded after the diagnosis; confirmed against each
  dataset's own attribute definitions (`06-dataset.md`).
- **Duplicate records across splits**: de-duplicated before splitting
  (verified: 0 duplicate rows in `heart.csv`; diabetes checked once
  `train_diabetes.py` runs).
- **Features unavailable at prediction time**: none — all attributes are
  collectable in one encounter (symptoms + rule-recommended tests + labs).
- Findings are appended here with the actual row-level evidence once run.

## Train / validation / test

Stratified split (train/validation/test, e.g. 60/20/20) given each
dataset's small size (918 heart_disease records, 768 diabetes records),
with a fixed random seed recorded in
`model_versions.hyperparameters`. Preprocessing (imputer, encoder, scaler) is
fit on the training fold only. Validation is used for model/hyperparameter
selection and calibration method choice; test is touched exactly once for
final reporting.

**parkinsons is the exception**: its 195 rows are recordings from only 31
subjects (repeated measures), so a plain stratified *row* split would let
one subject's voice appear in both train and test. `train_parkinsons.py`
uses `GroupShuffleSplit` grouped by subject id (parsed from the `name`
column) instead — every split is subject-disjoint. This is a real
methodological difference from the other two conditions, not an oversight;
documented in `06-dataset.md`/`19-risk-register.md` and reflected in
`metadata.json`'s `split_method` field for every parkinsons training run.

## Class imbalance (§22)

Both targets (`HeartDisease`, `Outcome`) are already binary in the source
files — no binarization step needed (unlike this project's earlier design,
which binarized a 0–4 raw UCI target). Class balance is measured by each
training script's own dataset-quality report (`06-dataset.md` checklist).
If imbalanced, `class_weight="balanced"` and
stratified sampling are the first-line responses; resampling (e.g. SMOTE) is
not applied automatically and would require explicit justification recorded
here. Class-wise precision/recall/F1 are always reported, not just overall
accuracy.

## Models evaluated

- Logistic Regression (baseline, most interpretable)
- Random Forest
- Gradient Boosting

Selection criterion is not "most complex wins" — see `09-model-evaluation.md`
for the comparison table and the written justification for the final choice
(performance, interpretability, stability, reproducibility, deployment
suitability).

## Calibration (§26)

Raw classifier probability is never presented as confidence. Each
condition's `train_{condition}.py` **always** applies Platt scaling
(`CalibratedClassifierCV(method="sigmoid", cv=5)`) to the selected model —
not a conditional "only if it looks miscalibrated,"
since that judgment call can't be made consistently without a human
inspecting a curve on every single run. Calibration uses its own internal
5-fold cross-fitting on the training split, so no separate held-out
calibration set is needed beyond train/validation/test. Both the
uncalibrated and calibrated Brier score / reliability-curve data are
reported in `evaluation.json` so the actual effect of calibration is
visible, not assumed. The calibrated pipeline (not the raw one) is what
gets saved as `model.pkl` and feeds the Confidence Service
(`11-confidence-risk.md`) under a name distinct from the raw model
probability.

## Uncertainty-aware prediction (§27)

The system considers max predicted probability, probability margin between
top classes, calibration quality, and missing-data completeness before
emitting one of: `CONFIDENT`, `MODERATE CONFIDENCE`, `UNCERTAIN`,
`INSUFFICIENT INFORMATION`, `HIGH-RISK / REVIEW REQUIRED`. It does not force
a class prediction when required lab inputs are missing/invalid.

## Reproducibility (§88)

Every training run records: dataset version, random seed, Python version,
platform, package versions, hyperparameters, preprocessing version, and
resulting model version — stored in both `model_versions` (DB) and
`metadata.json` (file registry, `app/ml/registry/<model>-<timestamp>/`).
Code version (git commit) will be added once this repo is under version
control — currently omitted rather than fabricated.

## How to run

```bash
cd backend
python -m app.ml.training.train_heart_disease
python -m app.ml.training.train_diabetes
python -m app.ml.training.train_parkinsons
```

See `backend/app/ml/README.md` for the full module map, exact behavior, and
what to do with the output. Structural tests that don't require a network
fetch live in `backend/app/tests/test_ml_pipeline.py`,
`test_feature_mapping.py`, `test_feature_mapping_diabetes.py`, and
`test_feature_mapping_parkinsons.py`. `test_voice_feature_extraction.py`
additionally requires `praat-parselmouth`/`nolds` (both pinned in
requirements.txt) to actually run, since it exercises the real DSP code
against a synthetically generated test tone.
