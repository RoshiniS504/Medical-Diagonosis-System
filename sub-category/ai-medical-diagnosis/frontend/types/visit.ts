// Mirrors backend/app/schemas/visit.py (Phase 19).
import type { ConditionType } from "@/types/symptom";

export interface LatestPredictionSummary {
  predicted_class: string;
  probability: number;
  confidence_label: string;
  risk_level: string | null;
}

export interface VisitListItem {
  id: string;
  condition_type: ConditionType;
  status: string;
  created_at: string;
  requires_professional_review: boolean;
  latest_prediction: LatestPredictionSummary | null;
}

export interface VisitListResponse {
  items: VisitListItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export type VisitSort = "created_at_desc" | "created_at_asc";

export interface VisitListFilters {
  condition_type?: ConditionType;
  predicted_class?: string;
  risk_level?: string;
  confidence_label?: string;
  date_from?: string;
  date_to?: string;
  search?: string;
  sort?: VisitSort;
  page?: number;
  page_size?: number;
}

export interface VisitCompareSide {
  id: string;
  condition_type: ConditionType;
  created_at: string;
  symptoms: string[];
  lab_results: Record<string, string | null>;
  predicted_class: string | null;
  probability: number | null;
  confidence_label: string | null;
  risk_level: string | null;
}

export interface SymptomDiff {
  only_in_earlier: string[];
  only_in_later: string[];
  in_both: string[];
}

export interface LabValueDiff {
  test_name: string;
  value_earlier: string | null;
  value_later: string | null;
}

export interface VisitComparisonResponse {
  earlier: VisitCompareSide;
  later: VisitCompareSide;
  symptom_differences: SymptomDiff;
  lab_differences: LabValueDiff[];
  prediction_changed: boolean;
  confidence_changed: boolean;
  risk_changed: boolean;
}
