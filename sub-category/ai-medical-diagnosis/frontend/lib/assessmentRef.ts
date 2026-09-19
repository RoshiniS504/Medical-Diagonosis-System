/**
 * Helper to generate human-readable assessment reference IDs (e.g. ASMT-2026-00482).
 * Prompt §11: Use consistently across assessment, report, doctor review, appointment, history.
 */
export function getAssessmentRefId(visitId: string): string {
  if (!visitId) return "ASMT-2026-00000";
  // Convert UUID to deterministic 5-digit number
  let hash = 0;
  for (let i = 0; i < visitId.length; i++) {
    hash = (hash << 5) - hash + visitId.charCodeAt(i);
    hash |= 0;
  }
  const numericCode = Math.abs(hash % 90000) + 10000;
  return `ASMT-2026-${numericCode}`;
}
