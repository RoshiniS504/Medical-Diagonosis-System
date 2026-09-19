"use client";

import { apiFetch } from "@/lib/api";
import { authHeaders } from "@/lib/auth";
import type { ConditionType } from "@/types/symptom";
import type { SuggestedSpecialtyOut } from "@/types/doctor";

/** Master prompt §32: a suggested specialty, never a definitive referral —
 * render as "Suggested specialist based on the assessment pathway." */
export async function getSuggestedSpecialty(conditionType: ConditionType): Promise<SuggestedSpecialtyOut> {
  return apiFetch<SuggestedSpecialtyOut>(`/api/v1/specialists/suggested?condition_type=${conditionType}`, {
    headers: authHeaders(),
  });
}
