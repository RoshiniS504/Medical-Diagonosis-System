"use client";

import { apiFetch } from "@/lib/api";
import { authHeaders } from "@/lib/auth";
import type { GlobalExplanationResponse, LocalExplanationResponse } from "@/types/explanation";

export async function getLocalExplanation(predictionId: string): Promise<LocalExplanationResponse> {
  return apiFetch<LocalExplanationResponse>(`/api/v1/explanations/${predictionId}`, {
    headers: authHeaders(),
  });
}

export async function getGlobalExplanation(conditionType: string): Promise<GlobalExplanationResponse> {
  return apiFetch<GlobalExplanationResponse>(
    `/api/v1/explanations/global?condition_type=${encodeURIComponent(conditionType)}`,
    { headers: authHeaders() },
  );
}
