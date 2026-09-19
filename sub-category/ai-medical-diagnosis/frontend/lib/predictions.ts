"use client";

import { apiFetch } from "@/lib/api";
import { authHeaders } from "@/lib/auth";
import type { PredictionResponse } from "@/types/prediction";

export async function createPrediction(visitId: string): Promise<PredictionResponse> {
  return apiFetch<PredictionResponse>("/api/v1/predictions", {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ visit_id: visitId }),
  });
}

export async function getPrediction(visitId: string): Promise<PredictionResponse> {
  return apiFetch<PredictionResponse>(`/api/v1/predictions/${visitId}`, {
    headers: authHeaders(),
  });
}
