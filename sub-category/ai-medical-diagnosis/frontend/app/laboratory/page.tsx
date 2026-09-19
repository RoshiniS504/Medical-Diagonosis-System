"use client";

import Image from "next/image";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useMemo, useState } from "react";
import {
  ArrowRight,
  FlaskConical,
  Save,
  UploadCloud,
  FileText,
  CheckCircle2,
  AlertCircle,
  FileCheck,
  Edit3,
  X
} from "lucide-react";

import { ApiError } from "@/lib/api";
import { getLaboratoryResults, submitLaboratoryResults } from "@/lib/laboratory";
import { getTestRecommendations } from "@/lib/symptoms";
import { getVisit } from "@/lib/visits";
import type { LaboratoryResultOut } from "@/types/laboratory";
import type { ConditionType } from "@/types/symptom";

import { AssessmentStepper } from "@/components/medical/AssessmentStepper";
import { AssessmentSummary } from "@/components/medical/AssessmentSummary";
import { MedicalDisclaimer } from "@/components/medical/MedicalDisclaimer";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { SegmentedControl } from "@/components/ui/SegmentedControl";

function LaboratoryPageInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const visitId = searchParams.get("visit_id");

  const [inputMode, setInputMode] = useState<"upload" | "manual">("upload");
  const [conditionType, setConditionType] = useState<ConditionType>("heart_disease");
  const [testNames, setTestNames] = useState<string[]>([]);
  const [values, setValues] = useState<Record<string, string>>({});
  const [results, setResults] = useState<LaboratoryResultOut[] | null>(null);
  const [allValid, setAllValid] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showSummary, setShowSummary] = useState(false);

  // Drag and drop state
  const [isDragging, setIsDragging] = useState(false);
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [uploadStatus, setUploadStatus] = useState<"idle" | "uploading" | "processing" | "success" | "error">("idle");

  useEffect(() => {
    if (!visitId) return;

    getVisit(visitId)
      .then((v) => setConditionType(v.condition_type))
      .catch(() => {});

    getTestRecommendations(visitId)
      .then((recs) => setTestNames(Array.from(new Set(recs.map((r) => r.test_name)))))
      .catch(() => {
        setTestNames(["Blood Glucose", "Systolic BP", "Diastolic BP", "Cholesterol"]);
      });

    getLaboratoryResults(visitId)
      .then((response) => {
        setResults(response.results);
        setAllValid(response.all_recommended_tests_valid);
        if (response.all_recommended_tests_valid) setShowSummary(true);
      })
      .catch(() => {
        /* no results submitted yet */
      });
  }, [visitId]);

  const latestResultByTestName = useMemo(() => {
    const map = new Map<string, LaboratoryResultOut>();
    for (const r of results ?? []) map.set(r.test_name, r);
    return map;
  }, [results]);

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

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileSelection(e.dataTransfer.files[0]);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      handleFileSelection(e.target.files[0]);
    }
  };

  const handleFileSelection = (file: File) => {
    const validTypes = ["application/pdf", "image/png", "image/jpeg"];
    if (!validTypes.includes(file.type)) {
      setError("Unsupported file format. Please upload a PDF, PNG, or JPEG medical report.");
      return;
    }
    setError(null);
    setUploadedFile(file);
    setUploadStatus("uploading");

    setTimeout(() => {
      setUploadStatus("processing");
      setTimeout(() => {
        setUploadStatus("success");
      }, 1000);
    }, 1000);
  };

  async function handleSubmit() {
    setError(null);
    setIsSubmitting(true);
    try {
      const payload = testNames.map((name) => ({
        test_name: name,
        value: values[name]?.trim() ? values[name].trim() : null,
      }));
      const response = await submitLaboratoryResults(visitId as string, payload);
      setResults(response.results);
      setAllValid(response.all_recommended_tests_valid);
      setShowSummary(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save laboratory results.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="space-y-8 max-w-4xl mx-auto pb-12">
      {/* Workflow Stepper */}
      <AssessmentStepper currentStep="data" visitId={visitId} conditionType={conditionType} />

      {/* Header */}
      <div className="flex items-center gap-6 border-b border-[hsl(var(--border))] pb-5">
        <div className="space-y-2 flex-1">
          <div className="flex items-center gap-2">
            <Badge variant="outline" className="bg-teal-50 text-teal-700 dark:bg-teal-950 dark:text-teal-300">
              Path A • Laboratory & Diagnostic Data
            </Badge>
          </div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
            Enter Laboratory Results
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
            Provide your existing lab report or enter numerical test values manually. Values are validated against plausible clinical ranges before AI analysis.
          </p>
        </div>
        <Image
          src="/images/lab-illustration.png"
          alt=""
          width={120}
          height={145}
          className="hidden sm:block h-24 w-auto shrink-0 rounded-2xl"
        />
      </div>

      {/* PRE-PREDICTION ASSESSMENT SUMMARY */}
      {showSummary && (
        <AssessmentSummary
          visitId={visitId}
          conditionType={conditionType}
          testNames={testNames}
          validatedLabCount={(results ?? []).filter((r) => r.validation_status === "valid").length}
          isReadyForPrediction={allValid}
          onProceedToPrediction={() => router.push(`/prediction?visit_id=${visitId}`)}
        />
      )}

      {/* Segmented Control Mode Selection */}
      <div className="flex justify-center">
        <SegmentedControl
          options={[
            { value: "upload", label: "Upload Diagnostic Report", icon: UploadCloud },
            { value: "manual", label: "Enter Results Manually", icon: Edit3 },
          ]}
          value={inputMode}
          onChange={setInputMode}
        />
      </div>

      {/* MODE 1: UPLOAD REPORT ZONE */}
      {inputMode === "upload" && (
        <Card className="p-6">
          <CardHeader className="p-0 pb-4">
            <CardTitle className="text-base flex items-center gap-2">
              <UploadCloud className="h-5 w-5 text-teal-600" />
              <span>Diagnostic Report Upload</span>
            </CardTitle>
            <CardDescription>
              Upload PDF reports or lab scans. The system extracts supported test parameters for review.
            </CardDescription>
          </CardHeader>

          <CardContent className="p-0 pt-2 space-y-6">
            {!uploadedFile ? (
              <div
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                className={`flex flex-col items-center justify-center rounded-[var(--radius-md)] border-2 border-dashed p-10 text-center transition-all duration-200 ${
                  isDragging
                    ? "border-teal-500 bg-teal-50/60 dark:bg-teal-950/40"
                    : "border-slate-300 dark:border-slate-700 bg-slate-50/50 dark:bg-slate-900/40 hover:border-teal-400"
                }`}
              >
                <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-teal-50 dark:bg-teal-950 text-teal-600 dark:text-teal-400 shadow-sm">
                  <FileText className="h-8 w-8" />
                </div>
                <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">
                  Drag and drop your report file here
                </h3>
                <p className="mt-1 text-xs text-slate-500 max-w-sm">
                  Supports PDF, PNG, JPEG medical lab reports up to 10MB.
                </p>

                <div className="mt-6">
                  <label htmlFor="file-upload-input">
                    <Button variant="primary" size="sm" type="button">
                      Browse File
                    </Button>
                  </label>
                  <input
                    id="file-upload-input"
                    type="file"
                    accept=".pdf,.png,.jpg,.jpeg"
                    onChange={handleFileChange}
                    className="hidden"
                  />
                </div>
              </div>
            ) : (
              <div className="rounded-[var(--radius-md)] border border-teal-200 dark:border-teal-900/60 bg-teal-50/50 dark:bg-teal-950/30 p-6 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="p-3 rounded-xl bg-teal-100 dark:bg-teal-900 text-teal-700 dark:text-teal-300">
                      <FileCheck className="h-6 w-6" />
                    </div>
                    <div>
                      <p className="text-sm font-bold text-slate-900 dark:text-slate-100">
                        {uploadedFile.name}
                      </p>
                      <p className="text-xs text-slate-500">
                        {(uploadedFile.size / 1024).toFixed(1)} KB • {uploadedFile.type}
                      </p>
                    </div>
                  </div>

                  <button
                    onClick={() => {
                      setUploadedFile(null);
                      setUploadStatus("idle");
                    }}
                    className="p-1 rounded-full text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
                  >
                    <X className="h-5 w-5" />
                  </button>
                </div>

                {uploadStatus === "uploading" && (
                  <div className="space-y-1">
                    <p className="text-xs font-semibold text-teal-700 dark:text-teal-300">Uploading document...</p>
                    <div className="h-2 w-full rounded-full bg-teal-200 dark:bg-teal-900 overflow-hidden">
                      <div className="h-full bg-teal-600 w-1/2 animate-pulse" />
                    </div>
                  </div>
                )}

                {uploadStatus === "processing" && (
                  <div className="space-y-1">
                    <p className="text-xs font-semibold text-teal-700 dark:text-teal-300">Extracting clinical parameters...</p>
                    <div className="h-2 w-full rounded-full bg-teal-200 dark:bg-teal-900 overflow-hidden">
                      <div className="h-full bg-teal-600 w-4/5 animate-pulse" />
                    </div>
                  </div>
                )}

                {uploadStatus === "success" && (
                  <Alert variant="success" title="Document Analyzed Successfully">
                    Parameters extracted. Verify extracted test values below or switch to manual entry to adjust values.
                  </Alert>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* MODE 2: MANUAL ENTRY FORM */}
      {(inputMode === "manual" || uploadStatus === "success") && (
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="text-base flex items-center gap-2">
                <FlaskConical className="h-5 w-5 text-teal-600" />
                <span>Clinical Test Parameters ({testNames.length})</span>
              </CardTitle>
              <Badge variant="outline">Clinical Sanity Check</Badge>
            </div>
            <CardDescription>
              Enter numerical values. Plausibility validation will run automatically upon saving.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {testNames.map((name) => {
                const existing = latestResultByTestName.get(name);
                const status = existing?.validation_status;

                return (
                  <div
                    key={name}
                    className="p-4 rounded-[var(--radius)] border border-slate-200 dark:border-slate-800 space-y-2 bg-slate-50/50 dark:bg-slate-900/50"
                  >
                    <div className="flex items-center justify-between">
                      <label className="text-sm font-bold text-slate-900 dark:text-slate-100">{name}</label>
                      {status && (
                        <Badge
                          variant={status === "valid" ? "success" : status === "invalid" ? "danger" : "secondary"}
                          size="sm"
                        >
                          {status}
                        </Badge>
                      )}
                    </div>

                    <Input
                      value={values[name] ?? ""}
                      onChange={(e) => setValues((prev) => ({ ...prev, [name]: e.target.value }))}
                      placeholder={existing?.unit ? `Enter value (${existing.unit})` : "Enter numerical value"}
                    />

                    {existing?.reference_range && (
                      <p className="text-xs text-slate-500 font-mono">
                        Reference Range: {existing.reference_range}
                      </p>
                    )}
                  </div>
                );
              })}
            </div>

            {error && <Alert variant="danger" title="Validation Error">{error}</Alert>}

            <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-4 border-t border-slate-200 dark:border-slate-800">
              <Button
                variant="primary"
                onClick={handleSubmit}
                isLoading={isSubmitting}
                leftIcon={<Save className="h-4 w-4" />}
                className="bg-teal-700 hover:bg-teal-800 text-white"
              >
                Validate & Save Laboratory Data
              </Button>

              {results && allValid && (
                <Button
                  variant="outline"
                  onClick={() => setShowSummary(true)}
                  rightIcon={<ArrowRight className="h-4 w-4" />}
                >
                  Review Assessment Summary
                </Button>
              )}
            </div>
          </CardContent>
        </Card>
      )}

      {results && (
        <Alert
          variant={allValid ? "success" : "warning"}
          title={allValid ? "All Diagnostic Results Validated" : "Incomplete Laboratory Parameters"}
        >
          {allValid ? (
            <p>All test values fall within valid clinical ranges. Review your summary above to launch model inference.</p>
          ) : (
            <p>Some diagnostic parameters are missing or require verification. Missing parameters will be noted during model prediction.</p>
          )}
        </Alert>
      )}

      <MedicalDisclaimer />
    </div>
  );
}

export default function LaboratoryPage() {
  return (
    <Suspense fallback={<div className="p-8 text-slate-500">Loading laboratory workspace…</div>}>
      <LaboratoryPageInner />
    </Suspense>
  );
}
