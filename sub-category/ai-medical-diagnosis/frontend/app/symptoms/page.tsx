"use client";

import Image from "next/image";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Mic, MicOff, Send, AlertTriangle, ArrowRight, CheckCircle2 } from "lucide-react";

import { useSpeechRecognition } from "@/hooks/useSpeechRecognition";
import { ApiError } from "@/lib/api";
import { submitSymptoms } from "@/lib/symptoms";
import type { SymptomSubmissionResponse } from "@/types/symptom";

import { AssessmentStepper } from "@/components/medical/AssessmentStepper";
import { MedicalDisclaimer } from "@/components/medical/MedicalDisclaimer";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card";

function SymptomsPageInner() {
  const searchParams = useSearchParams();
  const visitId = searchParams.get("visit_id");

  const [text, setText] = useState("");
  const [lastSource, setLastSource] = useState<"text" | "voice">("text");
  const [result, setResult] = useState<SymptomSubmissionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const { isSupported, isListening, start, stop } = useSpeechRecognition();

  if (!visitId) {
    return (
      <div className="space-y-4 max-w-2xl mx-auto py-12">
        <Alert variant="warning" title="No Active Assessment">
          No assessment in progress.{" "}
          <Link href="/dashboard" className="underline font-semibold">
            Return to dashboard
          </Link>{" "}
          to choose a condition and start a visit.
        </Alert>
      </div>
    );
  }

  async function handleSubmit() {
    if (!text.trim()) return;
    setError(null);
    setIsSubmitting(true);
    try {
      const response = await submitSymptoms(visitId as string, text, lastSource);
      setResult(response);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not process symptoms. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleVoiceClick() {
    if (isListening) {
      stop();
      return;
    }
    setLastSource("voice");
    start((transcript) => setText((prev) => (prev ? `${prev} ${transcript}` : transcript)));
  }

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Workflow Stepper */}
      <AssessmentStepper currentStep="symptoms" visitId={visitId} />

      {/* Header */}
      <div className="flex items-center gap-6 border-b border-[hsl(var(--border))] pb-4">
        <div className="space-y-1 flex-1">
          <h1 className="text-2xl font-bold text-[hsl(var(--foreground))]">Symptom Capture</h1>
          <p className="text-sm text-[hsl(var(--muted))] leading-relaxed">
            Describe patient-reported symptoms in plain clinical text or via microphone audio.
            Symptoms are processed against our deterministic rule engine to generate diagnostic test recommendations.
          </p>
        </div>
        <Image
          src="/images/symptom-illustration.png"
          alt=""
          width={165}
          height={205}
          className="hidden sm:block h-28 w-auto shrink-0 rounded-2xl"
        />
      </div>

      {/* Emergency Alert Banner */}
      {result?.emergency && (
        <Alert variant="danger" title="Possible Medical Emergency Detected">
          <p className="font-semibold text-rose-900 dark:text-rose-100 mt-1">{result.emergency.message}</p>
          <p className="mt-1 text-xs opacity-90">
            Rule engine identified emergency flags in the input. Immediate professional medical care is strongly recommended.
          </p>
        </Alert>
      )}

      {/* Form Input Card */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Symptom Description</CardTitle>
          <CardDescription>
            Always review speech-recognition text for accuracy before submitting.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <textarea
            value={text}
            onChange={(e) => {
              setLastSource("text");
              setText(e.target.value);
            }}
            rows={5}
            placeholder="e.g. Patient reports chest pain and shortness of breath for 3 days..."
            className="w-full rounded-[var(--radius)] border border-[hsl(var(--border))] bg-white dark:bg-slate-900 p-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--primary))]"
          />

          <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
            <Button
              variant={isListening ? "danger" : "outline"}
              onClick={handleVoiceClick}
              disabled={!isSupported}
              leftIcon={isListening ? <MicOff className="h-4 w-4 animate-pulse" /> : <Mic className="h-4 w-4" />}
            >
              {isListening ? "Stop Microphone" : "Use Voice Input"}
            </Button>

            <Button
              variant="primary"
              onClick={handleSubmit}
              isLoading={isSubmitting}
              disabled={!text.trim()}
              rightIcon={<Send className="h-4 w-4" />}
            >
              Submit Symptoms
            </Button>
          </div>

          {!isSupported && (
            <p className="text-xs text-[hsl(var(--muted))]">
              Web Speech API voice input is not supported by your browser — manual typing is fully enabled.
            </p>
          )}
        </CardContent>
      </Card>

      {error && <Alert variant="danger" title="Submission Error">{error}</Alert>}

      {/* Recognized Symptoms Summary */}
      {result && (
        <Card className="border-sky-200 dark:border-sky-900/50 bg-sky-50/30 dark:bg-sky-950/20">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="text-base flex items-center gap-2">
                <CheckCircle2 className="h-5 w-5 text-[hsl(var(--primary))]" />
                <span>Recognized Symptoms ({result.symptoms.length})</span>
              </CardTitle>
              <Badge variant="secondary">Rule Engine Normalized</Badge>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            {result.symptoms.length === 0 ? (
              <p className="text-sm text-[hsl(var(--muted))] italic">
                No matching symptoms from our configured clinical vocabulary were detected in the text.
              </p>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {result.symptoms.map((s, i) => (
                  <div
                    key={i}
                    className="p-3 rounded-[var(--radius)] border border-[hsl(var(--border))] bg-white dark:bg-slate-900 text-sm space-y-1"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-[hsl(var(--foreground))]">{s.name}</span>
                      <Badge variant="outline" size="sm">
                        {s.source}
                      </Badge>
                    </div>
                    {s.duration && <p className="text-xs text-[hsl(var(--muted))]">Duration: {s.duration}</p>}
                    {s.severity && <p className="text-xs text-[hsl(var(--muted))]">Severity: {s.severity}</p>}
                  </div>
                ))}
              </div>
            )}

            {result.test_recommendations.length > 0 && (
              <div className="pt-4 flex justify-end border-t border-[hsl(var(--border))]">
                <Link href={`/tests?visit_id=${visitId}`}>
                  <Button variant="primary" rightIcon={<ArrowRight className="h-4 w-4" />}>
                    View {result.test_recommendations.length} Recommended Diagnostic Test
                    {result.test_recommendations.length === 1 ? "" : "s"}
                  </Button>
                </Link>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      <MedicalDisclaimer />
    </div>
  );
}

export default function SymptomsPage() {
  return (
    <Suspense fallback={<div className="p-8 text-[hsl(var(--muted))]">Loading symptoms workspace…</div>}>
      <SymptomsPageInner />
    </Suspense>
  );
}
