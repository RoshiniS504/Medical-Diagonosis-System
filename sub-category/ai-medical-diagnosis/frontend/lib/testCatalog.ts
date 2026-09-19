"use client";

import { apiFetch } from "@/lib/api";
import { authHeaders } from "@/lib/auth";
import type { ConditionType } from "@/types/symptom";
import type { TestCatalogEntryOut, TestCatalogMatchOut } from "@/types/testCatalog";

/** Omit `conditionType` for the full cross-condition catalog — Path A's
 * "search for a test you already have" combobox (§9), before the patient
 * has declared which disease it's for. */
export async function getTestCatalog(conditionType?: ConditionType): Promise<TestCatalogEntryOut[]> {
  const query = conditionType ? `?condition_type=${conditionType}` : "";
  return apiFetch<TestCatalogEntryOut[]>(`/api/v1/tests/catalog${query}`, {
    headers: authHeaders(),
  });
}

export async function matchTestName(testName: string): Promise<TestCatalogMatchOut> {
  const params = new URLSearchParams({ test_name: testName });
  return apiFetch<TestCatalogMatchOut>(`/api/v1/tests/catalog/match?${params.toString()}`, {
    headers: authHeaders(),
  });
}
