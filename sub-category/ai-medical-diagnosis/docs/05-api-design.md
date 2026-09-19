# 05. API Design

Versioned REST, `/api/v1/...`, Pydantic request/response schemas, documented
via OpenAPI/Swagger at `/docs`. All routes except `/health`, `/auth/register`,
and `/auth/login` require a valid JWT; all resource routes additionally
enforce ownership (a patient can only ever touch their own rows — §11).

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness check (no auth) |
| POST | `/api/v1/auth/register` | Create account + patient profile + consent record |
| POST | `/api/v1/auth/login` | Issue JWT |
| POST | `/api/v1/auth/renew` | Silently reissue a fresh JWT for an already-valid session (R2-04, not in the master prompt's own table — see note below) |
| POST | `/api/v1/auth/logout` | Invalidate session |
| GET/PATCH | `/api/v1/patients/me` | View/update own profile |
| POST | `/api/v1/visits` | Create a visit (minimal — see note below) |
| GET | `/api/v1/visits/{id}` | Fetch a visit (ownership-checked) |
| GET | `/api/v1/visits` | List/filter/paginate visit history (Phase 19) |
| GET | `/api/v1/visits/compare?a=&b=` | Compare two visits (Phase 19) |
| POST | `/api/v1/visits/{id}/cancel` | Owner-initiated abandonment (not in the master prompt's own table — added closing audit finding G-01, `app/services/visit_state.py`); `409 VISIT_ALREADY_PREDICTED` once a prediction exists, idempotent if already cancelled |
| POST | `/api/v1/symptoms` | Submit free-text/voice-confirmed symptoms; normalizes them **and** (re)computes rule-based test recommendations for the visit in the same call |
| GET | `/api/v1/tests/recommendations?visit_id=` | Read-only: re-displays recommendations already computed by `POST /symptoms` (a GET must not have side effects) |
| POST | `/api/v1/laboratory` | Submit lab results for a visit (append-only — see note below) |
| GET | `/api/v1/laboratory?visit_id=` | Read back a visit's laboratory results |
| POST | `/api/v1/voice-samples` | Upload a voice recording (multipart; `condition_type="parkinsons"` only — see note below) |
| GET | `/api/v1/voice-samples?visit_id=` | Read back a visit's voice samples |
| POST | `/api/v1/predictions` | Run ML prediction for a visit (loads its own stored symptoms/labs — see note below) |
| GET | `/api/v1/predictions/{visit_id}` | Read the latest prediction for a visit |
| GET | `/api/v1/explanations/{prediction_id}` | SHAP local explanation (already computed at prediction time — see note below) |
| GET | `/api/v1/explanations/global?condition_type=` | SHAP global/model-level explanation (precomputed at training time) |
| GET | `/api/v1/risk/{prediction_id}` | Risk assessment for a prediction (already computed at prediction time — see note below) |
| POST | `/api/v1/conversation/{visit_id}/messages` | Send a message to the contextual assistant (rate-limited — see note below) |
| GET | `/api/v1/conversation/{visit_id}/messages` | Read back a visit's conversation transcript so far (not in the master prompt's own table — added for the same "the frontend needs a side-effect-free way to render existing state on load" reason `GET /api/v1/visits/{id}` was pulled forward in Phase 7) |
| POST | `/api/v1/reports/{visit_id}` | Generate PDF report |
| GET | `/api/v1/reports/{visit_id}` | Download previously generated report |

**`POST /api/v1/auth/renew`** (R2-04, `app/services/authentication_service.py::renew_token`):
no request body — the caller's own `Authorization` header is the only
input. Requires an already-valid, not-yet-expired token (enforced by the
same `get_current_user` dependency every protected route uses — a missing/
expired/stale token gets the identical `401 INVALID_TOKEN` it would from
any other route); reissues a fresh token for the same identity and
`token_version`. **Documented tradeoff**: unlimited silent renewal means
`JWT_EXPIRATION_MINUTES` no longer bounds the *total* lifetime a leaked,
continuously-renewed token stays valid, only how long it survives once
renewal stops — see `docs/19-risk-register.md`. The frontend calls this
proactively when a session is a few minutes from expiring
(`SessionExpiryWarning`), never as a background poll independent of that
warning being shown.

**Note on visits**: the ER design (`04-database-design.md`) makes Visit the
aggregate root every other table hangs off, so `POST/GET /api/v1/visits{,/{id}}`
had to exist starting in Phase 7 — earlier than the full "Visit management"
phase (§44-46) that lists/filters/compares them. Phase 7 implemented only
create + ownership-checked fetch; history/search/filter/pagination/comparison
were added in Phase 19.

**`GET /api/v1/visits` request/response** (Phase 19, `visit_service.list_visits`):
query params `condition_type`, `predicted_class`, `risk_level`,
`confidence_label`, `date_from`, `date_to`, `search` (matches
condition/prediction/symptom names), `sort` (`created_at_desc`, the
default, or `created_at_asc`), `page` (≥1), `page_size` (1-100, default
20) — all optional. Response:

```json
{
  "items": [
    {
      "id": "uuid", "condition_type": "heart_disease", "status": "in_progress",
      "created_at": "...", "requires_professional_review": false,
      "latest_prediction": {
        "predicted_class": "heart_disease_present", "probability": 0.82,
        "confidence_label": "HIGH", "risk_level": "HIGH"
      }
    }
  ],
  "total": 5, "page": 1, "page_size": 20, "total_pages": 1
}
```

`latest_prediction` is `null` for a visit no prediction has been run for
yet. Filtering/sorting/pagination happens **in Python, over this one
patient's own visits, not as a SQL query** — a deliberate simplification
documented in `visit_service.py`'s module docstring (never "unlimited" in
the sense §45 warns against, since it's always scoped to one patient, and
the *response* is still fully paginated).

**`GET /api/v1/visits/compare?a=&b=` response** (Phase 19,
`visit_service.compare_visits`): both visit ids ownership-checked
(`404 VISIT_NOT_FOUND` if either isn't the caller's own), rejects comparing
a visit to itself (`400 SAME_VISIT_COMPARISON`). The two sides of the
response are always `earlier`/`later` by actual `created_at` — **not**
`a`/`b` by query-string position — so the comparison reads as "before vs.
after" no matter which order the two ids are passed in:

```json
{
  "earlier": { "id": "...", "condition_type": "...", "created_at": "...", "symptoms": ["chest pain"], "lab_results": {"...": "..."}, "predicted_class": "...", "probability": 0.7, "confidence_label": "MODERATE", "risk_level": "MODERATE" },
  "later": { "...": "same shape" },
  "symptom_differences": { "only_in_earlier": ["chest pain"], "only_in_later": ["shortness of breath"], "in_both": [] },
  "lab_differences": [ { "test_name": "...", "value_earlier": "210", "value_later": "250" } ],
  "prediction_changed": false, "confidence_changed": true, "risk_changed": false
}
```

Per §46, this is **only ever a diff of raw facts** — every field states
what changed, never whether that change is better or worse; no
"improved"/"worsened" wording appears anywhere in the response or is ever
computed.

**`POST /api/v1/reports/{visit_id}` / `GET /api/v1/reports/{visit_id}`**
(Phase 20, `app/services/report_service.py`): `POST` requires a prediction
to already exist for the visit (`409 NO_PREDICTION_YET` otherwise — §47's
own section list can't be honestly rendered without one) and returns JSON
metadata only (`id`, `visit_id`, `prediction_id`, `generated_at`) — the PDF
bytes themselves are only ever served by `GET`, which streams
`application/pdf` and always serves the **latest** report (reports are
append-only, same pattern as predictions). **Not implemented**: the
`Idempotency-Key` header this doc's own "Idempotency" section below
describes — see `docs/19-risk-register.md`'s existing note on that gap
(audit finding G-04); calling `POST` twice creates two report rows and two
PDF files, exactly like calling `POST /predictions` twice creates two
predictions. Rate-limited (§51).

**`POST /api/v1/visits` request** (multi-disease expansion): `{"condition_type": "heart_disease" | "diabetes" | "parkinsons"}`,
optional (defaults to `"heart_disease"`) — all three are accepted now that
Sub-phase C (Parkinson's voice pathway) is wired up. Every downstream call
(symptom normalization, rule engine, lab validation or voice-sample
gating, prediction) branches on the visit's `condition_type` to load that
condition's own config/model — see `06-dataset.md` and
`08-ml-methodology.md`.

**`POST /api/v1/voice-samples` request/response** (multipart, not JSON):
form fields `visit_id` + `audio` (the recorded file, any format ffmpeg can
decode — webm/ogg from the browser's MediaRecorder, or WAV). Rejects with
`409 CONDITION_MISMATCH` if the visit's `condition_type` isn't
`"parkinsons"`, `400 EMPTY_UPLOAD` for a zero-byte file, and
`413 UPLOAD_TOO_LARGE` past 20MB. Response:

```json
{
  "samples": [
    {
      "id": "uuid",
      "validation_status": "valid",
      "extracted_features": { "MDVP:Fo(Hz)": 148.2, "RPDE": null, "...": "..." },
      "missing_features": ["RPDE", "spread1", "spread2", "PPE"],
      "created_at": "..."
    }
  ],
  "has_valid_sample": true
}
```

Append-only, same pattern as laboratory results — `samples` is every
upload so far for the visit, not just this call. `missing_features` always
includes RPDE/spread1/spread2/PPE (never implemented,
`app/ml/inference/voice_feature_extraction.py`) and may include DFA/D2 too
if the nonlinear-dynamics estimation didn't converge on that particular
recording (best-effort, not guaranteed).

**`POST /api/v1/conversation/{visit_id}/messages` request/response** (Phase
18, `app/services/conversation_service.py`): request is `{"message": "..."}`
(1-4000 chars, blank rejected with `422`). Response:

```json
{
  "session_id": "uuid",
  "visit_id": "uuid",
  "messages": [
    { "role": "user", "content": "...", "content_source": null, "created_at": "..." },
    { "role": "assistant", "content": "...", "content_source": "llm", "created_at": "..." }
  ],
  "emergency_warning": false
}
```

Every call returns the **full transcript so far**, not just the new turn —
simplest for the frontend to render, and naturally bounded since each call
only ever adds two rows. Two safety layers, in order: (1) a deterministic,
rule-based scan of the message text (reusing the exact same
`symptom_service.normalize_text` + `rule_engine_service.check_emergency`
machinery as symptom intake, §39) — a match short-circuits the request
entirely, `emergency_warning: true`, and the `assistant` reply is a fixed,
non-model-generated template (`content_source: "safety_template"`), never
sent to the LLM; (2) otherwise, a real Claude API call grounded in a
server-assembled context block (current visit's symptoms/tests/labs-or-voice/
prediction/confidence/risk/SHAP, plus a small capped summary of this same
patient's other visits — never another patient's data, NFR-016) —
`content_source: "llm"`. Fails closed with `503 CONVERSATION_NOT_CONFIGURED`
if `ANTHROPIC_API_KEY` is unset, or `503 CONVERSATION_UNAVAILABLE` if the
Anthropic API call itself fails — never a fabricated reply either way. Full
design rationale in `app/services/conversation_service.py`'s module
docstring and `12-security.md`.

## `POST /api/v1/symptoms`

**Request**

```json
{
  "visit_id": "uuid",
  "raw_text": "I have chest pain for 3 days",
  "source": "text"
}
```

`source` is `"text"` or `"voice"` — the frontend sets `"voice"` only after the
patient has reviewed/edited the Web Speech API transcript (§13); there is no
separate backend voice endpoint.

**Response**

```json
{
  "symptoms": [
    { "name": "chest pain", "duration": "3 days", "severity": null, "source": "text", "recorded_at": "..." }
  ],
  "test_recommendations": [
    {
      "rule_id": "RULE-H05",
      "rule_version": "1.0",
      "test_name": "Resting Electrocardiogram (ECG)",
      "priority": "standard",
      "explanation": "Configured symptom rule triggered: chest pain warrants a baseline resting ECG...",
      "triggering_symptoms": ["chest pain"],
      "created_at": "..."
    }
  ],
  "emergency": null,
  "requires_professional_review": false
}
```

`symptoms` is the visit's **full current** structured symptom set (every
submission so far, not just this one), and `test_recommendations` is
regenerated from that full set each call — so a later submission correctly
updates recommendations rather than accumulating stale ones. `emergency` is
non-null only when a configured emergency pattern (`app/rules/emergency_patterns.json`)
matches; when it does, `requires_professional_review` is also `true` and the
visit itself is flagged, but rule-based test recommendations still run
(displaying an emergency warning is not "attempting a diagnosis" — §39).

## `POST /api/v1/laboratory`

**Request**

```json
{
  "visit_id": "uuid",
  "results": [
    { "test_name": "Lipid Panel (Serum Cholesterol)", "value": "210", "unit": "mg/dL" },
    { "test_name": "Fasting Blood Sugar", "value": null }
  ]
}
```

`value` is a string, not a JSON number — some recommended tests are
categorical (e.g. an ECG reading of `"normal"`), so both are validated the
same way against `app/rules/lab_reference_ranges.json`. `value: null` (or
omitted/blank) explicitly means "not available yet" and is stored as
`validation_status: "missing"`, never guessed (§17).

**Response**

```json
{
  "results": [
    {
      "test_name": "Lipid Panel (Serum Cholesterol)",
      "value": "210",
      "unit": "mg/dL",
      "reference_range": "125-200",
      "validation_status": "valid",
      "created_at": "..."
    }
  ],
  "all_recommended_tests_valid": false
}
```

`results` is the visit's **full** append-only history (every submission so
far, not just this call) — a corrected resubmission adds a new row rather
than overwriting the old one. `all_recommended_tests_valid` is `true` only
once every distinct test the rule engine recommended for this visit has at
least one `"valid"` result somewhere in that history; this is the gate
Phase 14's prediction step checks before running (Data Validation → ML
Prediction, per the master prompt's own pipeline diagram).

## `POST /api/v1/predictions`

**Request**

```json
{ "visit_id": "uuid" }
```

Only `visit_id` — symptoms and laboratory results are **not** re-sent here.
An earlier draft of this doc had them in the request body, written before
Phases 7-9 existed; now that they're persisted and validated server-side
(`visit_symptoms`, `laboratory_results`), accepting a second, client-supplied
copy in this request would let a caller bypass that validation entirely.
The service loads the visit's own stored, already-validated data instead.
Fails with `409 LABORATORY_DATA_INCOMPLETE` (heart_disease/diabetes) unless
every test the rule engine recommended has at least one valid result
(`laboratory_service.recommended_tests_all_valid`), or `409 VOICE_SAMPLE_REQUIRED`
(parkinsons) unless a valid voice sample exists
(`voice_service.has_valid_voice_sample`) — `prediction_service._is_data_ready`
is the single condition-aware gate deciding which check applies. Also fails
with `503 NO_TRAINED_MODEL` if that condition's training script has never
been run in this environment (never a fabricated result — §91).

**Response**

```json
{
  "id": "uuid",
  "visit_id": "uuid",
  "prediction": "heart_disease_present",
  "probability": 0.71,
  "confidence_label": "MODERATE",
  "uncertainty_state": "MODERATE_CONFIDENCE",
  "model_version": "20260101120000",
  "feature_completeness": 0.818,
  "missing_features": ["Age", "Sex"],
  "requires_professional_review": false,
  "created_at": "..."
}
```

`id` (Phase 16) is the prediction row's own id — needed to call
`GET /api/v1/explanations/{id}` below, which is keyed by prediction id,
unlike this endpoint which is keyed by `visit_id`.

`confidence_label` (Phase 15, `app/services/confidence_service.py`) is
`HIGH`/`MODERATE`/`LOW`/`INSUFFICIENT_INFORMATION`, thresholded off
`max(probability, 1 - probability)` — the calibrated probability of
whichever class was actually predicted (§26/§36, `docs/11-confidence-risk.md`)
— never off the raw positive-class `probability` field directly.
`uncertainty_state` is the identical classification in §27's own wording
(`CONFIDENT`/`MODERATE_CONFIDENCE`/`UNCERTAIN`/`INSUFFICIENT_INFORMATION`).
Both become `INSUFFICIENT_INFORMATION` together, instead of a forced label,
whenever `feature_completeness` falls below `COMPLETENESS_THRESHOLD_INSUFFICIENT`
— never a forced-looking confident answer built on too little data (§27).
No `risk_level` field on *this* response — that's a separate fetch,
`GET /api/v1/risk/{id}` below (same pattern as the explanation endpoints:
this response stays lean, the richer object is its own resource).

`missing_features` lists which of the model's 11 inputs weren't available
for this prediction — e.g. `Age`/`Sex` if the patient's profile isn't
filled in. Unlike the project's earlier UCI-file-based design (which had 2
of 13 features permanently unmappable), this dataset has **no** structurally
unmappable feature: every one of `heart.csv`'s 11 columns is derivable from
patient profile, symptoms, or a lab entry once that data is actually
provided (`07-data-dictionary.md`). Whatever *is* missing still goes through
the model's own imputer rather than failing the request.
`requires_professional_review` (Phase 17, `app/services/risk_service.py`)
reflects the prediction's own risk assessment, not the raw
`visits.requires_professional_review` emergency flag directly — a strict
refinement, since the emergency case is still always `true` here too, plus
more cases the risk engine flags on its own (e.g. any positive prediction,
per `11-confidence-risk.md`'s decision table). `prediction` is condition-specific:
`"heart_disease_present"`/`"no_heart_disease"` for `condition_type="heart_disease"`,
`"diabetes_present"`/`"no_diabetes"` for `"diabetes"`,
`"parkinsons_present"`/`"no_parkinsons"` for `"parkinsons"`
(`prediction_service.py`'s `_CONDITION_LABELS`) — the same `503`/`501`
error semantics apply to all three (the `409` code differs by condition,
see above).

Wording rule enforced at the API layer (never in free text elsewhere): the
frontend renders this as *"The model predicts **heart disease present**
with an estimated probability of 71%"* — never *"You definitely have heart
disease."*

## `GET /api/v1/explanations/{prediction_id}`

Phase 16 (`app/services/shap_service.py`, `docs/10-xai-methodology.md`).
The explanation was already computed and persisted synchronously inside
`POST /api/v1/predictions` (NFR-014 groups prediction + confidence + SHAP
into one transactional write) — this is a pure read, never a trigger for a
fresh SHAP computation. Ownership-checked the same way as
`GET /api/v1/predictions/{visit_id}` (via the prediction's own visit),
404s as `PREDICTION_NOT_FOUND` for a missing/not-owned prediction and
`NO_EXPLANATION_YET` in the (practically unreachable — see
`19-risk-register.md`) case of a prediction that somehow has no stored
explanation.

**Response**

```json
{
  "prediction_id": "uuid",
  "base_value": 0.41,
  "shap_values": { "Age": 0.08, "ChestPainType": 0.15, "...": "..." },
  "top_positive_contributors": [{ "feature": "ChestPainType", "shap_value": 0.15 }],
  "top_negative_contributors": [{ "feature": "MaxHR", "shap_value": -0.06 }],
  "created_at": "..."
}
```

`shap_values` is keyed by the model's own raw input feature names (the
same ones `missing_features` above uses) — **not** the one-hot-expanded
columns the pipeline's `ColumnTransformer` uses internally, since the
explainer wraps `pipeline.predict_proba` directly rather than the
transformed matrix (`10-xai-methodology.md`). Wording rule (§34/§35,
enforced in frontend copy, not just here): every rendering of this data
says a feature *"contributed to the model's prediction"* — never *"caused
the disease."*

## `GET /api/v1/explanations/global?condition_type=`

Reads `shap_global.json` directly from that condition's **current** model
version's file-registry directory (`app/ml/registry/`) — mirroring exactly
how `POST /api/v1/predictions` reads `model.pkl` from the same place
rather than through the database. Fails `503 NO_TRAINED_MODEL` under the
same condition as prediction itself: no training run has happened yet for
that `condition_type` in this environment.

**Response**

```json
{
  "condition_type": "heart_disease",
  "feature_importance_ranking": [
    { "feature": "ChestPainType", "mean_abs_shap": 0.19 },
    { "feature": "Oldpeak", "mean_abs_shap": 0.14 }
  ]
}
```

Computed once at training time over a sample of the **validation** set
(held out from what the model was fit on — a more honest "what generally
matters" signal than aggregating over training rows), not recomputed per
request.

## `GET /api/v1/risk/{prediction_id}`

Phase 17 (`app/services/risk_service.py`, `docs/11-confidence-risk.md`).
Generated synchronously alongside the prediction (same transaction as the
Prediction row, its confidence label, and its SHAP explanation — NFR-014)
— this is a pure read, never a recomputation. Ownership-checked the same
way as `GET /api/v1/explanations/{prediction_id}` (via the prediction's
own visit), 404s as `PREDICTION_NOT_FOUND` for a missing/not-owned
prediction and `NO_RISK_ASSESSMENT_YET` in the (practically unreachable)
case of a prediction with no stored assessment.

**Response**

```json
{
  "prediction_id": "uuid",
  "risk_level": "HIGH",
  "requires_professional_review": true,
  "reason": "The model predicts the condition is present with high confidence.",
  "created_at": "..."
}
```

`risk_level` is `LOW`/`MODERATE`/`HIGH`/`UNCERTAIN` (§37) — see
`11-confidence-risk.md`'s exact decision table (an emergency-pattern match
always wins, then low/insufficient confidence, then the prediction's own
sign at whatever confidence remains). `requires_professional_review` here
is the same value already folded into the `/predictions` response's own
field of the same name (Phase 17) — this endpoint is where the underlying
`risk_level` category and the human-readable `reason` become visible.

## Error format

```json
{
  "error": {
    "code": "INVALID_LAB_RESULT",
    "message": "Laboratory result is invalid.",
    "request_id": "..."
  }
}
```

No stack traces, SQL, file paths, or secrets are ever included (§50). Every
error response carries a `request_id` that also appears in the audit log for
correlation.

## Idempotency

`POST /api/v1/visits`, `POST /api/v1/predictions`, and `POST /api/v1/reports/{visit_id}`
accept an `Idempotency-Key` header; a repeated key within its retention
window returns the original result instead of creating a duplicate (§49).

## Rate limiting

Applied per-IP and per-account to: login, registration, password change,
`POST /predictions`, `POST /conversation/*/messages`, `POST /reports/*`
(§51). Limits are configuration-driven, not hardcoded.
