"use client";

import Image from "next/image";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState, type KeyboardEvent } from "react";
import {
  AlertTriangle,
  ArrowRight,
  FileText,
  MessageSquare,
  Send,
  ShieldAlert,
  Sparkles,
  HelpCircle,
  Stethoscope
} from "lucide-react";

import { ApiError } from "@/lib/api";
import { getConversation, sendConversationMessage } from "@/lib/conversation";
import { getVisit } from "@/lib/visits";
import type { ChatMessage } from "@/types/conversation";
import type { ConditionType } from "@/types/symptom";

import { AssessmentStepper } from "@/components/medical/AssessmentStepper";
import { MedicalDisclaimer } from "@/components/medical/MedicalDisclaimer";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";

const QUICK_PROMPTS = [
  "What do my diagnostic results mean?",
  "What is the calibrated confidence of this model?",
  "Should I consult a specialist for these symptoms?",
  "What general health guidance is recommended?",
];

function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user";
  const isSafetyTemplate = message.content_source === "safety_template";

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[85%] sm:max-w-[75%] rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-sm ${
          isUser
            ? "bg-teal-700 text-white rounded-br-none"
            : isSafetyTemplate
            ? "border border-rose-200 bg-rose-50 dark:border-rose-900/60 dark:bg-rose-950/40 text-rose-900 dark:text-rose-200 rounded-bl-none"
            : "border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900 text-slate-800 dark:text-slate-200 rounded-bl-none"
        }`}
      >
        {isSafetyTemplate && (
          <div className="flex items-center gap-1.5 mb-1.5 text-xs font-bold uppercase tracking-wider text-rose-700 dark:text-rose-400">
            <ShieldAlert className="h-4 w-4" />
            Automated Clinical Safety Protocol
          </div>
        )}
        <p className="whitespace-pre-wrap">{message.content}</p>
      </div>
    </div>
  );
}

function ConversationPageInner() {
  const searchParams = useSearchParams();
  const visitId = searchParams.get("visit_id");

  const [conditionType, setConditionType] = useState<ConditionType>("heart_disease");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSending, setIsSending] = useState(false);
  const [isLoadingHistory, setIsLoadingHistory] = useState(true);
  const [lastReplyWasEmergency, setLastReplyWasEmergency] = useState(false);
  const scrollAnchorRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!visitId) return;
    getVisit(visitId)
      .then((v) => setConditionType(v.condition_type))
      .catch(() => {});
    getConversation(visitId)
      .then((response) => setMessages(response.messages))
      .catch(() => {
        /* no conversation started yet */
      })
      .finally(() => setIsLoadingHistory(false));
  }, [visitId]);

  useEffect(() => {
    scrollAnchorRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  if (!visitId) {
    return (
      <div className="space-y-4 max-w-2xl mx-auto py-12">
        <Alert variant="warning" title="No Active Assessment">
          No assessment selected.{" "}
          <Link href="/dashboard" className="underline font-semibold">
            Return to dashboard
          </Link>
        </Alert>
      </div>
    );
  }

  async function handleSendMessage(textToSend?: string) {
    const text = (textToSend || draft).trim();
    if (!text || isSending) return;

    setError(null);
    setIsSending(true);
    const optimisticUserMessage: ChatMessage = {
      role: "user",
      content: text,
      content_source: null,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUserMessage]);
    if (!textToSend) setDraft("");

    try {
      const response = await sendConversationMessage(visitId as string, text);
      setMessages(response.messages);
      setLastReplyWasEmergency(response.emergency_warning);
    } catch (err) {
      setMessages((prev) => prev.filter((m) => m !== optimisticUserMessage));
      if (err instanceof ApiError) {
        if (err.code === "CONVERSATION_NOT_CONFIGURED") {
          setError(
            "The conversational assistant is not configured in this environment (ANTHROPIC_API_KEY is unset)."
          );
        } else if (err.code === "CONVERSATION_UNAVAILABLE") {
          setError("The conversational assistant is temporarily unavailable. Please try again.");
        } else if (err.code === "RATE_LIMITED") {
          setError("Too many messages sent in a short time. Please wait a moment and try again.");
        } else {
          setError(err.message);
        }
      } else {
        setError("Could not send your message. Please try again.");
      }
    } finally {
      setIsSending(false);
    }
  }

  function handleKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  }

  return (
    <div className="space-y-8 max-w-4xl mx-auto pb-12">
      {/* Workflow Stepper */}
      <AssessmentStepper currentStep="conversation" visitId={visitId} conditionType={conditionType} />

      {/* Header */}
      <div className="flex items-center gap-6 border-b border-[hsl(var(--border))] pb-5">
        <div className="space-y-2 flex-1">
          <div className="flex items-center gap-2">
            <Badge variant="outline" className="bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
              Path B • Interactive Health Assistant
            </Badge>
          </div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
            Health Assessment Assistant
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
            Ask questions regarding your symptoms, diagnostic recommendations, AI predictions, and SHAP explanation. Grounded strictly in your visit data.
          </p>
        </div>
        <Image
          src="/images/symptom-check-infographic.jpg"
          alt=""
          width={240}
          height={160}
          className="hidden sm:block h-32 w-auto shrink-0 rounded-2xl object-cover shadow-sm"
        />
      </div>

      {lastReplyWasEmergency && (
        <Alert variant="danger" title="Possible Medical Emergency Triggered">
          Your last response matches a high-risk medical condition pattern. Please seek immediate professional healthcare or emergency services.
        </Alert>
      )}

      {error && <Alert variant="danger" title="Assistant Error">{error}</Alert>}

      <Card className="border-slate-200 dark:border-slate-800 shadow-sm">
        <CardHeader className="border-b border-slate-100 dark:border-slate-800/80 bg-slate-50/50 dark:bg-slate-900/50">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="p-2 rounded-xl bg-teal-100 dark:bg-teal-950 text-teal-700 dark:text-teal-300">
                <Sparkles className="h-5 w-5" />
              </div>
              <div>
                <CardTitle className="text-base">Diagnostic Support Assistant</CardTitle>
                <CardDescription className="text-xs">Contextually grounded in visit ID: {visitId.slice(0, 8)}</CardDescription>
              </div>
            </div>
            <Badge variant="outline" className="text-xs">AI Assistant</Badge>
          </div>
        </CardHeader>

        <CardContent className="p-6 space-y-6">
          {/* Chat Window */}
          <div className="min-h-[320px] max-h-[500px] overflow-y-auto space-y-4 p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950">
            {isLoadingHistory && (
              <p className="text-xs text-slate-500 text-center py-12">Initializing assistant session...</p>
            )}
            {!isLoadingHistory && messages.length === 0 && (
              <div className="text-center py-10 space-y-3">
                <div className="mx-auto h-12 w-12 rounded-full bg-teal-50 dark:bg-teal-950/60 flex items-center justify-center text-teal-600 dark:text-teal-400">
                  <MessageSquare className="h-6 w-6" />
                </div>
                <h4 className="text-sm font-bold text-slate-800 dark:text-slate-200">How can the assistant help you?</h4>
                <p className="text-xs text-slate-500 max-w-sm mx-auto">
                  Select a quick prompt below or type your question about your assessment results.
                </p>
              </div>
            )}
            {messages.map((message, index) => (
              <MessageBubble key={`${message.created_at}-${index}`} message={message} />
            ))}
            {isSending && (
              <div className="flex justify-start">
                <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900 px-4 py-3 text-xs text-slate-500 animate-pulse">
                  Analyzing visit context and generating response...
                </div>
              </div>
            )}
            <div ref={scrollAnchorRef} />
          </div>

          {/* Quick Choice Prompts */}
          <div className="space-y-2">
            <p className="text-xs font-semibold text-slate-500 flex items-center gap-1">
              <HelpCircle className="h-3.5 w-3.5 text-teal-600" />
              <span>Suggested Questions</span>
            </p>
            <div className="flex flex-wrap gap-2">
              {QUICK_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  disabled={isSending}
                  onClick={() => handleSendMessage(prompt)}
                  className="rounded-full border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/80 px-3.5 py-1.5 text-xs font-medium text-slate-700 dark:text-slate-300 hover:border-teal-400 hover:bg-teal-50 dark:hover:bg-teal-950/40 hover:text-teal-700 dark:hover:text-teal-300 transition-all duration-150 disabled:opacity-50"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>

          {/* Input Box */}
          <div className="space-y-3 pt-2">
            <div className="flex items-end gap-3">
              <textarea
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                onKeyDown={handleKeyDown}
                rows={2}
                maxLength={4000}
                placeholder="Ask about your symptoms or predictions..."
                disabled={isSending}
                className="flex-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-3.5 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 disabled:opacity-60"
              />
              <Button
                variant="primary"
                onClick={() => handleSendMessage()}
                isLoading={isSending}
                disabled={!draft.trim()}
                rightIcon={<Send className="h-4 w-4" />}
                className="bg-teal-700 hover:bg-teal-800 text-white h-12"
              >
                Send
              </Button>
            </div>
            <p className="text-[11px] text-slate-500 flex items-center gap-1.5">
              <AlertTriangle className="h-3.5 w-3.5 text-amber-500 shrink-0" />
              The AI assistant explains visit details — it does not provide definitive medical diagnoses or prescribe care.
            </p>
          </div>
        </CardContent>
      </Card>

      <div className="flex justify-between items-center pt-2">
        <Link href={`/doctors`}>
          <Button variant="outline" size="sm" leftIcon={<Stethoscope className="h-4 w-4" />}>
            Find a Specialist
          </Button>
        </Link>

        <Link href={`/reports?visit_id=${visitId}`}>
          <Button variant="primary" rightIcon={<ArrowRight className="h-4 w-4" />} leftIcon={<FileText className="h-4 w-4" />}>
            View Assessment Report
          </Button>
        </Link>
      </div>

      <MedicalDisclaimer contextText="This decision-support assistant provides contextual explanations of computed predictions and test parameters. It does not constitute a doctor-patient relationship." />
    </div>
  );
}

export default function ConversationPage() {
  return (
    <Suspense fallback={<div className="p-8 text-slate-500">Loading assistant workspace…</div>}>
      <ConversationPageInner />
    </Suspense>
  );
}
