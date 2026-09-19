"use client";

import { apiFetch } from "@/lib/api";
import { authHeaders } from "@/lib/auth";
import type { ConditionType, VisitOut } from "@/types/symptom";
import type { VisitComparisonResponse, VisitListFilters, VisitListResponse } from "@/types/visit";

export async function createVisit(conditionType: ConditionType): Promise<VisitOut> {
  return apiFetch<VisitOut>("/api/v1/visits", {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ condition_type: conditionType }),
  });
}

/** Path A ("I already have test results") lands on the voice recorder for
 * parkinsons and the lab-value form for everything else; Path B ("I don't
 * know what condition I may have") always starts from symptom capture
 * regardless of condition, since that's what determines the condition. */
export function getAssessmentEntryHref(
  conditionType: ConditionType,
  path: "A" | "B",
  visitId: string
): string {
  if (path === "B") return `/symptoms?visit_id=${visitId}`;
  return conditionType === "parkinsons" ? `/voice?visit_id=${visitId}` : `/laboratory?visit_id=${visitId}`;
}

export async function getVisit(visitId: string): Promise<VisitOut> {
  return apiFetch<VisitOut>(`/api/v1/visits/${visitId}`, {
    headers: authHeaders(),
  });
}

export async function listVisits(filters: VisitListFilters = {}): Promise<VisitListResponse> {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined && value !== null && value !== "") {
      params.set(key, String(value));
    }
  }
  const query = params.toString();
  return apiFetch<VisitListResponse>(`/api/v1/visits${query ? `?${query}` : ""}`, {
    headers: authHeaders(),
  });
}

export async function compareVisits(visitIdA: string, visitIdB: string): Promise<VisitComparisonResponse> {
  const params = new URLSearchParams({ a: visitIdA, b: visitIdB });
  return apiFetch<VisitComparisonResponse>(`/api/v1/visits/compare?${params.toString()}`, {
    headers: authHeaders(),
  });
}

/** Owner-initiated abandonment (visit_state.py) — 409 VISIT_ALREADY_PREDICTED
 * once a prediction exists; idempotent if already cancelled. */
export async function cancelVisit(visitId: string): Promise<VisitOut> {
  return apiFetch<VisitOut>(`/api/v1/visits/${visitId}/cancel`, {
    method: "POST",
    headers: authHeaders(),
  });
}
