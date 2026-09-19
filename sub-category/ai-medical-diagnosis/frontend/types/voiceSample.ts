export interface VoiceSampleOut {
  id: string;
  validation_status: "valid" | "invalid";
  extracted_features: Record<string, number | null>;
  missing_features: string[];
  created_at: string;
}

export interface VoiceSamplesResponse {
  samples: VoiceSampleOut[];
  has_valid_sample: boolean;
}
