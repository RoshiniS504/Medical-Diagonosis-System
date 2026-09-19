// Mirrors backend/app/schemas/conversation.py (Phase 18).
export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  // "llm" | "safety_template" | null (role="user") — see
  // backend/app/models/chat_message.py.
  content_source: "llm" | "safety_template" | null;
  created_at: string;
}

export interface ConversationResponse {
  session_id: string | null;
  visit_id: string;
  messages: ChatMessage[];
  emergency_warning: boolean;
}
