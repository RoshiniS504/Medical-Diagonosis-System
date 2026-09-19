# ML pipeline

Multi-disease expansion: one training/inference pipeline per
`condition_type`, keyed by model name in the shared file registry
(`registry/registry.py`) and DB table (`model_versions`). **Correction —
this file was stale until the Phase 16 pass**: it previously said only
`heart_disease` was wired up; all three conditions
(`heart_disease`/`diabetes`/`parkinsons`) have been fully wired since the
multi-disease expansion's Sub-phases A/B/C (see `PROGRESS.md`).

## Datasets

User-supplied, committed to the repo (not fetched over the network, not
git-ignored):

| Condition | File | Rows | Source |
|---|---|---|---|
| heart_disease | `datasets/heart_disease/heart.csv` | 918 | Kaggle "Heart Failure Prediction" (combined 5-database heart disease set) |
| diabetes | `datasets/diabetes/diabetes.csv` | 768 | Pima Indians Diabetes |
| parkinsons | `datasets/parkinsons/parkinsons.csv` | 195 | UCI Parkinson's (Oxford voice dataset) |

## Run training

From `backend/`, with the packages in `requirements.txt` installed (real
Python — this sandbox never had one, `PROGRESS.md`):

```bash
python -m app.ml.training.train_heart_disease
python -m app.ml.training.train_diabetes
python -m app.ml.training.train_parkinsons
```

Each will, in order:

1. Load that condition's local CSV (no network access needed). Each
   dataset's own real data-quality quirks are corrected on load and
   documented in `docs/06-dataset.md` (e.g. heart_disease's
   `Cholesterol`/`RestingBP` zero-as-missing values; diabetes's same
   pattern across five columns, `Insulin` missing in ~49% of rows;
   parkinsons' 195 recordings from only 31 subjects).
2. Print a full data-quality report (record/feature counts, missing values
   per column, duplicates, class distribution).
3. Split train/validation/test (60/20/20, seed 42) — `parkinsons` uses
   `GroupShuffleSplit` grouped by subject instead of a plain stratified
   split, so no subject's voice crosses a split boundary (see that
   script's own docstring).
4. Train and evaluate Logistic Regression, Random Forest, and Gradient
   Boosting on validation, printing every metric for each.
5. Select the model with the highest validation ROC-AUC (ties favor the
   simpler candidate), always apply Platt-scaling calibration
   (`CalibratedClassifierCV`), evaluate once on the held-out test set.
6. Save `model.pkl` + `metadata.json` + `evaluation.json`, plus (Phase 16)
   `shap_background.csv` (a training-set sample used as the SHAP masker
   reference for both local and global explanations) and
   `shap_global.json` (a precomputed global feature-importance ranking
   over a validation-set sample) — to a new timestamped directory under
   `registry/`, and update `registry/current.json`'s entry for that
   condition to point at it — never overwriting an earlier run or any
   other condition's entry.
7. If PostgreSQL (`DATABASE_URL`) is reachable, also insert a row into the
   `model_versions` table (flipping any previously active row *for that
   same model_name* to `"superseded"`) and a `prediction_explanations` row
   for the global SHAP explanation (a traceability mirror — the file
   artifact from step 6 is the source of truth reads use). If Postgres
   isn't reachable, these steps just print a warning; the file artifacts
   from step 6 are still kept either way.

## After running each one

Copy the printed data-quality report and metrics into `docs/06-dataset.md`,
`docs/07-data-dictionary.md`, and `docs/09-model-evaluation.md` (each has a
section per condition). Then update `PROGRESS.md` to mark that condition's
training fully done (currently "code written, unexecuted").

## Module map

| File | Purpose |
|---|---|
| `preprocessing/dataset_{condition}.py` | Loads that condition's local CSV, fixes its own zero-as-missing quirk |
| `preprocessing/labels_heart_disease.py` | Remaps `heart.csv`'s own abbreviations (`ATA`, `LVH`, `Y`/`N`, ...) to human-readable labels — heart_disease only; diabetes/parkinsons' source columns need no remapping |
| `preprocessing/pipeline_{condition}.py` | The `ColumnTransformer` shared by training and inference (§31) |
| `preprocessing/data_quality.py` | Generic (any condition): missing values, duplicates, class distribution |
| `evaluation/metrics.py` | Generic (any condition): accuracy/precision/recall/F1/ROC-AUC/PR-AUC/confusion matrix/calibration/Brier |
| `training/train_{condition}.py` | Orchestrates all of the above, saves artifacts, registers the version |
| `registry/registry.py` | Generic (any condition): file-based artifact registry, keyed by model name, never overwrites a prior version |
| `inference/predict.py` | Generic (any condition): loads a model by name and runs inference |
| `inference/feature_mapping_heart_disease.py` / `_diabetes.py` | Maps patient profile + symptoms + labs onto that condition's raw features |
| `inference/feature_mapping_parkinsons.py` | Maps the latest valid voice sample's 22 extracted acoustic features |
| `inference/voice_feature_extraction.py` | parkinsons only — Praat/nolds-based acoustic feature extraction from an uploaded recording |
| `explainability/shap_explainer.py` (Phase 16) | Generic (any condition): local/global SHAP explanations — model-agnostic, see `docs/10-xai-methodology.md` |

## Testing

`backend/app/tests/test_ml_pipeline.py` (preprocessing/metrics/registry),
`test_feature_mapping_heart_disease.py`/`test_feature_mapping_diabetes.py`/`test_feature_mapping_parkinsons.py`,
`test_predictions.py`/`test_diabetes.py`/`test_parkinsons.py`,
`test_shap_explainer.py`/`test_explanations.py`, and
`test_confidence_service.py` all run network-free (no dataset fetch needed
now that training reads a local file) — see `docs/14-testing.md`. They do
**not** substitute for actually running the three `train_*.py` scripts
above — that's the only source of real numbers for the docs mentioned
above.
