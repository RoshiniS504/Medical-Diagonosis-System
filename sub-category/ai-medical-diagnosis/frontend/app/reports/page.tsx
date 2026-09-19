"use client";

import Image from "next/image";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { Download, FileText, RefreshCw, ArrowLeft } from "lucide-react";

import { ApiError } from "@/lib/api";
import { downloadReportBlob, generateReport, saveBlobAsFile } from "@/lib/reports";
import { getVisit } from "@/lib/visits";
import type { ConditionType } from "@/types/symptom";

import { AssessmentStepper } from "@/components/medical/AssessmentStepper";
import { MedicalDisclaimer } from "@/components/medical/MedicalDisclaimer";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";

function ReportsPageInner() {
  const searchParams = useSearchParams();
  const visitId = searchParams.get("visit_id");

  const [conditionType, setConditionType] = useState<ConditionType>("heart_disease");
  const [reportBlob, setReportBlob] = useState<Blob | null>(null);
  const [checkedForExisting, setCheckedForExisting] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [needsPrediction, setNeedsPrediction] = useState(false);

  useEffect(() => {
    if (!visitId) return;

    getVisit(visitId)
      .then((v) => setConditionType(v.condition_type))
      .catch(() => {});

    // A GET here also serves as "does a report already exist" — the only
    // way to know without a dedicated metadata endpoint, and reports are
    // small enough that fetching the actual PDF to check is reasonable.
    downloadReportBlob(visitId)
      .then(setReportBlob)
      .catch(() => {
        /* no report yet — not an error state, just nothing to show */
      })
      .finally(() => setCheckedForExisting(true));
  }, [visitId]);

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

  async function handleGenerate() {
    setError(null);
    setNeedsPrediction(false);
    setIsGenerating(true);
    try {
      await generateReport(visitId as string);
      const blob = await downloadReportBlob(visitId as string);
      setReportBlob(blob);
    } catch (err) {
      if (err instanceof ApiError && err.code === "NO_PREDICTION_YET") {
        setNeedsPrediction(true);
        setError("A prediction must be generated for this visit before a report can be created.");
      } else {
        setError(err instanceof ApiError ? err.message : "Could not generate the report. Please try again.");
      }
    } finally {
      setIsGenerating(false);
    }
  }

  function handleDownload() {
    if (!reportBlob) return;
    saveBlobAsFile(reportBlob, `visit-${visitId}-report.pdf`);
  }

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <AssessmentStepper currentStep="report" visitId={visitId} conditionType={conditionType} />

      <div className="flex items-center gap-6 border-b border-[hsl(var(--border))] pb-4">
        <div className="space-y-1 flex-1">
          <h1 className="text-2xl font-bold text-[hsl(var(--foreground))]">PDF Report</h1>
          <p className="text-sm text-[hsl(var(--muted))] leading-relaxed">
            A complete, printable record of this visit — symptoms, recommended tests, laboratory or voice
            results, prediction, confidence, risk, explanation, and the professional-review recommendation.
          </p>
        </div>
        <div className="hidden sm:block shrink-0 rounded-2xl bg-slate-950 p-2 shadow-sm">
          <Image
            src="/images/medical-report-infographic.jpg"
            alt=""
            width={240}
            height={160}
            className="h-28 w-auto rounded-lg"
          />
        </div>
      </div>

      {error && (
        <Alert variant="danger" title="Report Error">
          {error}
          {needsPrediction && (
            <div className="mt-2">
              <Link href={`/prediction?visit_id=${visitId}`}>
                <Button variant="outline" size="sm">
                  Go to Prediction
                </Button>
              </Link>
            </div>
          )}
        </Alert>
      )}

      {checkedForExisting && reportBlob && (
        <Card>
          <CardContent className="p-8 text-center space-y-4">
            <div className="mx-auto p-4 rounded-full bg-sky-50 dark:bg-sky-950 text-[hsl(var(--primary))] w-16 h-16 flex items-center justify-center">
              <FileText className="h-8 w-8" />
            </div>
            <div className="space-y-1">
              <h3 className="text-lg font-bold">Report Ready</h3>
              <p className="text-xs text-[hsl(var(--muted))] max-w-md mx-auto">
                Download the PDF, or regenerate it if this visit&apos;s data has changed since it was last
                created.
              </p>
            </div>
            <div className="flex justify-center gap-3">
              <Button variant="primary" onClick={handleDownload} leftIcon={<Download className="h-4 w-4" />}>
                Download PDF
              </Button>
              <Button
                variant="outline"
                onClick={handleGenerate}
                isLoading={isGenerating}
                leftIcon={<RefreshCw className="h-4 w-4" />}
              >
                Regenerate
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {checkedForExisting && !reportBlob && (
        <Card>
          <CardContent className="p-8 text-center space-y-4">
            <div className="mx-auto p-4 rounded-full bg-sky-50 dark:bg-sky-950 text-[hsl(var(--primary))] w-16 h-16 flex items-center justify-center">
              <FileText className="h-8 w-8" />
            </div>
            <div className="space-y-1">
              <h3 className="text-lg font-bold">No Report Generated Yet</h3>
              <p className="text-xs text-[hsl(var(--muted))] max-w-md mx-auto">
                Generates a PDF from this visit&apos;s already-computed results — nothing new is calculated,
                and a prediction must already exist.
              </p>
            </div>
            <Button variant="primary" size="lg" onClick={handleGenerate} isLoading={isGenerating}>
              Generate Report
            </Button>
          </CardContent>
        </Card>
      )}

      <div className="pt-2">
        <Link href="/visits">
          <Button variant="outline" leftIcon={<ArrowLeft className="h-4 w-4" />}>
            Back to Visit History
          </Button>
        </Link>
      </div>

      <MedicalDisclaimer contextText="The report is a summary of this system's own decision-support output. It carries the same disclaimer as every other screen: not a definitive medical diagnosis." />
    </div>
  );
}

export default function ReportsPage() {
  return (
    <Suspense fallback={<div className="p-8 text-[hsl(var(--muted))]">Loading report workspace…</div>}>
      <ReportsPageInner />
    </Suspense>
  );
}
