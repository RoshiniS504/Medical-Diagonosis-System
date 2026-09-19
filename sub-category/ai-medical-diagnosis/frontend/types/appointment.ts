// Mirrors backend/app/schemas/appointment.py (master prompt §35-37).
// Booking is keyed by `scheduled_at` (a slot's start time), not a raw slot
// id — the backend resolves it back to a real bookable slot row and
// consumes it atomically, so double-booking is still prevented server-side.

export type AppointmentStatus = "pending" | "scheduled" | "cancelled" | "completed" | "expired";

export interface BookAppointmentInput {
  doctor_id: string;
  scheduled_at: string;
  visit_id?: string;
  notes?: string;
  // What the patient explicitly agreed to share with the doctor (§37) —
  // optional; omit until a consent-screen UI collects it.
  shared_data_categories?: string[];
}

export interface AppointmentOut {
  id: string;
  doctor_name: string;
  scheduled_at: string;
  patient_id: string;
  visit_id: string | null;
  status: AppointmentStatus;
  notes: string | null;
  shared_data_categories: string[];
  created_at: string;
}
