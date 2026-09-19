// Mirrors backend/app/schemas/test_catalog.py (master prompt §9, §22).
import type { ConditionType } from "@/types/symptom";

export interface TestCatalogEntryOut {
  test_name: string;
  condition_type: ConditionType;
  value_type: "numeric" | "categorical" | null;
  unit: string | null;
  reference_range: string | null;
  ai_interpretation_available: boolean;
}

export interface TestCatalogMatchOut {
  test_name: string;
  // Empty means the test isn't recognized by any supported condition — a
  // legitimate, storable result requiring professional review rather than
  // an ML prediction (§11, §19), never a condition guessed client-side.
  condition_types: ConditionType[];
}
