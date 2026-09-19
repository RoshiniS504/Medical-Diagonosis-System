"use client";

import React from "react";
import Link from "next/link";
import {
  CheckCircle2,
  Clock,
  Activity,
  FileCheck,
  Brain,
  ShieldAlert,
  Stethoscope,
  Calendar,
  ChevronRight,
  ExternalLink
} from "lucide-react";

export interface TimelineStepItem {
  id: string;
  label: string;
  description: string;
  status: "completed" | "current" | "upcoming";
  timestamp?: string;
  href?: string;
  icon: React.ComponentType<{ className?: string }>;
}

interface AssessmentTimelineProps {
  visitId: string;
  steps?: TimelineStepItem[];
  className?: string;
}

export function AssessmentTimeline({ visitId, steps, className = "" }: AssessmentTimelineProps) {
  const defaultSteps: TimelineStepItem[] = [
    {
      id: "start",
      label: "Assessment Initiated",
      description: "Clinical visit created and target condition model selected.",
      status: "completed",
      icon: Clock,
      href: `/dashboard`,
    },
    {
      id: "symptoms",
      label: "Symptoms Collected",
      description: "Patient-reported symptoms captured and normalized via rule engine.",
      status: "completed",
      icon: Activity,
      href: `/symptoms?visit_id=${visitId}`,
    },
    {
      id: "laboratory",
      label: "Diagnostic Results Validated",
      description: "Laboratory test parameters validated against clinical sanity ranges.",
      status: "completed",
      icon: FileCheck,
      href: `/laboratory?visit_id=${visitId}`,
    },
    {
      id: "prediction",
      label: "AI Prediction & Calibrated Confidence",
      description: "Machine learning model inference executed with Platt-scaled confidence.",
      status: "completed",
      icon: Brain,
      href: `/prediction?visit_id=${visitId}`,
    },
    {
      id: "risk",
      label: "Safety Risk Assessment",
      description: "Safety-first rule engine matrix evaluated.",
      status: "completed",
      icon: ShieldAlert,
      href: `/risk?visit_id=${visitId}`,
    },
    {
      id: "appointment",
      label: "Specialist Appointment",
      description: "Consultation scheduled with licensed medical practitioner.",
      status: "upcoming",
      icon: Calendar,
      href: `/doctors`,
    },
  ];

  const activeSteps = steps || defaultSteps;

  return (
    <div className={`space-y-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 ${className}`}>
      <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
        <h3 className="text-base font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
          <Clock className="h-4 w-4 text-teal-600" />
          <span>Clinical Assessment Journey Timeline</span>
        </h3>
        <span className="text-xs text-slate-500 font-mono">Visit ID: {visitId.slice(0, 8)}</span>
      </div>

      <div className="relative pl-6 space-y-6 before:absolute before:left-2.5 before:top-2 before:bottom-2 before:w-0.5 before:bg-slate-200 dark:before:bg-slate-800">
        {activeSteps.map((step) => {
          const Icon = step.icon;
          const isCompleted = step.status === "completed";
          const isCurrent = step.status === "current";

          return (
            <div key={step.id} className="relative flex items-start justify-between gap-4 group">
              {/* Step Node Indicator */}
              <div
                className={`absolute -left-6 top-0.5 flex h-5 w-5 items-center justify-center rounded-full text-xs font-bold transition-all duration-150 ${
                  isCompleted
                    ? "bg-teal-600 text-white ring-4 ring-teal-50 dark:ring-teal-950"
                    : isCurrent
                    ? "bg-indigo-600 text-white ring-4 ring-indigo-50 dark:ring-indigo-950 animate-pulse"
                    : "bg-slate-200 dark:bg-slate-800 text-slate-400"
                }`}
              >
                {isCompleted ? <CheckCircle2 className="h-3.5 w-3.5" /> : null}
              </div>

              <div className="space-y-0.5 max-w-xl">
                <div className="flex items-center gap-2">
                  <h4 className={`text-sm font-bold ${isCompleted || isCurrent ? "text-slate-900 dark:text-slate-100" : "text-slate-400"}`}>
                    {step.label}
                  </h4>
                  {isCurrent && (
                    <span className="px-2 py-0.5 rounded-full bg-indigo-50 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300 text-[10px] font-bold">
                      Active Step
                    </span>
                  )}
                </div>
                <p className="text-xs text-slate-500 leading-relaxed">{step.description}</p>
              </div>

              {step.href && isCompleted && (
                <Link
                  href={step.href}
                  className="inline-flex items-center gap-1 text-xs font-semibold text-teal-700 dark:text-teal-400 hover:underline shrink-0 pt-0.5"
                >
                  <span>Open Step</span>
                  <ExternalLink className="h-3 w-3" />
                </Link>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
