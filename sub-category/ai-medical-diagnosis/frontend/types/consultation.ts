// Mirrors backend/app/schemas/consultation.py (master prompt §41-43).
// Every field here is professional, doctor-entered content — never
// rendered merged with an AI-Assisted Prediction/SHAP/risk card (§41).

export type ConsultationStatus = "draft" | "completed";

// The doctor's own explicit judgment of whether their clinical assessment
// agrees with the AI prediction shown for this visit — null means "not yet
// assessed", never "disagreed". Feeds model_audit_service.py's real-world
// accuracy report (GET /api/v1/doctor/model-audit).
export type AiAgreement = "agrees" | "disagrees" | "uncertain";

export interface ConsultationOut {
  id: string;
  appointment_id: string;
  clinical_notes: string | null;
  assessment: string | null;
  follow_up_recommendation: string | null;
  status: ConsultationStatus;
  ai_agreement: AiAgreement | null;
  created_at: string;
  updated_at: string;
}

export interface ConsultationUpdateInput {
  clinical_notes?: string;
  assessment?: string;
  follow_up_recommendation?: string;
  status?: ConsultationStatus;
  ai_agreement?: AiAgreement;
}

export interface TestRequestInput {
  test_name: string;
  reason?: string;
}

export interface TestRequestOut {
  test_name: string;
  priority: string;
  explanation: string;
  ai_interpretation_available: boolean;
  created_at: string;
}
