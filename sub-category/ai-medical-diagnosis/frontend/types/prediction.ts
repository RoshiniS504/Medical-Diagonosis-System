// confidence_label/uncertainty_state (Phase 15,
// backend/app/services/confidence_service.py): HIGH/MODERATE/LOW/
// INSUFFICIENT_INFORMATION and CONFIDENT/MODERATE_CONFIDENCE/UNCERTAIN/
// INSUFFICIENT_INFORMATION respectively — never medical certainty (§26).
export interface PredictionResponse {
  // The prediction row's own id (Phase 16) — needed to link to
  // /explanation, which is keyed by prediction id, not visit_id like this
  // response itself.
  id: string;
  visit_id: string;
  prediction: string;
  probability: number;
  confidence_label: string;
  uncertainty_state: string;
  model_version: string;
  feature_completeness: number;
  missing_features: string[];
  requires_professional_review: boolean;
  created_at: string;
}
