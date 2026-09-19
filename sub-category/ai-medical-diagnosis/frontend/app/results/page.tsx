"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowLeft, FileCheck } from "lucide-react";

import { ApiError } from "@/lib/api";
import { getToken, logout } from "@/lib/auth";
import { createVisit, getAssessmentEntryHref } from "@/lib/visits";
import type { ConditionType } from "@/types/symptom";

import { DiseaseCard } from "@/components/dashboard/DiseaseCard";
import { Alert } from "@/components/ui/Alert";
import { Skeleton } from "@/components/ui/Skeleton";

export default function ExistingResultsPage() {
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [selectedCondition, setSelectedCondition] = useState<ConditionType>("heart_disease");
  const [isStarting, setIsStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    setReady(true);
  }, [router]);

  async function handleStart(condition: ConditionType) {
    setIsStarting(true);
    setError(null);
    try {
      const visit = await createVisit(condition);
      router.push(getAssessmentEntryHref(condition, "A", visit.id));
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        logout();
        router.replace("/login");
        return;
      }
      setError("Could not start a new assessment. Please try again.");
      setIsStarting(false);
    }
  }

  if (!ready) {
    return (
      <div className="space-y-6 max-w-6xl mx-auto">
        <Skeleton className="h-12 w-3/4 sm:w-1/2" />
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
          <Skeleton className="h-72 w-full" />
          <Skeleton className="h-72 w-full" />
          <Skeleton className="h-72 w-full" />
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8 max-w-6xl mx-auto pb-12">
      <div className="space-y-3">
        <Link
          href="/dashboard"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-teal-700 dark:hover:text-teal-400"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          <span>Back to Dashboard</span>
        </Link>

        <div className="flex items-center gap-3">
          <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-teal-50 dark:bg-teal-950/60 text-teal-700 dark:text-teal-400 shrink-0">
            <FileCheck className="h-6 w-6" />
          </div>
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-teal-600 dark:text-teal-400">
              Path A • Existing Diagnostic Data
            </span>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
              I Already Have Test Results
            </h1>
          </div>
        </div>
        <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed max-w-2xl">
          Choose which condition your test results relate to. The system will identify the correct model, validate
          that the required inputs are available, and let you upload or manually enter your lab values (or a voice
          recording, for Parkinson&apos;s) before generating a calibrated, explainable prediction.
        </p>
      </div>

      {error && <Alert variant="danger" title="Could Not Start Assessment">{error}</Alert>}

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
        <DiseaseCard
          condition="heart_disease"
          isSelected={selectedCondition === "heart_disease"}
          onSelect={setSelectedCondition}
          onStart={handleStart}
          isLoading={isStarting && selectedCondition === "heart_disease"}
        />
        <DiseaseCard
          condition="diabetes"
          isSelected={selectedCondition === "diabetes"}
          onSelect={setSelectedCondition}
          onStart={handleStart}
          isLoading={isStarting && selectedCondition === "diabetes"}
        />
        <DiseaseCard
          condition="parkinsons"
          isSelected={selectedCondition === "parkinsons"}
          onSelect={setSelectedCondition}
          onStart={handleStart}
          isLoading={isStarting && selectedCondition === "parkinsons"}
        />
      </div>

      <Alert variant="info" title="Have a different test?">
        Tests without a trained AI model (e.g. ECG, X-ray) can still be uploaded and stored for a doctor to review —
        pick the closest condition above to start a visit, then add other reports from the laboratory step.
      </Alert>
    </div>
  );
}
