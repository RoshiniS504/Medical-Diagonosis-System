"use client";

import { apiFetch } from "@/lib/api";
import { authHeaders } from "@/lib/auth";
import type { AppointmentSlotOut, DoctorOut } from "@/types/doctor";

/** An empty array is a legitimate §54 "no suitable specialist is currently
 * available" state — render it as such, never retry expecting different
 * data to appear. */
export async function listDoctors(specialtySlug?: string): Promise<DoctorOut[]> {
  const query = specialtySlug ? `?specialty=${encodeURIComponent(specialtySlug)}` : "";
  return apiFetch<DoctorOut[]>(`/api/v1/doctors${query}`, {
    headers: authHeaders(),
  });
}

export async function getDoctor(doctorId: string): Promise<DoctorOut> {
  return apiFetch<DoctorOut>(`/api/v1/doctors/${doctorId}`, {
    headers: authHeaders(),
  });
}

/** An empty array is a legitimate §55 "no available appointment slots"
 * state for a real doctor — never fabricated to avoid showing it. */
export async function getDoctorAvailability(
  doctorId: string,
  range?: { dateFrom?: string; dateTo?: string },
): Promise<AppointmentSlotOut[]> {
  const params = new URLSearchParams();
  if (range?.dateFrom) params.set("date_from", range.dateFrom);
  if (range?.dateTo) params.set("date_to", range.dateTo);
  const query = params.toString();
  return apiFetch<AppointmentSlotOut[]>(`/api/v1/doctors/${doctorId}/availability${query ? `?${query}` : ""}`, {
    headers: authHeaders(),
  });
}
