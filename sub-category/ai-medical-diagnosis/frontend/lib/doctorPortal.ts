"use client";

import { apiFetch } from "@/lib/api";
import { authHeaders } from "@/lib/auth";
import type { AppointmentOut } from "@/types/appointment";
import type { ConsultationOut, ConsultationUpdateInput, TestRequestInput, TestRequestOut } from "@/types/consultation";
import type { DoctorOut } from "@/types/doctor";
import type { DoctorCaseSummaryOut } from "@/types/doctorCase";

/** Doctor-side API calls (master prompt §39-43) — distinct path prefix
 * (`/api/v1/doctor`, singular) from the patient-facing directory in
 * lib/doctors.ts (`/api/v1/doctors`, plural); every call here requires a
 * doctor-role session (get_current_doctor) on the backend. */

export async function getMyDoctorProfile(): Promise<DoctorOut> {
  return apiFetch<DoctorOut>("/api/v1/doctor/me", {
    headers: authHeaders(),
  });
}

export async function listMyAppointments(): Promise<AppointmentOut[]> {
  return apiFetch<AppointmentOut[]>("/api/v1/doctor/appointments", {
    headers: authHeaders(),
  });
}

export async function getCaseSummary(appointmentId: string): Promise<DoctorCaseSummaryOut> {
  return apiFetch<DoctorCaseSummaryOut>(`/api/v1/doctor/appointments/${appointmentId}/case`, {
    headers: authHeaders(),
  });
}

export async function updateConsultation(
  appointmentId: string,
  input: ConsultationUpdateInput,
): Promise<ConsultationOut> {
  return apiFetch<ConsultationOut>(`/api/v1/doctor/appointments/${appointmentId}/consultation`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(input),
  });
}

/** Master prompt §43: a doctor may request any medically appropriate test
 * — never limited to what the ML model or rule engine already recommended. */
export async function requestTest(appointmentId: string, input: TestRequestInput): Promise<TestRequestOut> {
  return apiFetch<TestRequestOut>(`/api/v1/doctor/appointments/${appointmentId}/test-requests`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(input),
  });
}
