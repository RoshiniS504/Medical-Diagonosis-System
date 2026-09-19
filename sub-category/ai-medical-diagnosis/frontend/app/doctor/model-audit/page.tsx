"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowLeft, Gauge, ShieldCheck, Stethoscope, Activity } from "lucide-react";

import { ApiError } from "@/lib/api";
import { getModelAuditSummary } from "@/lib/modelAudit";
import type { ModelAuditSummary } from "@/types/modelAudit";
import { CONFIDENCE_LABEL_TEXT } from "@/lib/predictionLabels";

import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { HeroPattern } from "@/components/ui/HeroPattern";
import { Skeleton } from "@/components/ui/Skeleton";

const CONDITION_LABELS: Record<string, string> = {
  heart_disease: "Heart Disease",
  diabetes: "Diabetes Mellitus",
  parkinsons: "Parkinson's (Voice)",
};

function AgreementBar({ agrees, disagrees, uncertain }: { agrees: number; disagrees: number; uncertain: number }) {
  const total = agrees + disagrees + uncertain;
  if (total === 0) return <div className="h-2 rounded-full bg-slate-100 dark:bg-slate-800" />;
  return (
    <div className="flex h-2 rounded-full overflow-hidden bg-slate-100 dark:bg-slate-800">
      <div className="bg-emerald-500" style={{ width: `${(agrees / total) * 100}%` }} />
      <div className="bg-rose-500" style={{ width: `${(disagrees / total) * 100}%` }} />
      <div className="bg-amber-400" style={{ width: `${(uncertain / total) * 100}%` }} />
    </div>
  );
}

export default function ModelAuditPage() {
  const [summary, setSummary] = useState<ModelAuditSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getModelAuditSummary()
      .then(setSummary)
      .catch((err) => {
        setError(err instanceof ApiError ? err.message : "Could not load the model-accuracy audit.");
      });
  }, []);

  return (
    <div className="space-y-8 max-w-5xl mx-auto pb-12">
      <Link
        href="/doctor/dashboard"
        className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-blue-700 dark:hover:text-blue-400"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        <span>Back to Doctor Dashboard</span>
      </Link>

      <div className="relative overflow-hidden rounded-[var(--radius-lg)] border border-purple-200 dark:border-purple-900/40 bg-gradient-to-br from-purple-50/80 via-white to-indigo-50/50 dark:from-slate-900 dark:to-purple-950/30 p-8 shadow-sm">
        <HeroPattern accent="purple" />
        <div className="relative z-10 space-y-2 max-w-2xl">
          <Badge variant="outline" className="bg-purple-100 text-purple-800 dark:bg-purple-950 dark:text-purple-300">
            Real-World Model Accuracy
          </Badge>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            Doctor-Override Accuracy Audit
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
            Every trained model already has offline test-set metrics from training time. This report tracks
            something different: how often an independent doctor&apos;s own clinical judgment, entered while
            reviewing a real case, actually agreed with the AI prediction shown for it — aggregated across every
            doctor, never tied to an individual patient or practitioner.
          </p>
        </div>
      </div>

      {error && <Alert variant="danger" title="Could Not Load Audit">{error}</Alert>}

      {!summary && !error && (
        <div className="space-y-4">
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-48 w-full" />
        </div>
      )}

      {summary && summary.overall.reviewed_count === 0 && (
        <Alert variant="info" title="No Reviewed Cases Yet">
          No consultation has recorded an agreement judgment yet. This report populates as doctors mark
          &quot;Agrees&quot;, &quot;Disagrees&quot;, or &quot;Uncertain&quot; while completing a consultation.
        </Alert>
      )}

      {summary && summary.overall.reviewed_count > 0 && (
        <>
          <Card className="border-purple-200 dark:border-purple-900/60">
            <CardHeader>
              <CardTitle className="text-base flex items-center gap-2">
                <Gauge className="h-5 w-5 text-purple-600" />
                <span>Overall Agreement Rate</span>
              </CardTitle>
              <CardDescription>
                Across {summary.overall.reviewed_count} reviewed case{summary.overall.reviewed_count === 1 ? "" : "s"}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-end gap-3">
                <span className="text-4xl font-bold text-slate-900 dark:text-slate-100">
                  {summary.overall.agreement_rate !== null
                    ? `${(summary.overall.agreement_rate * 100).toFixed(1)}%`
                    : "N/A"}
                </span>
                <span className="text-xs text-slate-500 pb-1.5">
                  of decisive reviews (excludes &quot;uncertain&quot;)
                </span>
              </div>
              <AgreementBar
                agrees={summary.overall.agrees_count}
                disagrees={summary.overall.disagrees_count}
                uncertain={summary.overall.uncertain_count}
              />
              <div className="flex flex-wrap gap-4 text-xs">
                <span className="flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />
                  Agrees: {summary.overall.agrees_count}
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rounded-full bg-rose-500" />
                  Disagrees: {summary.overall.disagrees_count}
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rounded-full bg-amber-400" />
                  Uncertain: {summary.overall.uncertain_count}
                </span>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base flex items-center gap-2">
                <Activity className="h-5 w-5 text-indigo-600" />
                <span>By Condition</span>
              </CardTitle>
              <CardDescription>Whether agreement varies by which model made the prediction</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {summary.by_condition.map((b) => (
                <div key={b.condition_type} className="space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-800 dark:text-slate-200">
                      {CONDITION_LABELS[b.condition_type] ?? b.condition_type}
                    </span>
                    <span className="font-mono text-slate-500">
                      {b.agreement_rate !== null ? `${(b.agreement_rate * 100).toFixed(1)}%` : "N/A"} ·{" "}
                      {b.reviewed_count} reviewed
                    </span>
                  </div>
                  <AgreementBar agrees={b.agrees_count} disagrees={b.disagrees_count} uncertain={b.uncertain_count} />
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base flex items-center gap-2">
                <ShieldCheck className="h-5 w-5 text-teal-600" />
                <span>By Model Confidence</span>
              </CardTitle>
              <CardDescription>
                Whether the model&apos;s own calibrated confidence label actually tracks how often doctors agree —
                the core check on whether calibration is honest in practice, not just on the training set.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {summary.by_confidence.map((b) => (
                <div key={b.confidence_label} className="space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-800 dark:text-slate-200">
                      {CONFIDENCE_LABEL_TEXT[b.confidence_label] ?? b.confidence_label}
                    </span>
                    <span className="font-mono text-slate-500">
                      {b.agreement_rate !== null ? `${(b.agreement_rate * 100).toFixed(1)}%` : "N/A"} ·{" "}
                      {b.reviewed_count} reviewed
                    </span>
                  </div>
                  <AgreementBar agrees={b.agrees_count} disagrees={b.disagrees_count} uncertain={b.uncertain_count} />
                </div>
              ))}
            </CardContent>
          </Card>

          <Alert variant="info" title="Reading this report">
            <span className="flex items-start gap-2">
              <Stethoscope className="h-4 w-4 mt-0.5 shrink-0" />
              A lower agreement rate at HIGH confidence than at MODERATE confidence would be a real red flag — it
              would mean the model is most wrong exactly when it sounds most sure. This report exists to make that
              checkable, not to assume it away.
            </span>
          </Alert>
        </>
      )}
    </div>
  );
}
