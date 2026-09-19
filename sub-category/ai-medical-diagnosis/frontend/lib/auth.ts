"use client";

import { apiFetch } from "@/lib/api";
import { CURRENT_CONSENT_NOTICE_VERSION } from "@/lib/consent";
import type { PatientProfile, TokenResponse, UserRole } from "@/types/auth";

const TOKEN_STORAGE_KEY = "medapp.access_token";
// Purely a UX convenience (which dashboard to render/link to after login or
// on reload) — never trusted as an authorization decision. Every protected
// backend route re-derives the real role from the database on each request
// regardless of what this says.
const ROLE_STORAGE_KEY = "medapp.role";

/**
 * Token storage trade-off (see docs/12-security.md): the JWT access token
 * is kept in localStorage rather than an httpOnly cookie, so the stateless
 * JWT flow the master prompt specifies (§10) works without cross-origin
 * cookie configuration between the frontend and API origins. This is
 * readable by any script on the page (an XSS risk) — acceptable for this
 * academic demo; a production deployment should move to httpOnly cookies
 * with refresh-token rotation instead.
 */
export function storeToken(token: string): void {
  window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
}

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function clearToken(): void {
  window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  window.localStorage.removeItem(ROLE_STORAGE_KEY);
}

function storeRole(role: UserRole): void {
  window.localStorage.setItem(ROLE_STORAGE_KEY, role);
}

/** UX convenience only — see ROLE_STORAGE_KEY comment above. */
export function getStoredRole(): UserRole | null {
  if (typeof window === "undefined") return null;
  const value = window.localStorage.getItem(ROLE_STORAGE_KEY);
  return value === "patient" || value === "doctor" ? value : null;
}

export function authHeaders(): Record<string, string> {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export interface RegisterInput {
  email: string;
  password: string;
  full_name: string;
}

export async function register(input: RegisterInput): Promise<PatientProfile> {
  return apiFetch<PatientProfile>("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify({
      ...input,
      consent: { notice_version: CURRENT_CONSENT_NOTICE_VERSION, acknowledged: true },
    }),
  });
}

export async function login(email: string, password: string): Promise<TokenResponse> {
  const response = await apiFetch<TokenResponse>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  storeToken(response.access_token);
  storeRole(response.role);
  return response;
}

/**
 * Reads the standard JWT `exp` claim (seconds since epoch) directly out of
 * the token's own payload segment, rather than separately tracking
 * `expires_in` from the login/renew response — this way the expiry this
 * module reports can never drift from what the token itself actually
 * says, including across a page reload where only the token string
 * survives in storage. Returns null for a missing/malformed token rather
 * than throwing, since this is read opportunistically by a background
 * timer, not a validation gate — the backend remains the authority on
 * whether a token is actually still valid.
 */
export function getTokenExpiryMs(): number | null {
  const token = getToken();
  if (!token) return null;
  const segments = token.split(".");
  if (segments.length !== 3) return null;
  try {
    const payloadJson = atob(segments[1].replace(/-/g, "+").replace(/_/g, "/"));
    const payload = JSON.parse(payloadJson) as { exp?: number };
    return typeof payload.exp === "number" ? payload.exp * 1000 : null;
  } catch {
    return null;
  }
}

/** Silent session renewal (R2-04) — see docs/12-security.md for the
 * documented tradeoff (unlimited renewal has no absolute session-age cap).
 * Requires the *current* token to still be valid; the backend returns 401
 * otherwise, which the caller should treat as "renewal failed, redirect to
 * login" rather than retry. */
export async function renewSession(): Promise<void> {
  const response = await apiFetch<TokenResponse>("/api/v1/auth/renew", {
    method: "POST",
    headers: authHeaders(),
  });
  storeToken(response.access_token);
  storeRole(response.role);
}

export async function fetchMyProfile(): Promise<PatientProfile> {
  return apiFetch<PatientProfile>("/api/v1/patients/me", {
    headers: authHeaders(),
  });
}

export function logout(): void {
  clearToken();
}
