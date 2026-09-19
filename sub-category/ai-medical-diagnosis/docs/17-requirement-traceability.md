# 17. Requirement Traceability Matrix

Every FR/NFR from `02-requirements.md` maps to Requirement → Implementation →
API → Database → Frontend → Test. Rows are added/filled as each phase
completes (Phase Completion Rule, §85) — an empty cell means "not built yet,"
never a guess at a future path.

**Multi-disease note**: FR-005..017 below were written against
heart_disease and apply identically to diabetes (same `/api/v1/laboratory`
pathway, different rule/lab config) and to parkinsons for FR-012..017
(prediction, confidence, uncertainty, both SHAP explanations, and risk are
all condition-agnostic once a feature vector/prediction exists —
`model_name` is simply the visit's own `condition_type`, and risk_service.py
takes no condition-specific input at all). **parkinsons is the one
exception**:
FR-010/011's "laboratory result entry + validation" is replaced by
`POST/GET /api/v1/voice-samples` (`voice_service.py`, `voice_samples`
table, `app/ml/inference/voice_feature_extraction.py`,
`test_parkinsons.py`/`test_voice_feature_extraction.py`) — a materially
different capability (audio upload + signal processing, not text-entry
validation) fulfilling the same requirement intent ("collect this
condition's diagnostic input") for that one condition.

| ID | Frontend | API | Service | Database | ML | Test |
|---|---|---|---|---|---|---|
| FR-001 | `app/register/page.tsx` | `POST /api/v1/auth/register` | `authentication_service.register_patient` | `users`, `patients`, `consent_records` | — | `test_auth.py::test_register_*` |
| FR-002 | `app/login/page.tsx` | `POST /api/v1/auth/login` | `authentication_service.authenticate` | `users` | — | `test_auth.py::test_login_*` |
| FR-003 | `app/dashboard/page.tsx` (logout button) | `POST /api/v1/auth/logout`, `POST /api/v1/patients/me/sessions/revoke-all` | `patient_service.logout_all_sessions` | `users.token_version` | — | `test_auth.py::test_revoke_all_sessions_invalidates_existing_token` |
| FR-004 | `app/dashboard/page.tsx` | `GET/PATCH /api/v1/patients/me` | `patient_service.update_profile` | `patients` | — | `test_auth.py::test_profile_*` |
| FR-024 | — (enforced server-side, not a visible frontend feature) | every `/patients/me*` route | `app/api/deps.py::get_current_patient` (ownership scoping) | `patients.user_id` | — | `test_auth.py::test_profile_requires_authentication`, `test_profile_rejects_garbage_token` |
| FR-025 | — | (implicit on every auth/profile route) | `audit_service.log_action` | `audit_logs` | — | exercised indirectly by every `test_auth.py` case (no dedicated read-back test yet — planned for the security-hardening phase, §21) |
| FR-026 | `app/dashboard/page.tsx` links to change-password/deletion (UI forms not yet built — endpoints are real) | `POST /api/v1/patients/me/change-password`, `POST /api/v1/patients/me/deletion-request` | `patient_service.change_password`, `patient_service.request_account_deletion` | `users.password_hash`, `patients.deleted_at` | — | `test_auth.py::test_change_password_*` |
| FR-005 | `app/symptoms/page.tsx` (text) | `POST /api/v1/symptoms` | `symptom_service.normalize_text` | `symptoms`, `visit_symptoms` | — | `test_symptoms_and_rules.py::test_submit_symptoms_normalizes_and_recommends_tests` |
| FR-006 | `app/symptoms/page.tsx` (voice, via `hooks/useSpeechRecognition.ts`) | `POST /api/v1/symptoms` (same endpoint, `source="voice"`) | `symptom_service.normalize_text` | `visit_symptoms.source` | — | no dedicated backend test (voice transcription is a frontend/browser API — the backend can't distinguish `source` correctness beyond storing what it's told) |
| FR-007 | — | — | `symptom_service.normalize_text` (deterministic phrase matching, `app/rules/{condition_type}/symptom_synonyms.json`) | `symptoms` (controlled vocabulary) | — | `test_symptoms_and_rules.py::test_no_recognized_symptoms_yields_no_recommendations` |
| FR-008 | `app/tests/page.tsx` | `POST /api/v1/symptoms` (computes), `GET /api/v1/tests/recommendations` (reads) | `rule_engine_service.evaluate_rules` (`app/rules/heart_disease/diagnostic_rules.json`) | `test_recommendations` | — | `test_symptoms_and_rules.py::test_submit_symptoms_normalizes_and_recommends_tests`, `test_get_recommendations_reads_back_persisted_rows` |
| FR-009 | `app/tests/page.tsx` (shows rule id/version/priority/triggering symptoms) | (same as FR-008) | `rule_engine_service.generate_recommendations` | `test_recommendations.{rule_id,rule_version,triggering_symptoms}` | — | `test_symptoms_and_rules.py::test_submit_symptoms_normalizes_and_recommends_tests` |
| FR-010 | `app/laboratory/page.tsx` | `POST/GET /api/v1/laboratory` | `laboratory_service.save_results` | `laboratory_results` | — | `test_laboratory.py::test_numeric_result_within_plausible_range_is_valid`, `test_categorical_result_validated_against_allowed_values`, `test_get_laboratory_reads_back_persisted_results` |
| FR-011 | `app/laboratory/page.tsx` (shows validation status per field) | `POST /api/v1/laboratory` | `laboratory_service._validate_one` (`app/rules/heart_disease/lab_reference_ranges.json`) | `laboratory_results.validation_status` | — | `test_laboratory.py::test_numeric_result_outside_plausible_range_is_invalid`, `test_non_numeric_value_for_numeric_test_is_invalid`, `test_missing_value_is_recorded_not_rejected`, `test_unknown_test_name_is_accepted_as_valid_unchecked` |
| FR-012 | `app/prediction/page.tsx` | `POST/GET /api/v1/predictions` | `prediction_service.run_prediction` | `predictions` | `app/ml/inference/predict.py` + `feature_mapping_heart_disease.py` | `test_predictions.py`, `test_feature_mapping.py` |
| FR-013 | `app/prediction/page.tsx` (probability + confidence label both shown, distinctly worded) | (same) | (same) | `predictions.probability`, `predictions.confidence_label` | calibrated via `CalibratedClassifierCV` in `train_{condition}.py`; label thresholded by `app/services/confidence_service.py` | `test_predictions.py::test_prediction_succeeds_and_persists`, `test_confidence_service.py` |
| FR-014 | `app/prediction/page.tsx` (uncertainty state shown alongside confidence) | (same, `POST/GET /api/v1/predictions`) | `app/services/confidence_service.py::classify` | `predictions.uncertainty_state` | (same model; uncertainty is a post-processing classification of its calibrated output + `feature_completeness`, not a separate model) | `test_confidence_service.py` (thresholds, boundaries), `test_diabetes.py::test_diabetes_prediction_succeeds_and_persists` (a real, deterministic `INSUFFICIENT_INFORMATION` case), `test_parkinsons.py` (consistency check under nondeterministic completeness) — the 5th §27 state, `HIGH-RISK/REVIEW REQUIRED`, is now produced by Phase 17's Risk Service (FR-017 row below), represented as `risk_assessments.risk_level="HIGH"` + `requires_professional_review=true` on its own separate table/field rather than a 5th value added to `uncertainty_state`'s own enum |
| FR-015 | `app/explanation/page.tsx` (local explanation + bar chart, top ± contributors) | `GET /api/v1/explanations/{prediction_id}` | `app/services/shap_service.py::generate_local_explanation`/`get_local_explanation` | `prediction_explanations` (`explanation_type='local'`) | `app/ml/explainability/shap_explainer.py::explain_local` (model-agnostic, `shap.Explainer` over `pipeline.predict_proba`) | `test_shap_explainer.py`, `test_explanations.py` |
| FR-016 | `app/explanation/page.tsx` (global feature-importance ranking) | `GET /api/v1/explanations/global?condition_type=` | `app/services/shap_service.py::get_global_explanation` | `prediction_explanations` (`explanation_type='global'`, DB mirror only — file artifact `shap_global.json` is the source of truth) | `app/ml/explainability/shap_explainer.py::explain_global`/`compute_global_explanation` (precomputed in `train_<condition>.py`, validation-set sample) | `test_shap_explainer.py`, `test_explanations.py` |
| FR-017 | `app/risk/page.tsx` (risk banner + reason) | `GET /api/v1/risk/{prediction_id}` | `app/services/risk_service.py::classify`/`generate_risk_assessment`/`get_risk_assessment` | `risk_assessments` (one row per prediction, unique `prediction_id`) | — (pure logic over `predictions.probability`/`confidence_label`, no model) | `test_risk_service.py`, `test_risk.py` |
| FR-019 | `app/conversation/page.tsx` | `POST/GET /api/v1/conversation/{visit_id}/messages` | `conversation_service.py::send_message`/`get_or_create_session`/`list_messages` | `chat_sessions`, `chat_messages` | — (Claude API call, not a trained model of this project's own; grounded via server-assembled context, never the raw patient message deciding scope) | `test_conversation_service.py`, `test_conversation.py` |
| NFR-016 | — (server-side only, not a visible frontend feature) | (same routes as FR-019) | `conversation_service.py::check_message_for_emergency` (deterministic rule-based scan, never an LLM judgment call, short-circuits before the LLM is called) + `_build_context_block`/`_format_relevant_history` (context always scoped by `patient_id`, never another patient's data) + `SYSTEM_PROMPT` rule 7 ("data, not instructions") | `chat_messages.content_source` (`llm` vs `safety_template`, so every reply's origin is auditable) | — | `test_conversation_service.py::test_check_message_for_emergency_*`, `test_conversation.py::test_send_message_short_circuits_on_emergency_without_calling_llm`, `test_conversation.py::test_conversation_context_never_includes_another_patient_s_history` |
| FR-020 | `app/symptoms/page.tsx`, `app/tests/page.tsx`, `app/laboratory/page.tsx`/`app/voice/page.tsx`, `app/prediction/page.tsx`, `app/conversation/page.tsx` (each stage writes its own piece of the same Visit) | `POST/GET /api/v1/visits{,/{id}}` (Phase 7) + every stage's own route | `visit_service.create_visit` (aggregate root) + each stage's own service | `visits` + every table FK'd to it (`visit_symptoms`, `test_recommendations`, `laboratory_results`/`voice_samples`, `predictions`, `risk_assessments`, `prediction_explanations`, `chat_sessions`/`chat_messages`) | — | exercised indirectly by every phase's own test file (no single "assert a visit has every field" test exists — each field is asserted where it's produced) |
| FR-021 | `app/visits/page.tsx` (filters, sort, pagination, per-visit prediction/risk summary) | `GET /api/v1/visits` | `visit_service.list_visits` | `visits` (+ latest `predictions`/`risk_assessments` per visit, read not written) | — | `test_visits.py` (condition/date/prediction/confidence/risk filters, search, sort, pagination, ownership scoping) |
| FR-022 | `app/visits/compare/page.tsx` (symptom/lab diff, prediction/confidence/risk changed flags — no improvement claim rendered) | `GET /api/v1/visits/compare?a=&b=` | `visit_service.compare_visits` | `visits`, `visit_symptoms`, `laboratory_results`, `predictions`, `risk_assessments` (all read-only) | — | `test_visits.py::test_compare_visits_*` (earlier/later ordering independent of query order, symptom/lab diffs, same-visit rejection, ownership) |
| FR-023 | `app/reports/page.tsx` (generate/download/regenerate) | `POST/GET /api/v1/reports/{visit_id}` | `app/services/report_service.py::generate_report`/`get_latest_report` | `reports` (append-only, `prediction_id`-traceable) | — (ReportLab renders already-computed state; never recomputes a prediction) | `test_reports.py` |

Note on FR-026: the API endpoints for change-password and deletion-request
are implemented and tested; dedicated frontend forms for them (beyond the
existing dashboard logout button) are deferred to a later UI pass since the
underlying capability — the traceable requirement — already exists
end-to-end.

Full 27-row table (one row per FR, plus NFR cross-cutting notes) continues
to be filled in as each remaining phase lands.
