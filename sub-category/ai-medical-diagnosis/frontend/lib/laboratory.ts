"use client";

import { apiFetch } from "@/lib/api";
import { authHeaders } from "@/lib/auth";
import type { LaboratoryResultsResponse } from "@/types/laboratory";

export interface LaboratoryResultInput {
  test_name: string;
  value: string | null;
  unit?: string | null;
}

export async function submitLaboratoryResults(
  visitId: string,
  results: LaboratoryResultInput[],
): Promise<LaboratoryResultsResponse> {
  return apiFetch<LaboratoryResultsResponse>("/api/v1/laboratory", {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ visit_id: visitId, results }),
  });
}

export async function getLaboratoryResults(visitId: string): Promise<LaboratoryResultsResponse> {
  return apiFetch<LaboratoryResultsResponse>(`/api/v1/laboratory?visit_id=${encodeURIComponent(visitId)}`, {
    headers: authHeaders(),
  });
}
