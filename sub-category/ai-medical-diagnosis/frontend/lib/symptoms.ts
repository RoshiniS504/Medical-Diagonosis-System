"use client";

import { apiFetch } from "@/lib/api";
import { authHeaders } from "@/lib/auth";
import type { SymptomSubmissionResponse, TestRecommendation } from "@/types/symptom";

export async function submitSymptoms(
  visitId: string,
  rawText: string,
  source: "text" | "voice",
): Promise<SymptomSubmissionResponse> {
  return apiFetch<SymptomSubmissionResponse>("/api/v1/symptoms", {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ visit_id: visitId, raw_text: rawText, source }),
  });
}

export async function getTestRecommendations(visitId: string): Promise<TestRecommendation[]> {
  return apiFetch<TestRecommendation[]>(
    `/api/v1/tests/recommendations?visit_id=${encodeURIComponent(visitId)}`,
    { headers: authHeaders() },
  );
}
