"use client";

import { apiFetch } from "@/lib/api";
import { authHeaders } from "@/lib/auth";
import type { AppointmentOut, BookAppointmentInput } from "@/types/appointment";

export async function bookAppointment(input: BookAppointmentInput): Promise<AppointmentOut> {
  return apiFetch<AppointmentOut>("/api/v1/appointments", {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(input),
  });
}

export async function listAppointments(): Promise<AppointmentOut[]> {
  return apiFetch<AppointmentOut[]>("/api/v1/appointments", {
    headers: authHeaders(),
  });
}

export async function getAppointment(appointmentId: string): Promise<AppointmentOut> {
  return apiFetch<AppointmentOut>(`/api/v1/appointments/${appointmentId}`, {
    headers: authHeaders(),
  });
}

export async function cancelAppointment(appointmentId: string): Promise<AppointmentOut> {
  return apiFetch<AppointmentOut>(`/api/v1/appointments/${appointmentId}/cancel`, {
    method: "POST",
    headers: authHeaders(),
  });
}
