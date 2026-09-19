# Migrations

Alembic, run from `backend/` (where `alembic.ini` lives): `alembic upgrade head`.
The Docker image runs this automatically on container start via
`docker-entrypoint.sh` before `uvicorn` boots.

One migration file per schema change, generated from `app/models/*.py`.
Never hand-edit a migration after it has been applied to a shared
environment — write a new one instead.

| Revision | Adds |
|---|---|
| `0001_create_auth_tables` | `users`, `patients`, `consent_records`, `audit_logs` (Phase 5–6) |
| `0002_create_symptom_and_rule_tables` | `visits`, `symptoms`, `visit_symptoms`, `test_recommendations` (Phase 7–8) |
| `0003_create_laboratory_results` | `laboratory_results` (Phase 9) |
| `0004_create_model_versions` | `model_versions` (Phase 13, DB-side mirror of the file-based registry in `app/ml/registry/`) |
| `0005_create_predictions` | `predictions` (Phase 14) |
| `0006_add_condition_type_to_visits` | `visits.condition_type` (multi-disease expansion, Sub-phase A) |
| `0007_create_voice_samples` | `voice_samples` (multi-disease expansion, Sub-phase C) |
