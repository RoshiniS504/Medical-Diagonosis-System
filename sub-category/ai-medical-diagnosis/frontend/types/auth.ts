export interface PatientProfile {
  id: string;
  email: string;
  full_name: string;
  date_of_birth: string | null;
  sex: string | null;
  created_at: string;
}

export type UserRole = "patient" | "doctor";

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  // Lets the frontend route to the right dashboard after one shared login
  // endpoint (master prompt §38) — never trusted back to the server on a
  // later request; every protected route re-derives role from the database.
  role: UserRole;
}
