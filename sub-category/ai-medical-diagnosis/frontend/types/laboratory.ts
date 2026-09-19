export interface LaboratoryResultOut {
  id: string;
  test_name: string;
  value: string | null;
  unit: string | null;
  reference_range: string | null;
  validation_status: "valid" | "invalid" | "missing";
  created_at: string;
}

export interface LaboratoryResultsResponse {
  results: LaboratoryResultOut[];
  all_recommended_tests_valid: boolean;
}
