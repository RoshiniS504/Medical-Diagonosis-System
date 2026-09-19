"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import Image from "next/image";
import { ArrowRight, UserCheck, MessageCircle, Stethoscope, BarChart2 } from "lucide-react";

import { ApiError } from "@/lib/api";
import { getRiskAssessment } from "@/lib/risk";

import { AssessmentStepper } from "@/components/medical/AssessmentStepper";
import { MedicalDisclaimer } from "@/components/medical/MedicalDisclaimer";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card";
import { getRiskPillProps, StatusPill } from "@/components/ui/StatusPill";
import type { RiskAssessmentResponse } from "@/types/risk";

function RiskPageInner() {
  const searchParams = useSearchParams();
  const predictionId = searchParams.get("prediction_id");
  const visitId = searchParams.get("visit_id");

  const [risk, setRisk] = useState<RiskAssessmentResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!predictionId) return;
    getRiskAssessment(predictionId)
      .then(setRisk)
      .catch((err) => {
        setError(err instanceof ApiError ? err.message : "Could not load this prediction's risk assessment.");
      });
  }, [predictionId]);

  if (!predictionId) {
    return (
      <div className="space-y-4 max-w-2xl mx-auto py-12">
        <Alert variant="warning" title="No Prediction Selected">
          No prediction selected.{" "}
          <Link href="/dashboard" className="underline font-semibold">
            Return to dashboard
          </Link>
        </Alert>
      </div>
    );
  }

  return (
    <div className="space-y-8 max-w-4xl mx-auto pb-12">
      {/* Workflow Stepper */}
      <AssessmentStepper currentStep="risk" visitId={visitId} predictionId={predictionId} />

      {/* Header */}
      <div className="flex items-center gap-6 border-b border-[hsl(var(--border))] pb-4">
        <div className="space-y-1 flex-1">
          <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">Safety-First Risk Engine Assessment</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
            Combines calibrated model probabilities, confidence uncertainty states, and emergency symptom flags to derive a safety-first risk classification.
          </p>
        </div>
        <Image
          src="/images/risk-assessment-infographic.jpg"
          alt=""
          width={240}
          height={160}
          className="hidden sm:block h-32 w-auto shrink-0 rounded-2xl object-cover shadow-sm"
        />
      </div>

      {error && <Alert variant="danger" title="Risk Engine Error">{error}</Alert>}

      {risk && (
        <div className="space-y-6">
          {/* Main Risk Output Card */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="text-lg">Classification Output</CardTitle>
                <StatusPill {...getRiskPillProps(risk.risk_level)} />
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="p-4 rounded-[var(--radius)] bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-2">
                <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">Classification Logic Reason:</p>
                <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">{risk.reason}</p>
              </div>
            </CardContent>
          </Card>

          {/* Human-in-the-loop Professional Review Recommendation */}
          {risk.requires_professional_review ? (
            <Card className="border-amber-300 dark:border-amber-900 bg-amber-50/50 dark:bg-amber-950/30">
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <UserCheck className="h-5 w-5 text-amber-600 dark:text-amber-400" />
                    <CardTitle className="text-base text-amber-900 dark:text-amber-100">
                      Professional Clinical Review Recommended
                    </CardTitle>
                  </div>
                  <Link href="/doctors">
                    <Button variant="primary" size="sm" className="bg-amber-700 hover:bg-amber-800 text-white gap-1.5">
                      <Stethoscope className="h-3.5 w-3.5" />
                      <span>Find a Specialist</span>
                    </Button>
                  </Link>
                </div>
                <CardDescription className="text-amber-800 dark:text-amber-300 text-xs mt-1">
                  This decision-support assessment flags the necessity of human evaluation by a qualified healthcare professional.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3 text-xs text-amber-900 dark:text-amber-200">
                <p className="font-semibold">Human-in-the-Loop Protocol Steps:</p>
                <ol className="space-y-1 font-mono text-[11px] list-decimal list-inside">
                  <li>AI Decision Support Prediction Generated</li>
                  <li>Safety-First Risk Engine Escalation Triggered</li>
                  <li>Formal Evaluation by Qualified Healthcare Clinician</li>
                  <li>Final Clinical Diagnosis & Treatment Plan (External to AI)</li>
                </ol>
              </CardContent>
            </Card>
          ) : (
            <Alert variant="info" title="Routine Clinical Follow-Up">
              This assessment output does not trigger immediate safety escalation rules. However, routine clinical consultation remains recommended for any health concern.
            </Alert>
          )}
        </div>
      )}

      {/* Navigation Toolbar */}
      <div className="flex flex-wrap justify-between items-center gap-4 pt-4 border-t border-slate-200 dark:border-slate-800">
        <Link href="/dashboard">
          <Button variant="outline">Return to Dashboard</Button>
        </Link>
        <div className="flex flex-wrap items-center gap-3">
          {predictionId && (
            <Link href={`/explanation?prediction_id=${predictionId}&visit_id=${visitId}`}>
              <Button variant="outline" leftIcon={<BarChart2 className="h-4 w-4" />}>
                View SHAP Explanation
              </Button>
            </Link>
          )}

          <Link href="/doctors">
            <Button variant="primary" leftIcon={<Stethoscope className="h-4 w-4" />} className="bg-teal-700 hover:bg-teal-800 text-white">
              Book Doctor Consultation
            </Button>
          </Link>
        </div>
      </div>

      <MedicalDisclaimer contextText="Derived from configured emergency rules and calibrated model confidence thresholds. It is not a substitute for professional medical diagnosis or clinical evaluation." />
    </div>
  );
}

export default function RiskPage() {
  return (
    <Suspense fallback={<div className="p-8 text-slate-500">Loading risk matrix workspace…</div>}>
      <RiskPageInner />
    </Suspense>
  );
}
