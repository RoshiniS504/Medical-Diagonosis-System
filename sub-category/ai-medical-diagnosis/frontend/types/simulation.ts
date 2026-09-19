// Mirrors backend/app/schemas/simulation.py (What-If Simulator). A
// transient, non-persisted projection — never a new saved prediction.
import type { Contributor } from "./explanation";

export interface SimulatableFeature {
  feature_name: string;
  label: string;
  value_type: "numeric" | "categorical";
  unit: string | null;
  plausible_min: number | null;
  plausible_max: number | null;
  allowed_values: string[] | null;
  current_value: number | string | null;
}

export interface SimulationOptionsResponse {
  condition_type: string;
  supported: boolean;
  baseline_probability: number | null;
  features: SimulatableFeature[];
}

export interface SimulationResponse {
  predicted_class: string;
  probability: number;
  baseline_probability: number;
  probability_delta: number;
  confidence_label: string;
  uncertainty_state: string;
  risk_level: string;
  requires_professional_review: boolean;
  base_value: number | null;
  top_positive_contributors: Contributor[];
  top_negative_contributors: Contributor[];
}
