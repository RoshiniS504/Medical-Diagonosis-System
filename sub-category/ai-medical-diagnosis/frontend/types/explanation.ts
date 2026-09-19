// Mirrors backend/app/schemas/explanation.py (Phase 16). Field names
// double as part of the wording discipline (§34/§35): this is the
// model's own attribution of *its* prediction to input features — never
// medical causation.
export interface Contributor {
  feature: string;
  shap_value: number;
}

export interface LocalExplanationResponse {
  prediction_id: string;
  base_value: number;
  shap_values: Record<string, number>;
  top_positive_contributors: Contributor[];
  top_negative_contributors: Contributor[];
  created_at: string;
}

export interface FeatureImportance {
  feature: string;
  mean_abs_shap: number;
}

export interface GlobalExplanationResponse {
  condition_type: string;
  feature_importance_ranking: FeatureImportance[];
}
