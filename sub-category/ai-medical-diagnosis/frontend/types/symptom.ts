// All three are wired up on the backend now (multi-disease expansion
// Sub-phases A/B/C). "parkinsons" uses a different data-collection step
// (voice recording, /voice, instead of /laboratory).
export type ConditionType = "heart_disease" | "diabetes" | "parkinsons";

export interface VisitOut {
  id: string;
  patient_id: string;
  condition_type: ConditionType;
  status: string;
  model_version: string | null;
  requires_professional_review: boolean;
  created_at: string;
}

export interface StructuredSymptom {
  name: string;
  duration: string | null;
  severity: string | null;
  source: "text" | "voice";
  recorded_at: string;
}

export interface TestRecommendation {
  rule_id: string;
  rule_version: string;
  test_name: string;
  priority: string;
  explanation: string;
  triggering_symptoms: string[];
  created_at: string;
  // Master prompt §17-19: a test may be clinically recommended without the
  // ML model using it — never restrict recommendations to ML-supported
  // tests, but always surface which are which.
  ai_interpretation_available: boolean;
}

export interface EmergencyWarning {
  pattern_id: string;
  symptom: string;
  message: string;
}

export interface SymptomSubmissionResponse {
  symptoms: StructuredSymptom[];
  test_recommendations: TestRecommendation[];
  emergency: EmergencyWarning | null;
  requires_professional_review: boolean;
}
