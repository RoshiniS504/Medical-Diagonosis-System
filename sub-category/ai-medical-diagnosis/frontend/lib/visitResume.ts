import type { ConditionType } from "@/types/symptom";

/**
 * Maps a visit's real backend `status` (Phase: visit state machine,
 * backend/app/services/visit_state.py) to where "Continue Visit" should
 * actually take the patient — closing the gap flagged in the review-brief
 * audit (finding G-16): every visit list previously linked to
 * `/symptoms?visit_id=` unconditionally, regardless of how far the visit
 * had actually progressed.
 */
export function getResumeHref(
  visitId: string,
  status: string,
  conditionType: ConditionType,
): string | null {
  switch (status) {
    case "draft":
      return `/symptoms?visit_id=${visitId}`;
    case "data_collection":
      return conditionType === "parkinsons"
        ? `/voice?visit_id=${visitId}`
        : `/laboratory?visit_id=${visitId}`;
    case "ready_for_prediction":
    case "predicted":
      return `/prediction?visit_id=${visitId}`;
    case "cancelled":
      return null; // nothing to resume — the assessment was abandoned
    default:
      return `/symptoms?visit_id=${visitId}`;
  }
}

export const RESUME_LABEL: Record<string, string> = {
  draft: "Continue: Symptoms",
  data_collection: "Continue: Enter Data",
  ready_for_prediction: "Continue: Run Prediction",
  predicted: "View Result",
  cancelled: "Cancelled",
};
