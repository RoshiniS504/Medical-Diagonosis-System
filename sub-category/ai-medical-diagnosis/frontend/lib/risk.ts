"use client";

import { apiFetch } from "@/lib/api";
import { authHeaders } from "@/lib/auth";
import type { RiskAssessmentResponse } from "@/types/risk";

export async function getRiskAssessment(predictionId: string): Promise<RiskAssessmentResponse> {
  return apiFetch<RiskAssessmentResponse>(`/api/v1/risk/${predictionId}`, {
    headers: authHeaders(),
  });
}
