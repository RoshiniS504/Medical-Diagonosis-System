"use client";

import React from "react";
import Link from "next/link";
import { Check, Lock } from "lucide-react";
import type { ConditionType } from "@/types/symptom";

export type AssessmentStepId =
  | "symptoms"
  | "tests"
  | "data"
  | "prediction"
  | "explanation"
  | "risk"
  | "conversation"
  | "report";

interface AssessmentStepperProps {
  currentStep: AssessmentStepId;
  visitId?: string | null;
  conditionType?: ConditionType;
  predictionId?: string | null;
}

export function AssessmentStepper({
  currentStep,
  visitId,
  conditionType,
  predictionId,
}: AssessmentStepperProps) {
  const isParkinsons = conditionType === "parkinsons";

  const steps: {
    id: AssessmentStepId;
    title: string;
    getHref: () => string | null;
    isPlanned?: boolean;
  }[] = [
    {
      id: "symptoms",
      title: "1. Symptoms",
      getHref: () => (visitId ? `/symptoms?visit_id=${visitId}` : null),
    },
    {
      id: "tests",
      title: "2. Tests",
      getHref: () => (visitId ? `/tests?visit_id=${visitId}` : null),
    },
    {
      id: "data",
      title: isParkinsons ? "3. Voice Input" : "3. Laboratory Data",
      getHref: () =>
        visitId ? (isParkinsons ? `/voice?visit_id=${visitId}` : `/laboratory?visit_id=${visitId}`) : null,
    },
    {
      id: "prediction",
      title: "4. ML Prediction",
      getHref: () => (visitId ? `/prediction?visit_id=${visitId}` : null),
    },
    {
      id: "explanation",
      title: "5. SHAP XAI",
      getHref: () =>
        predictionId && visitId
          ? `/explanation?prediction_id=${predictionId}&visit_id=${visitId}`
          : null,
    },
    {
      id: "risk",
      title: "6. Risk Assessment",
      getHref: () => (predictionId ? `/risk?prediction_id=${predictionId}` : null),
    },
    {
      id: "conversation",
      title: "7. Follow-up",
      getHref: () => (visitId ? `/conversation?visit_id=${visitId}` : null),
    },
    {
      id: "report",
      title: "8. Report",
      getHref: () => (visitId ? `/reports?visit_id=${visitId}` : null),
    },
  ];

  const stepOrder: AssessmentStepId[] = [
    "symptoms",
    "tests",
    "data",
    "prediction",
    "explanation",
    "risk",
    "conversation",
    "report",
  ];
  const currentIndex = stepOrder.indexOf(currentStep);

  return (
    <nav aria-label="Assessment Progress" className="w-full my-4">
      <ol className="flex items-center justify-between w-full p-3 rounded-[var(--radius)] border border-[hsl(var(--border))] bg-white dark:bg-slate-900/60 overflow-x-auto text-xs sm:text-sm">
        {steps.map((step, idx) => {
          const isCompleted = idx < currentIndex;
          const isCurrent = idx === currentIndex;
          const href = step.getHref();

          return (
            <li key={step.id} className="flex items-center space-x-2 shrink-0">
              {idx > 0 && <span className="h-px w-4 sm:w-8 bg-[hsl(var(--border))]" />}
              <div className="flex items-center space-x-2">
                <span
                  className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold transition-colors ${
                    isCompleted
                      ? "bg-[hsl(var(--risk-low))] text-white"
                      : isCurrent
                      ? "bg-[hsl(var(--primary))] text-white ring-4 ring-[hsl(var(--primary))]/20"
                      : "bg-slate-100 dark:bg-slate-800 text-[hsl(var(--muted))]"
                  }`}
                >
                  {isCompleted ? <Check className="h-3.5 w-3.5" /> : idx + 1}
                </span>

                {href && !isCurrent ? (
                  <Link
                    href={href}
                    className={`font-medium transition-colors hover:text-[hsl(var(--primary))] ${
                      isCompleted ? "text-[hsl(var(--foreground))]" : "text-[hsl(var(--muted))]"
                    }`}
                  >
                    {step.title}
                  </Link>
                ) : (
                  <span
                    className={`font-medium ${
                      isCurrent
                        ? "text-[hsl(var(--primary))] font-bold"
                        : isCompleted
                        ? "text-[hsl(var(--foreground))]"
                        : "text-[hsl(var(--muted))]"
                    }`}
                  >
                    {step.title}
                  </span>
                )}
              </div>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
