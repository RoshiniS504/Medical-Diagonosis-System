"use client";

import { apiFetch } from "@/lib/api";
import { authHeaders } from "@/lib/auth";
import type { SimulationOptionsResponse, SimulationResponse } from "@/types/simulation";

export async function getSimulationOptions(predictionId: string): Promise<SimulationOptionsResponse> {
  return apiFetch<SimulationOptionsResponse>(`/api/v1/predictions/${predictionId}/simulate`, {
    headers: authHeaders(),
  });
}

export async function runSimulation(
  predictionId: string,
  overrides: Record<string, number | string>
): Promise<SimulationResponse> {
  return apiFetch<SimulationResponse>(`/api/v1/predictions/${predictionId}/simulate`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ overrides }),
  });
}
