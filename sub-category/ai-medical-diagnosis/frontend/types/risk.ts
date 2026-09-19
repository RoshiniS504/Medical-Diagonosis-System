// Mirrors backend/app/schemas/risk.py (Phase 17).
export interface RiskAssessmentResponse {
  prediction_id: string;
  risk_level: "LOW" | "MODERATE" | "HIGH" | "UNCERTAIN";
  requires_professional_review: boolean;
  reason: string;
  created_at: string;
}
