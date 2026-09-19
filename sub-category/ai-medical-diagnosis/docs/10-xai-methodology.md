# 10. Explainable AI (SHAP) Methodology

Two layers, mirroring every other ML capability in this project:
`app/ml/explainability/shap_explainer.py` (pure ML — loads a condition's
current pipeline + its stored SHAP artifacts, computes/reads explanations,
no DB access) and `app/services/shap_service.py` (DB-aware — persists
local explanations, surfaces `NoTrainedModelError` as a clean API error).
Same split as `app/ml/inference/predict.py` vs `app/services/prediction_service.py`.

## Local explanation

For a single prediction, `shap_explainer.explain_local()` computes
per-feature SHAP values against that condition's current calibrated
pipeline and returns:

- Top positive contributors (pushed toward the predicted class)
- Top negative contributors (pushed away from it)
- The full per-feature SHAP value map, plus the explainer's base value

Computed **synchronously as part of `POST /api/v1/predictions`**
(`prediction_service.run_prediction`), not lazily on first read — NFR-008/
NFR-014 (`02-requirements.md`) group prediction + confidence + SHAP into
one transactional write, the same way `POST /api/v1/symptoms` computes
*and* persists rule-based recommendations in one call rather than a GET
computing them lazily. `GET /api/v1/explanations/{prediction_id}` is
therefore a pure read of the already-stored row — never a trigger for a
fresh SHAP computation. Stored in `prediction_explanations` with
`explanation_type = 'local'` (`prediction_id` set, `model_version_id`
NULL — `04-database-design.md`).

## Global explanation

Computed once per model version, at training time
(`train_<condition>.py`), never per request. Two different reference
samples are used for two different purposes, deliberately not conflated:

- **Background/masker sample** (`shap_background.csv`, drawn from the
  **training** set, capped at `BACKGROUND_SAMPLE_SIZE` rows): what
  "typical" feature values look like, needed by the model-agnostic
  explainer to simulate a feature being masked/absent. Used for *both*
  local and global explanations.
- **Explained instances** for the global ranking: a sample of the
  **validation** set (held out from training) — computing SHAP values for
  many instances and averaging `|value|` per feature on data the model
  wasn't fit on gives a more honest "what generally influences this
  model" signal than aggregating over the exact rows it was trained on.

The result (`feature_importance_ranking`, mean absolute SHAP value per
feature, descending) is written once as `shap_global.json` in that
model version's registry directory (same directory as `model.pkl`) and
read directly from there by `GET /api/v1/explanations/global` — mirroring
exactly how `predict.py` reads `model.pkl` from the file registry rather
than through the database. The `prediction_explanations` row for a global
explanation (`explanation_type = 'global'`, `model_version_id` set,
`prediction_id` NULL) is the DB-side traceability mirror only, same
best-effort "still works if Postgres wasn't reachable at training time"
pattern as `model_versions` itself — not the source of truth for reads.
Shown on the project evaluation dashboard (`docs/09-model-evaluation.md`,
§83, not yet built) and on the Explanation page as "what generally
influences this model."

## Explainer choice

**Model-agnostic** (`shap.Explainer` wrapping `pipeline.predict_proba`
directly, with no `algorithm=` forced explicitly — SHAP's documented
default resolution for a plain callable + tabular background auto-selects
a permutation-based explainer for this exact shape), **not** an
algorithm-specific `TreeExplainer`/`LinearExplainer` dispatched by which of
Logistic Regression/Random Forest/Gradient Boosting `train_<condition>.py`
selected.

**This is a correction of this doc's own original plan, caught while
implementing Phase 16**: the originally-sketched
`TreeExplainer`/`LinearExplainer` split only makes sense for explaining a
*raw* estimator directly. But the model actually deployed and served on
every prediction is never a raw estimator — it's always
`Pipeline(preprocessor, CalibratedClassifierCV(estimator, cv=5))`
(`08-ml-methodology.md`'s "always calibrate" rule, itself a similar fix
made during Phase 10-13). Neither `TreeExplainer` nor `LinearExplainer`
understands a `CalibratedClassifierCV` wrapper directly; correctly
explaining *through* it would mean manually unpacking each of its 5
internal cross-validation fold estimators and averaging their individual
attributions — a real technique, but one that still doesn't account for
the sigmoid recalibration step itself, and non-trivial to get right
without being able to execute and verify the code in this environment
(no Python interpreter available here, `PROGRESS.md`). Wrapping
`pipeline.predict_proba` directly and explaining *that* callable explains
exactly the number that is actually shown to the patient, with no
approximation gap and no per-algorithm branching to get subtly wrong —
consistent with this project's standing preference (nolds' DFA/D2
downsampling, the always-apply-calibration fix, RPDE/spread1/spread2/PPE
left honestly unimplemented rather than approximated) for a slower but
verifiably-correct technique over a faster one carrying a real, silent
risk of being wrong.

**The real, acknowledged tradeoff**: a permutation-based, model-agnostic
explainer needs multiple `predict_proba` calls per explained instance
(cost scales with background size × feature count), unlike the
near-instant closed-form attribution `TreeExplainer` gives for a raw tree
model. Local explanations therefore add measurable latency to
`POST /api/v1/predictions` — bounded by keeping the background sample
small (`BACKGROUND_SAMPLE_SIZE = 50`) precisely because this runs
synchronously in that request, not as a background job. See
`19-risk-register.md`.

## Interpretation rules (§34–35, enforced in the UI copy layer, not just here)

| Correct | Incorrect |
|---|---|
| "Feature contributed to the model's prediction." | "Feature caused the disease." |
| "This SHAP value reflects the model's learned pattern on this dataset." | "This proves clinical importance." |

SHAP explains **model behavior**, not medical causation. It does not prove
clinical importance, treatment necessity, or disease certainty. Every
Explanation page includes a visible "XAI limitations" note stating this
plainly, and the conversational assistant is constrained (`13-privacy.md`,
Phase 18 system prompt) to the same "contributed to" phrasing.

## UI representation

- Bar chart of top ±N contributing features (Recharts)
- Explicit "Model Probability" vs "Calibrated Confidence" separation
  (`11-confidence-risk.md`) shown alongside the SHAP chart so a user never
  reads SHAP output as a confidence score.
