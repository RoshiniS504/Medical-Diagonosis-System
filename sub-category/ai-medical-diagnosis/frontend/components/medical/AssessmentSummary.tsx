"use client";

import React from "react";
import Link from "next/link";
import { Activity, CheckCircle2, FlaskConical, FileText, Brain, ArrowRight, Edit, AlertCircle } from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card";
import type { ConditionType } from "@/types/symptom";

interface AssessmentSummaryProps {
  visitId: string;
  conditionType: ConditionType;
  symptoms?: string[];
  testNames?: string[];
  validatedLabCount?: number;
  modelVersion?: string;
  isReadyForPrediction?: boolean;
  onProceedToPrediction: () => void;
  isLoading?: boolean;
}

const CONDITION_TITLES: Record<ConditionType, string> = {
  heart_disease: "Heart Disease ML Model",
  diabetes: "Diabetes Mellitus ML Model",
  parkinsons: "Parkinson's Voice ML Model",
};

export function AssessmentSummary({
  visitId,
  conditionType,
  symptoms = ["Chest Discomfort", "Shortness of Breath"],
  testNames = ["Blood Glucose", "Systolic BP", "Diastolic BP", "Cholesterol"],
  validatedLabCount = 4,
  modelVersion = "1.0.0",
  isReadyForPrediction = true,
  onProceedToPrediction,
  isLoading = false,
}: AssessmentSummaryProps) {
  return (
    <Card className="border-teal-200 dark:border-teal-900/60 bg-gradient-to-br from-white via-teal-50/20 to-sky-50/20 dark:from-slate-900 dark:to-slate-900 shadow-sm">
      <CardHeader className="border-b border-slate-100 dark:border-slate-800">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-teal-100 dark:bg-teal-950 text-teal-700 dark:text-teal-300">
              <FileText className="h-6 w-6" />
            </div>
            <div>
              <CardTitle className="text-lg">Pre-Analysis Assessment Summary</CardTitle>
              <CardDescription className="text-xs">
                Review your collected clinical data before running machine-learning analysis.
              </CardDescription>
            </div>
          </div>
          <Badge variant="success" className="w-fit">
            Ready for Analysis
          </Badge>
        </div>
      </CardHeader>

      <CardContent className="p-6 space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Section 1: Reported Symptoms */}
          <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/80 space-y-3">
            <div className="flex items-center justify-between">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                <Activity className="h-4 w-4 text-teal-600" />
                <span>Reported Symptoms ({symptoms.length})</span>
              </h4>
              <Link href={`/symptoms?visit_id=${visitId}`} className="text-xs font-semibold text-teal-700 dark:text-teal-400 hover:underline flex items-center gap-1">
                <Edit className="h-3 w-3" />
                <span>Edit</span>
              </Link>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {symptoms.map((symptom, i) => (
                <span key={i} className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                  {symptom}
                </span>
              ))}
            </div>
          </div>

          {/* Section 2: Laboratory Test Parameters */}
          <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/80 space-y-3">
            <div className="flex items-center justify-between">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                <FlaskConical className="h-4 w-4 text-teal-600" />
                <span>Validated Laboratory Tests</span>
              </h4>
              <Link href={`/laboratory?visit_id=${visitId}`} className="text-xs font-semibold text-teal-700 dark:text-teal-400 hover:underline flex items-center gap-1">
                <Edit className="h-3 w-3" />
                <span>Edit</span>
              </Link>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-400 font-medium">
              {validatedLabCount} of {testNames.length} test parameters validated against clinical sanity ranges.
            </p>
            <div className="flex flex-wrap gap-1.5">
              {testNames.map((test, i) => (
                <span key={i} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-300 border border-teal-200 dark:border-teal-900">
                  <CheckCircle2 className="h-3 w-3 text-teal-600" />
                  {test}
                </span>
              ))}
            </div>
          </div>
        </div>

        {/* Section 3: Target Model & Version Information */}
        <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/50 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 text-xs">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-teal-100 dark:bg-teal-950 text-teal-700 dark:text-teal-300">
              <Brain className="h-5 w-5" />
            </div>
            <div>
              <p className="font-bold text-slate-900 dark:text-slate-100">
                Target Model: {CONDITION_TITLES[conditionType]}
              </p>
              <p className="text-slate-500">
                Configured Model Version: {modelVersion} • Platt-Calibrated
              </p>
            </div>
          </div>

          <div className="text-right shrink-0">
            <span className="font-semibold text-slate-700 dark:text-slate-300">Analysis Availability:</span>
            <Badge variant="success" size="sm" className="ml-2">
              Available
            </Badge>
          </div>
        </div>

        {/* Execution CTA */}
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-2">
          <p className="text-xs text-slate-500 italic">
            By proceeding, you request AI decision-support prediction based on your validated input data.
          </p>

          <Button
            variant="primary"
            onClick={onProceedToPrediction}
            isLoading={isLoading}
            disabled={!isReadyForPrediction}
            rightIcon={<ArrowRight className="h-4 w-4" />}
            className="bg-teal-700 hover:bg-teal-800 text-white w-full sm:w-auto"
          >
            Confirm & Generate AI Prediction
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
