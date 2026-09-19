"use client";

import { apiFetch } from "@/lib/api";
import { authHeaders } from "@/lib/auth";
import type { ModelAuditSummary } from "@/types/modelAudit";

export async function getModelAuditSummary(): Promise<ModelAuditSummary> {
  return apiFetch<ModelAuditSummary>("/api/v1/doctor/model-audit", {
    headers: authHeaders(),
  });
}
