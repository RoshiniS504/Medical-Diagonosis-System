"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import {
  Brain,
  Stethoscope,
  FileText,
  Activity,
  ShieldAlert,
  Save,
  Plus,
  CheckCircle2,
  ArrowLeft,
  Calendar,
  Clock,
  User,
  Info,
  ThumbsUp,
  ThumbsDown,
  HelpCircle
} from "lucide-react";

import { getCaseSummary, updateConsultation, requestTest } from "@/lib/doctorPortal";
import { getAssessmentRefId } from "@/lib/assessmentRef";
import type { DoctorCaseSummaryOut } from "@/types/doctorCase";
import type { AiAgreement } from "@/types/consultation";

import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card";
import { Skeleton } from "@/components/ui/Skeleton";
import { SegmentedControl } from "@/components/ui/SegmentedControl";

export default function DoctorPatientCasePage() {
  const params = useParams();
  const appointmentId = params.id as string;

  const [activeTab, setActiveTab] = useState<"ai_summary" | "doctor_consultation">("ai_summary");
  const [caseSummary, setCaseSummary] = useState<DoctorCaseSummaryOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Doctor Consultation Form state
  const [consultationNotes, setConsultationNotes] = useState("");
  const [assessment, setAssessment] = useState("");
  const [aiAgreement, setAiAgreement] = useState<AiAgreement | null>(null);
  const [isSavingConsultation, setIsSavingConsultation] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);

  // Additional Test Request state
  const [testName, setTestName] = useState("");
  const [testReason, setTestReason] = useState("");
  const [isRequestingTest, setIsRequestingTest] = useState(false);
  const [testRequestSuccess, setTestRequestSuccess] = useState(false);

  useEffect(() => {
    if (!appointmentId) return;
    setIsLoading(true);
    getCaseSummary(appointmentId)
      .then((data) => {
        setCaseSummary(data);
        if (data.consultation?.clinical_notes) setConsultationNotes(data.consultation.clinical_notes);
        if (data.consultation?.assessment) setAssessment(data.consultation.assessment);
        if (data.consultation?.ai_agreement) setAiAgreement(data.consultation.ai_agreement);
      })
      .catch(() => setError("Could not load patient case file."))
      .finally(() => setIsLoading(false));
  }, [appointmentId]);

  async function handleSaveConsultation() {
    setIsSavingConsultation(true);
    setSaveSuccess(false);
    setError(null);
    try {
      await updateConsultation(appointmentId, {
        clinical_notes: consultationNotes,
        assessment: assessment,
        ...(aiAgreement ? { ai_agreement: aiAgreement } : {}),
      });
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);
    } catch {
      setError("Could not save consultation notes.");
    } finally {
      setIsSavingConsultation(false);
    }
  }

  async function handleRequestTest() {
    if (!testName.trim()) return;
    setIsRequestingTest(true);
    setTestRequestSuccess(false);
    try {
      await requestTest(appointmentId, {
        test_name: testName.trim(),
        reason: testReason.trim() || undefined,
      });
      setTestRequestSuccess(true);
      setTestName("");
      setTestReason("");
      setTimeout(() => setTestRequestSuccess(false), 3000);
    } catch {
      setError("Could not submit test request.");
    } finally {
      setIsRequestingTest(false);
    }
  }

  if (isLoading) {
    return (
      <div className="space-y-6 max-w-5xl mx-auto py-8">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (error || !caseSummary) {
    return (
      <div className="space-y-4 max-w-2xl mx-auto py-12">
        <Alert variant="danger" title="Case File Error">
          {error || "Patient case file not found."}
        </Alert>
        <Link href="/doctor/dashboard">
          <Button variant="outline" leftIcon={<ArrowLeft className="h-4 w-4" />}>
            Back to Doctor Dashboard
          </Button>
        </Link>
      </div>
    );
  }

  const assessmentRefId = getAssessmentRefId(caseSummary.visit?.id ?? "");
  const scheduledTime = new Date(caseSummary.appointment.scheduled_at);

  return (
    <div className="space-y-8 max-w-5xl mx-auto pb-12">
      {/* Back Link */}
      <Link href="/doctor/dashboard" className="inline-flex items-center gap-2 text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline">
        <ArrowLeft className="h-3.5 w-3.5" />
        <span>Back to Doctor Dashboard</span>
      </Link>

      {/* ENHANCED DOCTOR CASE HEADER (§12) */}
      <div className="rounded-[var(--radius-lg)] border border-blue-200 dark:border-blue-900/40 bg-white dark:bg-slate-900 p-6 space-y-4 shadow-sm">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-100 dark:border-slate-800 pb-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="outline" className="bg-blue-50 text-blue-800 dark:bg-blue-950 dark:text-blue-300 font-mono font-bold">
                {assessmentRefId}
              </Badge>
              <Badge variant="info" className="capitalize">
                Status: {caseSummary.appointment.status}
              </Badge>
              {caseSummary.visit?.requires_professional_review && (
                <Badge variant="warning">
                  High Risk Referral
                </Badge>
              )}
            </div>
            <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100 mt-1">
              Patient Clinical Review Workspace
            </h1>
          </div>

          <div className="flex items-center gap-3">
            <SegmentedControl
              options={[
                { value: "ai_summary", label: "AI Analysis", icon: Brain },
                { value: "doctor_consultation", label: "Doctor Notes", icon: Stethoscope },
              ]}
              value={activeTab}
              onChange={setActiveTab}
            />
          </div>
        </div>

        {/* Dense Clinical Metadata Bar */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs pt-1">
          <div>
            <span className="text-slate-500 font-medium block">Patient Identification</span>
            <span className="font-bold text-slate-900 dark:text-slate-100 flex items-center gap-1 mt-0.5">
              <User className="h-3.5 w-3.5 text-blue-600" />
              ID: {caseSummary.appointment.patient_id.slice(0, 8)}
            </span>
          </div>

          <div>
            <span className="text-slate-500 font-medium block">Scheduled Appointment</span>
            <span className="font-bold text-slate-900 dark:text-slate-100 flex items-center gap-1 mt-0.5">
              <Calendar className="h-3.5 w-3.5 text-blue-600" />
              {scheduledTime.toLocaleDateString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" })}
            </span>
          </div>

          <div>
            <span className="text-slate-500 font-medium block">Derived Risk Level</span>
            <span className="font-bold text-amber-600 dark:text-amber-400 flex items-center gap-1 mt-0.5 capitalize">
              <ShieldAlert className="h-3.5 w-3.5" />
              {caseSummary.visit?.requires_professional_review ? "High (Review Recommended)" : "Routine"}
            </span>
          </div>

          <div>
            <span className="text-slate-500 font-medium block">Reason for Referral</span>
            <span className="font-semibold text-slate-800 dark:text-slate-200 mt-0.5 truncate block">
              {caseSummary.visit?.requires_professional_review ? "Automated Risk Rule Escalation" : "Routine Patient Consultation"}
            </span>
          </div>
        </div>
      </div>

      {/* VISUAL SEPARATION WARNING BANNER */}
      <Alert variant="info" title="Clinical AI vs Doctor Responsibility Notice">
        The information below is visually partitioned. <strong>AI Findings</strong> represent statistical model outputs and rule engine assessments. <strong>Doctor Notes</strong> represent your binding clinical opinion.
      </Alert>

      {/* TAB 1: AI SUMMARY & EXPLANATIONS */}
      {activeTab === "ai_summary" && (
        <div className="space-y-6">
          <Card className="border-teal-200 dark:border-teal-900/60 bg-teal-50/20 dark:bg-teal-950/10">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="p-2 rounded-xl bg-teal-100 dark:bg-teal-950 text-teal-700 dark:text-teal-300">
                    <Brain className="h-5 w-5" />
                  </div>
                  <div>
                    <CardTitle className="text-base">AI Decision-Support Output</CardTitle>
                    <CardDescription className="text-xs">Generated by condition model</CardDescription>
                  </div>
                </div>
                <Badge variant="outline" className="bg-white dark:bg-slate-900 font-mono">
                  {assessmentRefId}
                </Badge>
              </div>
            </CardHeader>

            <CardContent className="space-y-6">
              {caseSummary.latest_prediction ? (
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                    <p className="text-xs text-slate-500 font-medium">Model Probability</p>
                    <p className="text-xl font-bold text-teal-700 dark:text-teal-400 mt-1">
                      {(caseSummary.latest_prediction.prediction_probability * 100).toFixed(1)}%
                    </p>
                  </div>

                  <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                    <p className="text-xs text-slate-500 font-medium">Calibrated Confidence</p>
                    <p className="text-xl font-bold text-indigo-600 dark:text-indigo-400 mt-1 capitalize">
                      {caseSummary.latest_prediction.confidence_label}
                    </p>
                  </div>

                  <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                    <p className="text-xs text-slate-500 font-medium">Risk Level</p>
                    <p className="text-xl font-bold text-amber-600 dark:text-amber-400 mt-1 capitalize">
                      {caseSummary.visit?.requires_professional_review ? "HIGH (Review Rec.)" : "Routine"}
                    </p>
                  </div>
                </div>
              ) : (
                <p className="text-xs text-slate-500 italic">No prediction generated for this visit yet.</p>
              )}

              {/* Lab Results Table */}
              <div className="space-y-2">
                <h4 className="text-sm font-bold text-slate-900 dark:text-slate-100">Entered Laboratory Parameters</h4>
                {caseSummary.laboratory_results.length === 0 ? (
                  <p className="text-xs text-slate-500 italic">No lab parameters entered.</p>
                ) : (
                  <div className="rounded-xl border border-slate-200 dark:border-slate-800 overflow-hidden">
                    <table className="w-full text-xs text-left">
                      <thead className="bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 font-semibold">
                        <tr>
                          <th className="p-3">Test Name</th>
                          <th className="p-3">Recorded Value</th>
                          <th className="p-3">Ref Range</th>
                          <th className="p-3">Status</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                        {caseSummary.laboratory_results.map((r) => (
                          <tr key={r.id}>
                            <td className="p-3 font-semibold text-slate-900 dark:text-slate-100">{r.test_name}</td>
                            <td className="p-3 font-mono">{r.value !== null ? `${r.value} ${r.unit || ""}` : "Missing"}</td>
                            <td className="p-3 text-slate-500">{r.reference_range || "N/A"}</td>
                            <td className="p-3">
                              <Badge variant={r.validation_status === "valid" ? "success" : "warning"} size="sm">
                                {r.validation_status}
                              </Badge>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* TAB 2: DOCTOR CONSULTATION NOTES & ORDERS */}
      {activeTab === "doctor_consultation" && (
        <div className="space-y-6">
          <Card className="border-blue-200 dark:border-blue-900/60 bg-blue-50/20 dark:bg-blue-950/10">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="p-2 rounded-xl bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300">
                    <Stethoscope className="h-5 w-5" />
                  </div>
                  <div>
                    <CardTitle className="text-base">Attending Physician Record</CardTitle>
                    <CardDescription className="text-xs">Official practitioner clinical notes</CardDescription>
                  </div>
                </div>
                <Badge variant="default" className="bg-blue-600 text-white font-mono">
                  {assessmentRefId}
                </Badge>
              </div>
            </CardHeader>

            <CardContent className="space-y-6">
              {saveSuccess && (
                <Alert variant="success" title="Consultation Notes Saved">
                  Your clinical notes and diagnosis have been updated.
                </Alert>
              )}

              <div className="space-y-4">
                <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-2">
                  <label className="text-xs font-bold text-slate-900 dark:text-slate-100 block">
                    Does your clinical assessment agree with the AI prediction shown in the AI Analysis tab?
                  </label>
                  <p className="text-[11px] text-slate-500">
                    Used only in aggregate, anonymized form to track the model&apos;s real-world accuracy against
                    independent clinical judgment — never shown against your name or this patient individually.
                  </p>
                  <div className="flex flex-wrap gap-2 pt-1">
                    <button
                      type="button"
                      onClick={() => setAiAgreement("agrees")}
                      className={`flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                        aiAgreement === "agrees"
                          ? "border-emerald-500 bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300"
                          : "border-slate-300 dark:border-slate-700 text-slate-600 dark:text-slate-400 hover:border-emerald-400"
                      }`}
                    >
                      <ThumbsUp className="h-3.5 w-3.5" />
                      Agrees
                    </button>
                    <button
                      type="button"
                      onClick={() => setAiAgreement("disagrees")}
                      className={`flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                        aiAgreement === "disagrees"
                          ? "border-rose-500 bg-rose-50 text-rose-700 dark:bg-rose-950/50 dark:text-rose-300"
                          : "border-slate-300 dark:border-slate-700 text-slate-600 dark:text-slate-400 hover:border-rose-400"
                      }`}
                    >
                      <ThumbsDown className="h-3.5 w-3.5" />
                      Disagrees
                    </button>
                    <button
                      type="button"
                      onClick={() => setAiAgreement("uncertain")}
                      className={`flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                        aiAgreement === "uncertain"
                          ? "border-amber-500 bg-amber-50 text-amber-700 dark:bg-amber-950/50 dark:text-amber-300"
                          : "border-slate-300 dark:border-slate-700 text-slate-600 dark:text-slate-400 hover:border-amber-400"
                      }`}
                    >
                      <HelpCircle className="h-3.5 w-3.5" />
                      Uncertain
                    </button>
                  </div>
                </div>

                <div>
                  <label className="text-xs font-bold text-slate-900 dark:text-slate-100 mb-1.5 block">
                    Clinical Diagnosis & Assessment Summary
                  </label>
                  <textarea
                    value={assessment}
                    onChange={(e) => setAssessment(e.target.value)}
                    rows={3}
                    placeholder="Enter definitive medical assessment..."
                    className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-600"
                  />
                </div>

                <div>
                  <label className="text-xs font-bold text-slate-900 dark:text-slate-100 mb-1.5 block">
                    Consultation Notes & Treatment Plan
                  </label>
                  <textarea
                    value={consultationNotes}
                    onChange={(e) => setConsultationNotes(e.target.value)}
                    rows={5}
                    placeholder="Document clinical observations, recommended treatment, and patient advice..."
                    className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-600"
                  />
                </div>

                <div className="flex justify-end">
                  <Button
                    variant="primary"
                    onClick={handleSaveConsultation}
                    isLoading={isSavingConsultation}
                    leftIcon={<Save className="h-4 w-4" />}
                    className="bg-blue-600 hover:bg-blue-700 text-white"
                  >
                    Save Consultation Record
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Additional Test Order Form */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base flex items-center gap-2">
                <Plus className="h-5 w-5 text-blue-600" />
                <span>Order Follow-up Diagnostic Tests</span>
              </CardTitle>
              <CardDescription>
                Request additional laboratory or imaging tests not included in initial screening.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {testRequestSuccess && (
                <Alert variant="success" title="Test Ordered">
                  Diagnostic test request has been added to patient&apos;s record.
                </Alert>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="text-xs font-bold text-slate-700 dark:text-slate-300 mb-1 block">Test Name</label>
                  <input
                    type="text"
                    value={testName}
                    onChange={(e) => setTestName(e.target.value)}
                    placeholder="e.g. HbA1c, Echocardiogram"
                    className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-600"
                  />
                </div>
                <div>
                  <label className="text-xs font-bold text-slate-700 dark:text-slate-300 mb-1 block">Clinical Reason (Optional)</label>
                  <input
                    type="text"
                    value={testReason}
                    onChange={(e) => setTestReason(e.target.value)}
                    placeholder="e.g. Further evaluation of blood sugar control"
                    className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-600"
                  />
                </div>
              </div>

              <div className="flex justify-end">
                <Button
                  variant="outline"
                  onClick={handleRequestTest}
                  isLoading={isRequestingTest}
                  disabled={!testName.trim()}
                  leftIcon={<Plus className="h-4 w-4" />}
                >
                  Order Test
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
