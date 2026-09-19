"use client";

import Link from "next/link";
import { useState } from "react";
import {
  Activity,
  Info,
  BarChart2,
  ShieldAlert,
  Stethoscope,
  ChevronDown,
  ChevronUp,
  CheckCircle2,
  HeartPulse,
  HelpCircle,
  ArrowRight
} from "lucide-react";

import { predictionLabel } from "@/lib/predictionLabels";
import type { PredictionResponse } from "@/types/prediction";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { StatusPill, getConfidencePillProps, getRiskPillProps } from "@/components/ui/StatusPill";

interface PredictionCardProps {
  prediction: PredictionResponse;
  visitId?: string;
  riskLevel?: "low" | "moderate" | "high" | "uncertain";
  requiresProfessionalReview?: boolean;
}

export function PredictionCard({
  prediction,
  visitId,
  riskLevel = "moderate",
  requiresProfessionalReview = true,
}: PredictionCardProps) {
  const [showTechnicalDetails, setShowTechnicalDetails] = useState(false);
  const [showWhatItMeans, setShowWhatItMeans] = useState(true);

  const confidenceLabel = prediction.confidence_label.toUpperCase();
  const riskLabel = riskLevel.toUpperCase();

  return (
    <div className="space-y-6">
      {/* SECTION 1: MAIN RESULT CARD */}
      <div className="rounded-[var(--radius-lg)] border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm overflow-hidden space-y-6">
        {/* Header */}
        <div className="p-6 border-b border-slate-100 dark:border-slate-800 bg-slate-50/80 dark:bg-slate-900/80 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-teal-100 dark:bg-teal-950 text-teal-700 dark:text-teal-300">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100">
                AI-assisted result
              </h3>
              <p className="text-xs text-slate-500">
                Decision Support Output
              </p>
            </div>
          </div>

          <Badge variant="outline" className="bg-white dark:bg-slate-900 font-mono text-xs">
            v{prediction.model_version}
          </Badge>
        </div>

        <div className="px-6 space-y-6">
          {/* Non-Diagnostic Disclaimer */}
          <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed italic border-l-2 border-teal-500 pl-3">
            This result is generated from the available data and configured model. It is not a medical diagnosis.
          </p>

          {/* Prediction Probability */}
          <div className="p-5 rounded-2xl bg-teal-50/60 dark:bg-teal-950/30 border border-teal-100 dark:border-teal-900/40 space-y-1">
            <p className="text-xs font-bold uppercase tracking-wider text-teal-700 dark:text-teal-400">
              Target Condition Prediction
            </p>
            <div className="flex items-baseline justify-between">
              <h2 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
                {predictionLabel(prediction.prediction)}
              </h2>
              <div className="text-right">
                <span className="text-3xl font-extrabold text-teal-700 dark:text-teal-400">
                  {(prediction.probability * 100).toFixed(0)}%
                </span>
                <p className="text-[11px] text-slate-500">Estimated Probability</p>
              </div>
            </div>
          </div>

          {/* Confidence & Risk Badges */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/50 space-y-1.5">
              <span className="text-xs font-semibold text-slate-500">Calibrated Confidence</span>
              <div className="flex items-center gap-2">
                <StatusPill size="sm" {...getConfidencePillProps(prediction.confidence_label)} />
                <span className="text-sm font-bold text-slate-900 dark:text-slate-100">
                  Confidence: {confidenceLabel}
                </span>
              </div>
            </div>

            <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/50 space-y-1.5">
              <span className="text-xs font-semibold text-slate-500">Risk Assessment</span>
              <div className="flex items-center gap-2">
                <StatusPill size="sm" {...getRiskPillProps(riskLevel)} />
                <span className="text-sm font-bold text-slate-900 dark:text-slate-100">
                  Risk: {riskLabel}
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* SECTION 2: "WHAT THIS MEANS" EXPANDABLE EXPLANATION */}
        <div className="px-6 border-t border-slate-100 dark:border-slate-800 pt-4">
          <button
            type="button"
            onClick={() => setShowWhatItMeans(!showWhatItMeans)}
            className="flex items-center justify-between w-full text-left py-2"
          >
            <span className="text-sm font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
              <HelpCircle className="h-4 w-4 text-teal-600" />
              <span>What this means (Plain-Language Explanation)</span>
            </span>
            {showWhatItMeans ? <ChevronUp className="h-4 w-4 text-slate-400" /> : <ChevronDown className="h-4 w-4 text-slate-400" />}
          </button>

          {showWhatItMeans && (
            <div className="mt-2 p-4 rounded-xl bg-slate-50 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 text-xs text-slate-600 dark:text-slate-400 space-y-2 leading-relaxed">
              <p>
                The model calculated an estimated probability of <strong>{(prediction.probability * 100).toFixed(0)}%</strong> for {predictionLabel(prediction.prediction)}.
              </p>
              <p>
                A <strong>{confidenceLabel}</strong> calibrated confidence score indicates that the algorithm&apos;s mathematical model has sufficient input data quality to estimate uncertainty reliably.
              </p>
            </div>
          )}
        </div>

        {/* SECTION 3: PROFESSIONAL REVIEW RECOMMENDATION */}
        {requiresProfessionalReview && (
          <div className="mx-6 p-4 rounded-xl border border-amber-200 bg-amber-50 dark:border-amber-900/60 dark:bg-amber-950/30 text-amber-900 dark:text-amber-200 flex items-start gap-3">
            <ShieldAlert className="h-5 w-5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
            <div className="space-y-1">
              <p className="text-sm font-bold">
                Professional review may be recommended.
              </p>
              <p className="text-xs text-amber-800 dark:text-amber-300 opacity-90 leading-relaxed">
                Speaking with a qualified healthcare professional is recommended based on the configured risk assessment rules.
              </p>
            </div>
          </div>
        )}

        {/* SECTION 4: CTAS AND SHAP NAVIGATION */}
        <div className="p-6 bg-slate-50/50 dark:bg-slate-900/50 border-t border-slate-100 dark:border-slate-800 flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap gap-3">
            {visitId && (
              <Link href={`/explanation?prediction_id=${prediction.id}&visit_id=${visitId}`}>
                <Button variant="primary" size="sm" leftIcon={<BarChart2 className="h-4 w-4" />} className="bg-teal-700 hover:bg-teal-800 text-white">
                  Why did the model produce this result? (SHAP)
                </Button>
              </Link>
            )}

            <Link href="/doctors">
              <Button variant="outline" size="sm" leftIcon={<Stethoscope className="h-4 w-4" />}>
                Find a Specialist
              </Button>
            </Link>
          </div>

          <button
            type="button"
            onClick={() => setShowTechnicalDetails(!showTechnicalDetails)}
            className="inline-flex items-center gap-1 text-xs font-semibold text-slate-500 hover:text-slate-800 dark:hover:text-slate-200 transition-colors"
          >
            <span>Technical Details</span>
            {showTechnicalDetails ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
          </button>
        </div>

        {/* Collapsible Technical Details (Below Main Hierarchy) */}
        {showTechnicalDetails && (
          <div className="p-6 border-t border-slate-800 bg-slate-950 text-slate-100 text-xs font-mono space-y-2">
            <div className="flex justify-between">
              <span className="text-slate-400">Model Version:</span>
              <span>{prediction.model_version}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Prediction UUID:</span>
              <span>{prediction.id}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Input Feature Completeness:</span>
              <span>{(prediction.feature_completeness * 100).toFixed(0)}%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Uncertainty State:</span>
              <span>{prediction.uncertainty_state}</span>
            </div>
          </div>
        )}
      </div>

      {/* SECTION 5: GENERAL HEALTH GUIDANCE CARD */}
      <div className="p-6 rounded-[var(--radius-lg)] border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-3">
        <h4 className="text-base font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
          <HeartPulse className="h-5 w-5 text-teal-600" />
          <span>General Health & Lifestyle Guidance</span>
        </h4>
        <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
          Maintain regular physical activity, eat a balanced low-sodium diet, monitor blood pressure and blood glucose values periodically, and schedule annual preventive checkups.
        </p>
      </div>
    </div>
  );
}
