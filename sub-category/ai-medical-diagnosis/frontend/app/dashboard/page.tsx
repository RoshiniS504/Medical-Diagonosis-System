"use client";

import Image from "next/image";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  FileCheck,
  Sparkles,
  ArrowRight,
  Activity,
  History,
  Calendar,
  AlertCircle,
  CheckCircle2,
  Stethoscope,
  Plus,
  PlayCircle,
  Clock
} from "lucide-react";

import { ApiError } from "@/lib/api";
import { fetchMyProfile, getToken, logout } from "@/lib/auth";
import { CONFIDENCE_LABEL_TEXT, predictionLabel } from "@/lib/predictionLabels";
import { createVisit, getAssessmentEntryHref, listVisits } from "@/lib/visits";
import { getResumeHref, RESUME_LABEL } from "@/lib/visitResume";
import type { PatientProfile } from "@/types/auth";
import type { ConditionType } from "@/types/symptom";
import type { VisitListItem } from "@/types/visit";

import { SystemStatusCard } from "@/components/dashboard/SystemStatusCard";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";
import { HeroPattern } from "@/components/ui/HeroPattern";
import { SegmentedControl } from "@/components/ui/SegmentedControl";
import { Skeleton } from "@/components/ui/Skeleton";

const CONDITION_LABELS: Record<ConditionType, string> = {
  heart_disease: "Heart Disease",
  diabetes: "Diabetes Mellitus",
  parkinsons: "Parkinson's (Voice)",
};

const SYMPTOM_CONDITION_OPTIONS: { value: ConditionType; label: string }[] = [
  { value: "heart_disease", label: "Heart" },
  { value: "diabetes", label: "Diabetes" },
  { value: "parkinsons", label: "Parkinson's" },
];

export default function DashboardPage() {
  const router = useRouter();
  const [profile, setProfile] = useState<PatientProfile | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isStarting, setIsStarting] = useState(false);
  const [symptomCondition, setSymptomCondition] = useState<ConditionType>("heart_disease");
  const [recentVisits, setRecentVisits] = useState<VisitListItem[] | null>(null);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    fetchMyProfile()
      .then(setProfile)
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) {
          logout();
          router.replace("/login");
        } else {
          setError("Could not load your patient profile. Please sign in again.");
        }
      });
    listVisits({ page: 1, page_size: 5 })
      .then((response) => setRecentVisits(response.items))
      .catch(() => setRecentVisits([]));
  }, [router]);

  async function handleStartSymptomAssessment(condition: ConditionType) {
    setIsStarting(true);
    try {
      const visit = await createVisit(condition);
      router.push(getAssessmentEntryHref(condition, "B", visit.id));
    } catch {
      setError("Could not start a new assessment. Please try again.");
      setIsStarting(false);
    }
  }

  if (error) {
    return (
      <div className="space-y-4 max-w-2xl mx-auto py-12">
        <Alert variant="danger" title="Authentication Error">
          {error}
        </Alert>
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="space-y-6 max-w-6xl mx-auto">
        <Skeleton className="h-12 w-3/4 sm:w-1/2" />
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Skeleton className="h-64 w-full" />
          <Skeleton className="h-64 w-full" />
        </div>
        <Skeleton className="h-48 w-full" />
      </div>
    );
  }

  // Determine Next Best Action for active user
  const incompleteVisit = (recentVisits ?? []).find((v) => v.status !== "predicted" && v.status !== "cancelled");
  const latestCompletedVisit = (recentVisits ?? []).find((v) => v.status === "predicted");

  return (
    <div className="space-y-10 max-w-6xl mx-auto pb-12">
      {/* Hero Welcome Banner */}
      <div className="relative overflow-hidden rounded-[var(--radius-lg)] border border-teal-100 dark:border-teal-900/40 bg-gradient-to-br from-teal-50/80 via-white to-sky-50/50 dark:from-slate-900 dark:via-slate-900 dark:to-teal-950/30 p-8 shadow-sm">
        <HeroPattern accent="teal" />
        <div className="relative z-10 max-w-2xl space-y-3">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-teal-100/80 dark:bg-teal-950 text-teal-800 dark:text-teal-300 text-xs font-semibold">
            <Activity className="h-3.5 w-3.5 text-teal-600 dark:text-teal-400" />
            <span>AI Clinical Decision Support Platform</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            How can we help you today, {profile.full_name.split(" ")[0]}?
          </h1>
          <p className="text-base text-slate-600 dark:text-slate-300 leading-relaxed">
            Choose the diagnostic path that best describes your situation to receive calibrated AI analysis and clinical guidance.
          </p>
        </div>
        <Image
          src="/images/heart-brain.png"
          alt=""
          width={176}
          height={225}
          priority
          className="hidden xl:block absolute right-8 top-1/2 -translate-y-1/2 h-40 w-auto rounded-2xl shadow-[var(--shadow-md)]"
        />
      </div>

      {/* PRIORITIZED "WHAT SHOULD I DO NEXT?" CONTEXT BANNER */}
      {incompleteVisit && (
        <Card className="border-2 border-indigo-200 dark:border-indigo-900/60 bg-indigo-50/40 dark:bg-indigo-950/20 p-6 shadow-sm">
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              <div className="p-3 rounded-2xl bg-indigo-100 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300 shrink-0">
                <PlayCircle className="h-6 w-6" />
              </div>
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold uppercase tracking-wider text-indigo-700 dark:text-indigo-400">
                    What Should I Do Next? (Active Task)
                  </span>
                  <Badge variant="info" size="sm">
                    In Progress
                  </Badge>
                </div>
                <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100">
                  Continue Assessment for {CONDITION_LABELS[incompleteVisit.condition_type]}
                </h3>
                <p className="text-xs text-slate-500">
                  {RESUME_LABEL[incompleteVisit.status] || "Resume active visit steps"}
                </p>
              </div>
            </div>

            <Link href={getResumeHref(incompleteVisit.id, incompleteVisit.status, incompleteVisit.condition_type) || "/visits"}>
              <Button variant="primary" className="bg-indigo-600 hover:bg-indigo-700 text-white gap-2 shadow-sm whitespace-nowrap">
                <span>Continue Assessment</span>
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          </div>
        </Card>
      )}

      {/* TWO PRIMARY PATHWAYS (AUTHORITATIVE PRODUCT FLOW) */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
              Start Your Assessment
            </h2>
            <p className="text-xs text-slate-500">Select one of the two primary clinical pathways</p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* CARD 1: PATH A — I ALREADY HAVE TEST RESULTS */}
          <div className="group relative flex flex-col justify-between rounded-[var(--radius-lg)] border-2 border-teal-200/80 dark:border-teal-900/60 bg-white dark:bg-slate-900 p-8 shadow-sm hover:shadow-md hover:border-teal-500 dark:hover:border-teal-400 transition-all duration-200">
            <div className="space-y-4">
              <div className="inline-flex h-14 w-14 items-center justify-center rounded-2xl bg-teal-50 dark:bg-teal-950/60 text-teal-700 dark:text-teal-400 group-hover:bg-teal-600 group-hover:text-white transition-colors duration-200">
                <FileCheck className="h-7 w-7" />
              </div>
              <div className="space-y-1">
                <span className="text-xs font-bold uppercase tracking-wider text-teal-600 dark:text-teal-400">
                  Path A • Existing Diagnostic Data
                </span>
                <h3 className="text-xl font-bold text-slate-900 dark:text-slate-100">
                  I Already Have Test Results
                </h3>
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                Upload your medical reports or directly enter lab values (blood glucose, blood pressure, cholesterol, voice recordings) for validated AI interpretation.
              </p>
            </div>

            <div className="mt-8 pt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
              <span className="text-xs text-slate-500 font-medium">Estimated time: 2–3 mins</span>
              <Link href="/results">
                <Button
                  variant="primary"
                  className="gap-2 bg-teal-700 hover:bg-teal-800 text-white shadow-sm"
                >
                  <span>Review My Results</span>
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
            </div>
          </div>

          {/* CARD 2: PATH B — I DON'T KNOW WHAT DISEASE I MAY HAVE */}
          <div className="group relative flex flex-col justify-between rounded-[var(--radius-lg)] border-2 border-indigo-200/80 dark:border-indigo-900/60 bg-white dark:bg-slate-900 p-8 shadow-sm hover:shadow-md hover:border-indigo-500 dark:hover:border-indigo-400 transition-all duration-200">
            <div className="space-y-4">
              <div className="inline-flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-400 group-hover:bg-indigo-600 group-hover:text-white transition-colors duration-200">
                <Sparkles className="h-7 w-7" />
              </div>
              <div className="space-y-1">
                <span className="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
                  Path B • Guided Symptom Assessment
                </span>
                <h3 className="text-xl font-bold text-slate-900 dark:text-slate-100">
                  I Don&apos;t Know What Condition I May Have
                </h3>
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                Describe your symptoms to our health assessment assistant. Get structured follow-up questions and targeted diagnostic test recommendations.
              </p>

              <div className="space-y-1.5 pt-1">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                  Closest area of concern
                </span>
                <SegmentedControl
                  options={SYMPTOM_CONDITION_OPTIONS}
                  value={symptomCondition}
                  onChange={setSymptomCondition}
                />
              </div>
            </div>

            <div className="mt-8 pt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
              <span className="text-xs text-slate-500 font-medium">Estimated time: 3–5 mins</span>
              <Button
                onClick={() => handleStartSymptomAssessment(symptomCondition)}
                isLoading={isStarting}
                variant="outline"
                className="gap-2 border-indigo-300 dark:border-indigo-700 text-indigo-700 dark:text-indigo-300 hover:bg-indigo-50 dark:hover:bg-indigo-950/50"
              >
                <span>Start Symptom Assessment</span>
                <ArrowRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        </div>
      </section>

      {/* Secondary Dashboard Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Recent Visits Section */}
        <section className="lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-bold tracking-tight text-slate-900 dark:text-slate-100 flex items-center gap-2">
              <History className="h-5 w-5 text-teal-600" />
              <span>Recent Activity & Visits</span>
            </h3>
            <Link href="/visits">
              <Button variant="outline" size="sm" rightIcon={<ArrowRight className="h-3.5 w-3.5" />}>
                View Full Timeline
              </Button>
            </Link>
          </div>

          {recentVisits === null && (
            <div className="space-y-3">
              <Skeleton className="h-20 w-full" />
              <Skeleton className="h-20 w-full" />
            </div>
          )}

          {recentVisits !== null && recentVisits.length === 0 && (
            <Card>
              <CardContent className="p-6 text-center space-y-2">
                <p className="text-sm font-medium text-slate-700 dark:text-slate-300">
                  No previous diagnostic assessments
                </p>
                <p className="text-xs text-slate-500">
                  Select Path A or Path B above to start your first medical decision support assessment.
                </p>
              </CardContent>
            </Card>
          )}

          {recentVisits !== null && recentVisits.length > 0 && (
            <div className="space-y-3">
              {recentVisits.map((visit) => {
                const resumeHref = getResumeHref(visit.id, visit.status, visit.condition_type);
                return (
                  <Link key={visit.id} href={resumeHref || `/visits`}>
                    <Card className="hover:border-teal-500/80 transition-all duration-150 cursor-pointer">
                      <CardContent className="p-4 flex items-center justify-between gap-4">
                        <div className="flex items-center gap-4">
                          <div className="p-3 rounded-xl bg-teal-50 dark:bg-teal-950/60 text-teal-700 dark:text-teal-300 shrink-0">
                            <Activity className="h-5 w-5" />
                          </div>
                          <div className="space-y-0.5">
                            <div className="flex items-center gap-2">
                              <h4 className="text-sm font-bold text-slate-900 dark:text-slate-100">
                                {CONDITION_LABELS[visit.condition_type] ?? visit.condition_type}
                              </h4>
                              {visit.requires_professional_review && (
                                <Badge variant="warning" size="sm">Review Recommended</Badge>
                              )}
                            </div>
                            <p className="text-xs text-slate-500">
                              {new Date(visit.created_at).toLocaleDateString(undefined, {
                                month: "short",
                                day: "numeric",
                                year: "numeric",
                              })}
                              {" • "}
                              {RESUME_LABEL[visit.status] ?? visit.status}
                              {visit.latest_prediction &&
                                ` • ${predictionLabel(visit.latest_prediction.predicted_class)} (${
                                  CONFIDENCE_LABEL_TEXT[visit.latest_prediction.confidence_label] ??
                                  visit.latest_prediction.confidence_label
                                })`}
                            </p>
                          </div>
                        </div>
                        <ArrowRight className="h-4 w-4 text-slate-400 shrink-0" />
                      </CardContent>
                    </Card>
                  </Link>
                );
              })}
            </div>
          )}
        </section>

        {/* Doctor & Appointment Quick Widget */}
        <section className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-bold tracking-tight text-slate-900 dark:text-slate-100 flex items-center gap-2">
              <Stethoscope className="h-5 w-5 text-teal-600" />
              <span>Specialist Access</span>
            </h3>
          </div>

          <Card className="border-teal-100 dark:border-teal-900/40 bg-gradient-to-br from-white to-teal-50/30 dark:from-slate-900 dark:to-slate-900">
            <CardContent className="p-6 space-y-4">
              <div className="flex items-start gap-3">
                <div className="p-2 rounded-lg bg-teal-100 dark:bg-teal-950 text-teal-700 dark:text-teal-300 shrink-0">
                  <Calendar className="h-5 w-5" />
                </div>
                <div>
                  <h4 className="text-sm font-bold text-slate-900 dark:text-slate-100">
                    Book Specialist Review
                  </h4>
                  <p className="text-xs text-slate-500 mt-1 leading-relaxed">
                    Connect with qualified cardiologists, endocrinologists, and neurologists to review your AI assessment.
                  </p>
                </div>
              </div>

              <Link href="/doctors" className="block w-full">
                <Button variant="outline" className="w-full text-xs gap-2">
                  <span>Browse Doctor Directory</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </Button>
              </Link>
            </CardContent>
          </Card>

          {/* Quick System Health Card */}
          <SystemStatusCard />
        </section>
      </div>
    </div>
  );
}
