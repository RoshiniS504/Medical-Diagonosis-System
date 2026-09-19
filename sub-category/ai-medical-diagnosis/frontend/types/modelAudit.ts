// Mirrors backend/app/schemas/model_audit.py — aggregate, patient-anonymous
// counts only (doctor-override model-accuracy audit, GET /api/v1/doctor/model-audit).
export interface AgreementCounts {
  reviewed_count: number;
  agrees_count: number;
  disagrees_count: number;
  uncertain_count: number;
  agreement_rate: number | null;
}

export interface ConditionAuditBreakdown extends AgreementCounts {
  condition_type: string;
}

export interface ConfidenceAuditBreakdown extends AgreementCounts {
  confidence_label: string;
}

export interface ModelAuditSummary {
  overall: AgreementCounts;
  by_condition: ConditionAuditBreakdown[];
  by_confidence: ConfidenceAuditBreakdown[];
}
