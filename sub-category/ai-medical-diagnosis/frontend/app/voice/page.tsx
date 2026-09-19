"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { Mic, Square, Upload, Play, CheckCircle2, AlertTriangle, ArrowRight, Info, ChevronDown, ChevronUp } from "lucide-react";

import { useAudioRecorder } from "@/hooks/useAudioRecorder";
import { ApiError } from "@/lib/api";
import { getVoiceSamples, uploadVoiceSample } from "@/lib/voiceSamples";
import type { VoiceSamplesResponse } from "@/types/voiceSample";

import { AssessmentStepper } from "@/components/medical/AssessmentStepper";
import { MedicalDisclaimer } from "@/components/medical/MedicalDisclaimer";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card";

function VoicePageInner() {
  const searchParams = useSearchParams();
  const visitId = searchParams.get("visit_id");

  const { isSupported, isRecording, start, stop } = useAudioRecorder();
  const [recordedBlob, setRecordedBlob] = useState<Blob | null>(null);
  const [recordedUrl, setRecordedUrl] = useState<string | null>(null);
  const [response, setResponse] = useState<VoiceSamplesResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [showTechDetails, setShowTechDetails] = useState(false);

  useEffect(() => {
    if (!visitId) return;
    getVoiceSamples(visitId)
      .then(setResponse)
      .catch(() => {
        /* no samples submitted yet */
      });
  }, [visitId]);

  useEffect(() => {
    return () => {
      if (recordedUrl) URL.revokeObjectURL(recordedUrl);
    };
  }, [recordedUrl]);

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

  async function handleRecordClick() {
    if (isRecording) {
      const blob = await stop();
      if (blob) {
        setRecordedBlob(blob);
        setRecordedUrl(URL.createObjectURL(blob));
      }
      return;
    }
    setError(null);
    setRecordedBlob(null);
    if (recordedUrl) URL.revokeObjectURL(recordedUrl);
    setRecordedUrl(null);
    try {
      await start();
    } catch {
      setError("Could not access the microphone. Please check your browser microphone permission settings.");
    }
  }

  async function handleUpload() {
    if (!recordedBlob) return;
    setError(null);
    setIsUploading(true);
    try {
      const result = await uploadVoiceSample(visitId as string, recordedBlob);
      setResponse(result);
      setRecordedBlob(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not upload the recording. Please try again.");
    } finally {
      setIsUploading(false);
    }
  }

  const latestSample = response?.samples[response.samples.length - 1] ?? null;

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Workflow Stepper */}
      <AssessmentStepper currentStep="data" visitId={visitId} conditionType="parkinsons" />

      {/* Header */}
      <div className="space-y-1 border-b border-[hsl(var(--border))] pb-4">
        <h1 className="text-2xl font-bold text-[hsl(var(--foreground))]">Parkinson&apos;s Voice Assessment</h1>
        <p className="text-sm text-[hsl(var(--muted))] leading-relaxed">
          Record a sustained phonation (say &quot;aaaah&quot; steadily for 3–5 seconds).
          Acoustic features such as Jitter, Shimmer, HNR, and DFA are extracted via Praat/Parselmouth and nolds libraries.
        </p>
      </div>

      {!isSupported && (
        <Alert variant="danger" title="Microphone Access Unsupported">
          Voice recording requires browser MediaRecorder API support. Manual audio upload or supported modern browser is recommended.
        </Alert>
      )}

      {/* Acoustic Feature Limitation Disclaimer Card */}
      <Card className="border-sky-200 dark:border-sky-900/50 bg-sky-50/40 dark:bg-sky-950/30">
        <CardContent className="p-4 flex items-start gap-3">
          <Info className="h-5 w-5 text-sky-600 dark:text-sky-400 shrink-0 mt-0.5" />
          <div className="space-y-1 text-xs sm:text-sm text-sky-900 dark:text-sky-200">
            <p className="font-semibold">Academic Transparency Notice: Feature Extraction Scope</p>
            <p className="leading-relaxed opacity-90">
              Our acoustic pipeline computes <strong>18 of 22 real library-backed features</strong> (Jitter %, Shimmer dB, HNR, DFA, RPDE).
              4 specific features are explicitly un-implemented as no established open-source Python equivalents exist.
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Recording Control Interface */}
      <Card className="text-center p-6 space-y-6">
        <div className="flex flex-col items-center space-y-4">
          <div
            className={`h-24 w-24 rounded-full flex items-center justify-center transition-all ${
              isRecording
                ? "bg-rose-500 text-white animate-pulse ring-8 ring-rose-200 dark:ring-rose-900/40"
                : "bg-[hsl(var(--primary))] text-white hover:opacity-90 shadow-lg"
            }`}
          >
            <button
              type="button"
              onClick={handleRecordClick}
              disabled={!isSupported}
              className="h-full w-full flex items-center justify-center"
              aria-label={isRecording ? "Stop Voice Recording" : "Start Voice Recording"}
            >
              {isRecording ? <Square className="h-10 w-10 fill-current" /> : <Mic className="h-10 w-10" />}
            </button>
          </div>

          <div>
            <p className="font-bold text-base text-[hsl(var(--foreground))]">
              {isRecording ? "Recording Voice Sample..." : "Tap Microphone to Start"}
            </p>
            <p className="text-xs text-[hsl(var(--muted))] mt-1">
              Hold a continuous steady &quot;aaaaah&quot; vowel sound.
            </p>
          </div>
        </div>

        {recordedUrl && (
          <div className="space-y-4 pt-4 border-t border-[hsl(var(--border))] max-w-md mx-auto">
            <audio controls src={recordedUrl} className="w-full" />
            <div className="flex justify-center gap-3">
              <Button
                variant="primary"
                onClick={handleUpload}
                isLoading={isUploading}
                leftIcon={<Upload className="h-4 w-4" />}
              >
                Analyze Recording Features
              </Button>
            </div>
          </div>
        )}
      </Card>

      {error && <Alert variant="danger" title="Voice Error">{error}</Alert>}

      {/* Latest Uploaded Sample Status */}
      {latestSample && (
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="text-base flex items-center gap-2">
                <CheckCircle2 className="h-5 w-5 text-emerald-600 dark:text-emerald-400" />
                <span>Audio Validation Status</span>
              </CardTitle>
              <Badge variant={latestSample.validation_status === "valid" ? "success" : "danger"}>
                {latestSample.validation_status}
              </Badge>
            </div>
          </CardHeader>
          <CardContent className="space-y-3">
            <p className="text-xs text-[hsl(var(--muted))] leading-relaxed">
              Audio transcoded via ffmpeg binary into 16kHz mono WAV format. 18 acoustic measures computed.
            </p>

            <button
              type="button"
              onClick={() => setShowTechDetails(!showTechDetails)}
              className="flex items-center gap-1 text-xs font-semibold text-[hsl(var(--primary))]"
            >
              <span>Acoustic Technical Details</span>
              {showTechDetails ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
            </button>

            {showTechDetails && (
              <div className="p-3 rounded bg-slate-50 dark:bg-slate-900 border text-xs font-mono space-y-1">
                <p>Sample ID: {latestSample.id}</p>
                <p>Validation: {latestSample.validation_status}</p>
                <p>Missing/Unavailable Features: {latestSample.missing_features.join(", ") || "None (18/22 computed)"}</p>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {response?.has_valid_sample && (
        <div className="flex justify-end pt-4">
          <Link href={`/prediction?visit_id=${visitId}`}>
            <Button variant="primary" size="lg" rightIcon={<ArrowRight className="h-5 w-5" />}>
              Generate Parkinson&apos;s Prediction
            </Button>
          </Link>
        </div>
      )}

      <MedicalDisclaimer contextText="Voice-acoustic analysis is an academic decision-support demonstration feature and is not a substitute for professional neurological evaluation." />
    </div>
  );
}

export default function VoicePage() {
  return (
    <Suspense fallback={<div className="p-8 text-[hsl(var(--muted))]">Loading voice assessment workspace…</div>}>
      <VoicePageInner />
    </Suspense>
  );
}
