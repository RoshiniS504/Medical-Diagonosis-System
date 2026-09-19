"use client";

import { apiFetch, apiFetchBlob } from "@/lib/api";
import { authHeaders } from "@/lib/auth";
import type { ReportOut } from "@/types/report";

export async function generateReport(visitId: string): Promise<ReportOut> {
  return apiFetch<ReportOut>(`/api/v1/reports/${visitId}`, {
    method: "POST",
    headers: authHeaders(),
  });
}

/** Fetches the latest report's PDF bytes. Throws ApiError (404
 * NO_REPORT_YET) if none has been generated yet. */
export async function downloadReportBlob(visitId: string): Promise<Blob> {
  return apiFetchBlob(`/api/v1/reports/${visitId}`, {
    headers: authHeaders(),
  });
}

/** Triggers a real browser download of the report PDF — creates a
 * short-lived object URL and a synthetic click, matching the standard
 * pattern for downloading an authenticated binary response (a plain
 * `<a href>` can't attach the Bearer token a GET here requires). */
export function saveBlobAsFile(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}
