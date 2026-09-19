"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { ArrowLeft, GitCompare, FlaskConical, Stethoscope, Activity } from "lucide-react";

import { ApiError } from "@/lib/api";
import { CONFIDENCE_LABEL_TEXT, predictionLabel, RISK_LEVEL_TEXT } from "@/lib/predictionLabels";
import { compareVisits } from "@/lib/visits";
import type { VisitCompareSide, VisitComparisonResponse } from "@/types/visit";

import { MedicalDisclaimer } from "@/components/medical/MedicalDisclaimer";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";

const CONDITION_LABELS: Record<string, string> = {
  heart_disease: "Heart Disease",
  diabetes: "Diabetes Mellitus",
  parkinsons: "Parkinson's (Voice)",
};

function VisitSummaryCard({ label, side }: { label: string; side: VisitCompareSide }) {
  return (
    <Card>
      <CardHeader>
        <Badge variant="outline" size="sm" className="w-fit mb-1">
          {label}
        </Badge>
        <CardTitle className="text-base">{CONDITION_LABELS[side.condition_type] ?? side.condition_type}</CardTitle>
        <CardDescription>{new Date(side.created_at).toLocaleString()}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-2 text-sm">
        {side.predicted_class ? (
          <>
            <p>
              <span className="font-semibold">Prediction:</span> {predictionLabel(side.predicted_class)}
              {side.probability !== null && ` (${Math.round(side.probability * 100)}%)`}
            </p>
            {side.confidence_label && (
              <p>
                <span className="font-semibold">Confidence:</span>{" "}
                {CONFIDENCE_LABEL_TEXT[side.confidence_label] ?? side.confidence_label}
              </p>
            )}
            {side.risk_level && (
              <p>
                <span className="font-semibold">Risk:</span> {RISK_LEVEL_TEXT[side.risk_level] ?? side.risk_level}
              </p>
            )}
          </>
        ) : (
          <p className="text-xs text-[hsl(var(--muted))]">No prediction generated for this visit.</p>
        )}
      </CardContent>
    </Card>
  );
}

function ChangedBadge({ changed }: { changed: boolean }) {
  return (
    <Badge variant={changed ? "warning" : "secondary"} size="sm">
      {changed ? "Changed" : "No change"}
    </Badge>
  );
}

function VisitComparePageInner() {
  const searchParams = useSearchParams();
  const visitIdA = searchParams.get("a");
  const visitIdB = searchParams.get("b");

  const [comparison, setComparison] = useState<VisitComparisonResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    if (!visitIdA || !visitIdB) return;
    setIsLoading(true);
    compareVisits(visitIdA, visitIdB)
      .then(setComparison)
      .catch((err) => {
        if (err instanceof ApiError && err.code === "SAME_VISIT_COMPARISON") {
          setError("Select two different visits to compare.");
        } else {
          setError(err instanceof ApiError ? err.message : "Could not compare these visits.");
        }
      })
      .finally(() => setIsLoading(false));
  }, [visitIdA, visitIdB]);

  if (!visitIdA || !visitIdB) {
    return (
      <div className="space-y-4 max-w-2xl mx-auto py-12">
        <Alert variant="warning" title="Select Two Visits">
          Choose two visits from your{" "}
          <Link href="/visits" className="underline font-semibold">
            visit history
          </Link>{" "}
          to compare.
        </Alert>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div className="space-y-1 border-b border-[hsl(var(--border))] pb-4">
        <div className="flex items-center gap-2">
          <GitCompare className="h-5 w-5 text-[hsl(var(--primary))]" />
          <h1 className="text-2xl font-bold text-[hsl(var(--foreground))]">Visit Comparison</h1>
        </div>
        <p className="text-sm text-[hsl(var(--muted))] leading-relaxed">
          A factual, side-by-side diff of two visits. This view only reports what changed — it never
          characterizes a change as an improvement or a worsening.
        </p>
      </div>

      {isLoading && <p className="text-sm text-[hsl(var(--muted))]">Loading comparison…</p>}
      {error && <Alert variant="danger" title="Comparison Error">{error}</Alert>}

      {comparison && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <VisitSummaryCard label="Earlier Visit" side={comparison.earlier} />
            <VisitSummaryCard label="Later Visit" side={comparison.later} />
          </div>

          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Activity className="h-4 w-4 text-[hsl(var(--primary))]" />
                <CardTitle className="text-base">Outcome Changes</CardTitle>
              </div>
              <CardDescription>Whether the underlying value changed — not whether it&apos;s better or worse.</CardDescription>
            </CardHeader>
            <CardContent className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-sm">
              <div className="flex items-center justify-between p-3 rounded border border-[hsl(var(--border))]">
                <span>Prediction</span>
                <ChangedBadge changed={comparison.prediction_changed} />
              </div>
              <div className="flex items-center justify-between p-3 rounded border border-[hsl(var(--border))]">
                <span>Confidence</span>
                <ChangedBadge changed={comparison.confidence_changed} />
              </div>
              <div className="flex items-center justify-between p-3 rounded border border-[hsl(var(--border))]">
                <span>Risk Level</span>
                <ChangedBadge changed={comparison.risk_changed} />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Stethoscope className="h-4 w-4 text-[hsl(var(--primary))]" />
                <CardTitle className="text-base">Symptom Differences</CardTitle>
              </div>
            </CardHeader>
            <CardContent className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
              <div>
                <p className="font-semibold mb-1.5 text-[hsl(var(--foreground))]">Only in earlier visit</p>
                {comparison.symptom_differences.only_in_earlier.length === 0 ? (
                  <p className="text-[hsl(var(--muted))]">None</p>
                ) : (
                  comparison.symptom_differences.only_in_earlier.map((s) => (
                    <Badge key={s} variant="secondary" size="sm" className="mr-1 mb-1">{s}</Badge>
                  ))
                )}
              </div>
              <div>
                <p className="font-semibold mb-1.5 text-[hsl(var(--foreground))]">Only in later visit</p>
                {comparison.symptom_differences.only_in_later.length === 0 ? (
                  <p className="text-[hsl(var(--muted))]">None</p>
                ) : (
                  comparison.symptom_differences.only_in_later.map((s) => (
                    <Badge key={s} variant="warning" size="sm" className="mr-1 mb-1">{s}</Badge>
                  ))
                )}
              </div>
              <div>
                <p className="font-semibold mb-1.5 text-[hsl(var(--foreground))]">Present in both</p>
                {comparison.symptom_differences.in_both.length === 0 ? (
                  <p className="text-[hsl(var(--muted))]">None</p>
                ) : (
                  comparison.symptom_differences.in_both.map((s) => (
                    <Badge key={s} variant="secondary" size="sm" className="mr-1 mb-1">{s}</Badge>
                  ))
                )}
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <FlaskConical className="h-4 w-4 text-[hsl(var(--primary))]" />
                <CardTitle className="text-base">Laboratory Value Differences</CardTitle>
              </div>
              <CardDescription>Only tests whose value differs between the two visits are listed.</CardDescription>
            </CardHeader>
            <CardContent>
              {comparison.lab_differences.length === 0 ? (
                <p className="text-xs text-[hsl(var(--muted))]">No differing laboratory values.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead>
                      <tr className="border-b border-[hsl(var(--border))] text-left text-[hsl(var(--muted))]">
                        <th className="py-2 pr-3 font-semibold">Test</th>
                        <th className="py-2 pr-3 font-semibold">Earlier</th>
                        <th className="py-2 font-semibold">Later</th>
                      </tr>
                    </thead>
                    <tbody>
                      {comparison.lab_differences.map((diff) => (
                        <tr key={diff.test_name} className="border-b border-[hsl(var(--border))] last:border-0">
                          <td className="py-2 pr-3">{diff.test_name}</td>
                          <td className="py-2 pr-3 font-mono">{diff.value_earlier ?? "—"}</td>
                          <td className="py-2 font-mono">{diff.value_later ?? "—"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}

      <div className="pt-2">
        <Link href="/visits">
          <Button variant="outline" leftIcon={<ArrowLeft className="h-4 w-4" />}>
            Back to Visit History
          </Button>
        </Link>
      </div>

      <MedicalDisclaimer contextText="This comparison reports only data differences between two visits. It does not interpret a change as clinical improvement or worsening — that judgment requires a qualified healthcare professional." />
    </div>
  );
}

export default function VisitComparePage() {
  return (
    <Suspense fallback={<div className="p-8 text-[hsl(var(--muted))]">Loading comparison workspace…</div>}>
      <VisitComparePageInner />
    </Suspense>
  );
}
