// Mirrors backend/app/schemas/doctor.py (master prompt §32-34).
// `specialty` is the specialty's stable slug (e.g. "cardiology"), not a
// display name — matches the `?specialty=` directory filter directly.

export interface DoctorOut {
  id: string;
  full_name: string;
  specialty: string;
  hospital_affiliation: string | null;
  professional_bio: string | null;
  years_experience: number | null;
  // Null is a real, legitimate value — no open slot was found — never a
  // fabricated one (§54-55).
  next_available_slot_at: string | null;
}

export interface AppointmentSlotOut {
  id: string;
  start_time: string;
  end_time: string;
}

export interface SuggestedSpecialtyOut {
  specialty: string;
  slug: string;
}
