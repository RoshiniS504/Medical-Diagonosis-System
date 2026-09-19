/**
 * Shared across /prediction and /visits (list filter + comparison view) —
 * extracted in Phase 19 rather than duplicated a second time, per §86 (DRY).
 * Mirrors backend/app/services/prediction_service.py::_CONDITION_LABELS.
 */
export const PREDICTION_LABELS: Record<string, string> = {
  heart_disease_present: "Heart Disease Indicators Present",
  no_heart_disease: "No Heart Disease Indicators Detected",
  diabetes_present: "Diabetes Indicators Present",
  no_diabetes: "No Diabetes Indicators Detected",
  parkinsons_present: "Parkinson's Voice Indicators Present",
  no_parkinsons: "No Parkinson's Voice Indicators Detected",
};

export function predictionLabel(prediction: string): string {
  return PREDICTION_LABELS[prediction] ?? prediction;
}

export const CONFIDENCE_LABEL_TEXT: Record<string, string> = {
  HIGH: "High Confidence",
  MODERATE: "Moderate Confidence",
  LOW: "Low Confidence",
  INSUFFICIENT_INFORMATION: "Insufficient Information",
};

export const RISK_LEVEL_TEXT: Record<string, string> = {
  LOW: "Low Risk",
  MODERATE: "Moderate Risk",
  HIGH: "High Risk",
  UNCERTAIN: "Uncertain Risk",
};
