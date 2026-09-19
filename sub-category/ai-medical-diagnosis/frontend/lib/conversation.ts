"use client";

import { apiFetch } from "@/lib/api";
import { authHeaders } from "@/lib/auth";
import type { ConversationResponse } from "@/types/conversation";

export async function sendConversationMessage(
  visitId: string,
  message: string,
): Promise<ConversationResponse> {
  return apiFetch<ConversationResponse>(`/api/v1/conversation/${visitId}/messages`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ message }),
  });
}

export async function getConversation(visitId: string): Promise<ConversationResponse> {
  return apiFetch<ConversationResponse>(`/api/v1/conversation/${visitId}/messages`, {
    headers: authHeaders(),
  });
}
