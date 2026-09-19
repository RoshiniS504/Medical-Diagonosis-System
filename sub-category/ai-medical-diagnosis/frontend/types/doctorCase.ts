// Mirrors backend/app/schemas/doctor_case.py (master prompt §40-41).
// AI-generated fields and doctor-entered `consultation` stay separate
// top-level fields all the way through — never merge them when rendering.
import type { AppointmentOut } from "@/types/appointment";
import type { PatientProfile } from "@/types/auth";
import type { ConsultationOut } from "@/types/consultation";
import type { LocalExplanationResponse } from "@/types/explanation";
import type { LaboratoryResultOut } from "@/types/laboratory";
import type { RiskAssessmentResponse } from "@/types/risk";
import type { StructuredSymptom, TestRecommendation } from "@/types/symptom";
import type { VoiceSampleOut } from "@/types/voiceSample";

export interface VisitCaseInfoOut {
  id: string;
  condition_type: string;
  status: string;
  requires_professional_review: boolean;
  created_at: string;
}

export interface LatestPredictionOut {
  id: string;
  predicted_class: string;
  prediction_probability: number;
  confidence_label: string;
  uncertainty_state: string;
  model_version: string;
  risk_level: string | null;
  created_at: string;
}

export interface DoctorCaseSummaryOut {
  appointment: AppointmentOut;
  consultation: ConsultationOut | null;
  patient: PatientProfile;
  visit: VisitCaseInfoOut | null;
  symptoms: StructuredSymptom[];
  test_recommendations: TestRecommendation[];
  laboratory_results: LaboratoryResultOut[];
  voice_samples: VoiceSampleOut[];
  latest_prediction: LatestPredictionOut | null;
  risk: RiskAssessmentResponse | null;
  explanation: LocalExplanationResponse | null;
  previous_visit_count: number;
}
