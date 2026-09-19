# 04. Database Design

PostgreSQL. All tables use a surrogate UUID primary key `id`, `created_at`/
`updated_at` timestamps, and soft-delete (`deleted_at`) where the row
represents user-owned data that may need reversible deletion (patients,
visits, reports).

## ER diagram

```mermaid
erDiagram
    USERS ||--o| PATIENTS : "has profile"
    PATIENTS ||--o{ VISITS : "has"
    PATIENTS ||--o{ CONSENT_RECORDS : "acknowledges"
    VISITS ||--o{ VISIT_SYMPTOMS : "contains"
    VISIT_SYMPTOMS }o--|| SYMPTOMS : "references"
    VISITS ||--o{ TEST_RECOMMENDATIONS : "contains"
    VISITS ||--o{ LABORATORY_RESULTS : "contains"
    VISITS ||--o| PREDICTIONS : "produces"
    PREDICTIONS ||--o{ PREDICTION_EXPLANATIONS : "explained by"
    PREDICTIONS ||--o| RISK_ASSESSMENTS : "assessed by"
    PREDICTIONS }o--|| MODEL_VERSIONS : "produced by"
    VISITS ||--o{ CHAT_SESSIONS : "has"
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : "contains"
    VISITS ||--o| REPORTS : "generates"
    USERS ||--o{ AUDIT_LOGS : "performs"

    USERS {
        uuid id PK
        string email UK
        string password_hash
        timestamp created_at
        timestamp last_login_at
    }
    PATIENTS {
        uuid id PK
        uuid user_id FK
        string full_name
        date date_of_birth
        string sex
        timestamp created_at
        timestamp deleted_at
    }
    CONSENT_RECORDS {
        uuid id PK
        uuid patient_id FK
        string notice_version
        boolean acknowledged
        timestamp acknowledged_at
    }
    VISITS {
        uuid id PK
        uuid patient_id FK
        string condition_type
        string status
        string model_version
        boolean requires_professional_review
        timestamp created_at
        timestamp deleted_at
    }
    SYMPTOMS {
        uuid id PK
        string name UK
        string category
    }
    VISIT_SYMPTOMS {
        uuid id PK
        uuid visit_id FK
        uuid symptom_id FK
        string duration
        string severity
        string source
        timestamp recorded_at
    }
    TEST_RECOMMENDATIONS {
        uuid id PK
        uuid visit_id FK
        string rule_id
        string rule_version
        string test_name
        string priority
        text explanation
        jsonb triggering_symptoms
        timestamp created_at
    }
    LABORATORY_RESULTS {
        uuid id PK
        uuid visit_id FK
        string test_name
        string value
        string unit
        string reference_range
        string validation_status
        timestamp created_at
    }
    PREDICTIONS {
        uuid id PK
        uuid visit_id FK
        uuid model_version_id FK
        string model_version
        string predicted_class
        numeric probability
        numeric feature_completeness
        jsonb missing_features
        string confidence_label
        string uncertainty_state
        timestamp created_at
    }
    PREDICTION_EXPLANATIONS {
        uuid id PK
        uuid prediction_id FK "nullable — local only"
        uuid model_version_id FK "nullable — global only"
        string explanation_type
        jsonb shap_values
        timestamp created_at
    }
    RISK_ASSESSMENTS {
        uuid id PK
        uuid prediction_id FK
        string risk_level
        boolean requires_professional_review
        text reason
        timestamp created_at
    }
    CHAT_SESSIONS {
        uuid id PK
        uuid visit_id FK
        timestamp created_at
    }
    CHAT_MESSAGES {
        uuid id PK
        uuid chat_session_id FK
        string role
        text content
        string content_source
        timestamp created_at
    }
    REPORTS {
        uuid id PK
        uuid visit_id FK
        string storage_path
        timestamp generated_at
        timestamp deleted_at
    }
    MODEL_VERSIONS {
        uuid id PK
        string model_name
        string version
        string algorithm
        string dataset_version
        string feature_version
        jsonb hyperparameters
        jsonb evaluation_metrics
        string status
        timestamp trained_at
    }
    AUDIT_LOGS {
        uuid id PK
        uuid user_id FK
        string action
        string resource_type
        uuid resource_id
        string ip_address
        timestamp created_at
    }
```

## Notes per table

- `users` — auth identity only; profile data lives in `patients` (1:1) so
  auth concerns stay separated from clinical profile concerns.
- `patients` — soft-deleted on account-deletion request (FR-026) rather than
  hard-deleted immediately, to preserve referential integrity of historical
  visits during any grace period defined in `13-privacy.md`.
- `visits.condition_type` — `"heart_disease"` | `"diabetes"` | `"parkinsons"`
  (multi-disease expansion). Determines which per-condition config
  (`app/rules/{condition_type}/...`) and trained model
  (`app/ml/registry`, keyed by model name = condition_type) apply to
  everything attached to that visit. **Correction, caught during the
  Phase 16 pass**: this note previously said only `"heart_disease"` was
  actually wired up — stale since multi-disease Sub-phases B/C; all three
  values are accepted and fully wired end-to-end today
  (`schemas/visit.py`'s `ConditionType` Literal).
- `symptoms` — a small controlled vocabulary table, shared across
  conditions at the schema level even though each condition's *normalization*
  draws from its own `app/rules/{condition_type}/symptom_synonyms.json`;
  `visit_symptoms` is the join table carrying per-visit duration/severity/source
  (master prompt §14).
- `test_recommendations` — one row per rule firing, storing the full rule
  trace required by §16: `rule_id`, `rule_version`, `explanation`, and
  `triggering_symptoms` (JSONB array of the *patient's actual* symptom names
  that matched the rule's conditions — distinct from the rule's full
  configured condition list, which lives in each condition's own
  `app/rules/{condition_type}/diagnostic_rules.json` and is quoted into
  `explanation`, so both "what the rule checks for" and "what this patient
  actually had" are recoverable).
- `laboratory_results` — `value` is stored as **text**, not a numeric
  column: real diagnostic results aren't uniformly numeric (an ECG reading
  is categorical — "normal" / "st-t abnormality" / ...), so this table
  accepts either, validated against
  `app/rules/{condition_type}/lab_reference_ranges.json` (per-test expected
  type: numeric-with-plausible-bounds or a fixed categorical set). Numeric
  parsing/encoding into the ML feature space happens during preprocessing
  (`08-ml-methodology.md`), not at
  storage time. `validation_status` is one of `valid` / `invalid` /
  `missing`; invalid/missing results on a *recommended* test block
  prediction readiness (§17) — see `laboratory_service.recommended_tests_all_valid()`.
  Append-only: resubmitting a corrected value adds a new row rather than
  overwriting the prior one, preserving provenance of what was actually
  entered and when.
- `predictions` — append-only (a visit can be predicted more than once as
  more lab data arrives; the latest row is authoritative, same pattern as
  `laboratory_results`). `model_version_id` is **nullable**: each
  `train_{condition_type}.py` degrades gracefully if PostgreSQL isn't
  reachable at training time, so a model can be in active use (file-registry
  `current.json`, keyed by condition_type as `model_name`) without a
  matching `model_versions` row exactly yet; `model_version` (the version
  string) is stored directly alongside so every prediction is still
  traceable to *which* model produced it even in that case. `probability`
  is the raw (but already calibrated, `08-ml-methodology.md`) model output;
  `confidence_label` (Phase 15, `app/services/confidence_service.py`) is a
  further HIGH/MODERATE/LOW/INSUFFICIENT_INFORMATION classification of it
  (§36) — intentionally a separate column so the raw figure and the
  human-facing label can never be conflated in the API response (§26).
  `feature_completeness` / `missing_features` record what the
  feature-mapping layer (`app/ml/inference/feature_mapping_{condition_type}.py`)
  actually had available — this is the input the confidence engine consumes
  for §27's "missing-data completeness" criterion, returning
  `INSUFFICIENT_INFORMATION` instead of a forced label when it falls below
  `COMPLETENESS_THRESHOLD_INSUFFICIENT` (`docs/11-confidence-risk.md`).
  `uncertainty_state` is the identical classification in §27's own wording
  (`CONFIDENT`/`MODERATE_CONFIDENCE`/`UNCERTAIN`/`INSUFFICIENT_INFORMATION`);
  both columns are always populated by `prediction_service.run_prediction`
  now that Phase 15 exists (migration `0008` tightened them from nullable,
  Phase 14's placeholder, to `NOT NULL`).
- `prediction_explanations` (Phase 16, `app/services/shap_service.py`) —
  `explanation_type` is `local` or `global`, and the two are mutually
  exclusive in which FK they populate: `local` sets `prediction_id`
  (`model_version_id` NULL), `global` sets `model_version_id`
  (`prediction_id` NULL) — enforced by a DB `CHECK` constraint (migration
  `0009`), not just application code, since a global explanation isn't
  about any one patient's prediction. `shap_values` holds the full
  per-feature contribution map for `local` rows, or the ranked
  `feature_importance_ranking` for `global` rows — see
  `10-xai-methodology.md`.
- `risk_assessments` (Phase 17, `app/services/risk_service.py`) — unlike
  `predictions`/`laboratory_results`, **not** append-only: `prediction_id`
  is unique (one risk assessment per prediction, generated once,
  synchronously, in the same transaction — a *new* prediction from more
  data arriving gets its own new risk assessment row, the same way it gets
  its own new confidence label). `risk_level` is `LOW`/`MODERATE`/`HIGH`/
  `UNCERTAIN` (§37); `requires_professional_review` here is a refinement
  of `visits.requires_professional_review` (folding in confidence and the
  prediction's own sign, not just the raw emergency flag) — see
  `11-confidence-risk.md`'s decision table.
- `model_versions` — never overwritten (§29); a new training run always
  inserts a new row and flips `status` on the row it supersedes, **scoped
  to that row's own `model_name`** (= condition_type) — a caught-in-review
  bug in an earlier draft of `model_registry_service.py` superseded *every*
  active model regardless of condition, which would have made retraining
  diabetes silently retire the heart-disease model's "active" row too.
- `audit_logs` — records the action and resource identifiers only, not
  medical content (§53).
- `chat_sessions`/`chat_messages` (Phase 18, `app/services/conversation_service.py`)
  — the ER design allows a visit to have more than one session
  (`VISITS ||--o{ CHAT_SESSIONS`), but in practice
  `conversation_service.get_or_create_session` always reuses the visit's
  most recent session, so there is exactly one active thread per visit.
  `chat_messages` is append-only, same discipline as
  `predictions`/`laboratory_results` — a message is never edited after
  being written. `role` is `user` or `assistant`; `content_source` is one
  real column beyond the original ER sketch, added deliberately before
  writing the migration (not after): it records whether an `assistant` row
  came from a real Claude API call (`llm`) or the deterministic,
  never-model-generated emergency-safety-template reply (`safety_template`,
  §39) — `null` for `role="user"`. This keeps every assistant reply
  traceable to which of the two safety layers produced it, the same
  "why did this happen" traceability discipline already applied to rule
  firings (§16) and model versions (§28).
- `reports` (Phase 20, `app/services/report_service.py`) — append-only,
  same pattern as `predictions`/`laboratory_results`/`voice_samples`: a
  visit re-reported after a new prediction gets its own new row and its
  own new PDF file, never overwriting a prior one. `prediction_id` is one
  real column beyond the original ER sketch (`id`/`visit_id`/
  `storage_path`/`generated_at`/`deleted_at`), added before writing the
  migration, not after: it records exactly which prediction a given PDF
  describes, so a later, regenerated prediction never silently
  invalidates what an already-downloaded report says. `storage_path` is
  relative to `backend/app/` (git-ignored `app/media/reports/`), same
  convention `voice_samples.audio_path` already established for its own
  on-disk binary. Generation fails closed with `409 NO_PREDICTION_YET` if
  no prediction exists yet for the visit — §47's own section list can't
  be honestly rendered without one.

## Indexes

`patients(user_id)`, `visits(patient_id, created_at)`,
`visit_symptoms(visit_id)`, `test_recommendations(visit_id)`,
`laboratory_results(visit_id)`, `predictions(visit_id)`,
`risk_assessments(prediction_id, risk_level)`, `chat_messages(chat_session_id, created_at)`,
`audit_logs(user_id, created_at)`, `reports(visit_id)`.

## Transaction boundary (§9)

Creating a visit's ML-facing state (symptoms + tests + labs + prediction +
explanation + risk) happens inside a single SQLAlchemy transaction in
`visit_service.py`. If prediction, SHAP, or risk computation fails, the whole
transaction rolls back — a visit is never left half-populated.

## Migrations

Alembic, one migration per schema change, generated from
`backend/app/models/*.py`. No migration is hand-edited after it has been
applied to a shared environment.
