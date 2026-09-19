"use client";

import { apiFetch } from "@/lib/api";
import { authHeaders } from "@/lib/auth";
import type { VoiceSamplesResponse } from "@/types/voiceSample";

export async function uploadVoiceSample(visitId: string, audioBlob: Blob): Promise<VoiceSamplesResponse> {
  const formData = new FormData();
  formData.append("visit_id", visitId);
  formData.append("audio", audioBlob, "recording.webm");

  return apiFetch<VoiceSamplesResponse>("/api/v1/voice-samples", {
    method: "POST",
    headers: authHeaders(),
    body: formData,
  });
}

export async function getVoiceSamples(visitId: string): Promise<VoiceSamplesResponse> {
  return apiFetch<VoiceSamplesResponse>(`/api/v1/voice-samples?visit_id=${encodeURIComponent(visitId)}`, {
    headers: authHeaders(),
  });
}
