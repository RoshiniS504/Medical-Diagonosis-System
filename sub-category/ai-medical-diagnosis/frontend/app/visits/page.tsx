"use client";

import React, { useEffect, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  History,
  Activity,
  Calendar,
  ArrowRight,
  ArrowLeft,
  GitCompare,
  Search,
  X,
  Ban,
} from "lucide-react";

import { ApiError } from "@/lib/api";
import { getToken } from "@/lib/auth";
import { CONFIDENCE_LABEL_TEXT, predictionLabel, RISK_LEVEL_TEXT } from "@/lib/predictionLabels";
import { cancelVisit, listVisits } from "@/lib/visits";
import { getResumeHref, RESUME_LABEL } from "@/lib/visitResume";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";
import { ConfirmationDialog } from "@/components/ui/ConfirmationDialog";
import { Skeleton } from "@/components/ui/Skeleton";
import type { ConditionType } from "@/types/symptom";
import type { VisitListItem, VisitListResponse, VisitSort } from "@/types/visit";

// A visit can only be cancelled before it has a prediction — the backend
// rejects it with 409 VISIT_ALREADY_PREDICTED otherwise, so the option is
// hidden rather than shown-then-failing (§18: "never show a button unless
// the backend supports it").
const CANCELLABLE_STATUSES = new Set(["draft", "data_collection", "ready_for_prediction"]);

const CONDITION_LABELS: Record<ConditionType, string> = {
  heart_disease: "Heart Disease",
  diabetes: "Diabetes Mellitus",
  parkinsons: "Parkinson's (Voice)",
};

const PAGE_SIZE = 10;

const selectClassName =
  "h-9 rounded-[var(--radius)] border border-[hsl(var(--border))] bg-white dark:bg-slate-900 px-2.5 text-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--primary))]";

function riskBadgeVariant(riskLevel: string | null): "success" | "warning" | "danger" | "secondary" {
  if (riskLevel === "LOW") return "success";
  if (riskLevel === "MODERATE") return "warning";
  if (riskLevel === "HIGH") return "danger";
  return "secondary";
}

export default function VisitsPage() {
  const router = useRouter();

  const [data, setData] = useState<VisitListResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const [conditionType, setConditionType] = useState("");
  const [riskLevel, setRiskLevel] = useState("");
  const [confidenceLabel, setConfidenceLabel] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [sort, setSort] = useState<VisitSort>("created_at_desc");
  const [page, setPage] = useState(1);

  const [selected, setSelected] = useState<string[]>([]);
  const [cancellingVisit, setCancellingVisit] = useState<VisitListItem | null>(null);
  const [isCancelling, setIsCancelling] = useState(false);
  const [cancelError, setCancelError] = useState<string | null>(null);

  // Debounce free-text search so it doesn't fire a request per keystroke.
  useEffect(() => {
    const timer = setTimeout(() => setSearch(searchInput.trim()), 400);
    return () => clearTimeout(timer);
  }, [searchInput]);

  // Any filter change resets back to page 1 — a stale page number past the
  // new, smaller result set would otherwise silently render nothing.
  useEffect(() => {
    setPage(1);
  }, [conditionType, riskLevel, confidenceLabel, dateFrom, dateTo, search, sort]);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }

    setIsLoading(true);
    listVisits({
      condition_type: (conditionType || undefined) as ConditionType | undefined,
      risk_level: riskLevel || undefined,
      confidence_label: confidenceLabel || undefined,
      date_from: dateFrom || undefined,
      date_to: dateTo || undefined,
      search: search || undefined,
      sort,
      page,
      page_size: PAGE_SIZE,
    })
      .then(setData)
      .catch((err) => {
        setError(err instanceof ApiError ? err.message : "Could not load clinical visits history.");
      })
      .finally(() => setIsLoading(false));
  }, [router, conditionType, riskLevel, confidenceLabel, dateFrom, dateTo, search, sort, page]);

  function toggleSelected(visitId: string) {
    setSelected((prev) => {
      if (prev.includes(visitId)) return prev.filter((id) => id !== visitId);
      if (prev.length >= 2) return [prev[1], visitId]; // keep only the 2 most recently picked
      return [...prev, visitId];
    });
  }

  async function handleConfirmCancel() {
    if (!cancellingVisit) return;
    setIsCancelling(true);
    setCancelError(null);
    try {
      await cancelVisit(cancellingVisit.id);
      // Reflect the new status locally rather than refetching the whole
      // list — the visit's own row is the only thing that changed.
      setData((prev) =>
        prev
          ? {
              ...prev,
              items: prev.items.map((v) =>
                v.id === cancellingVisit.id ? { ...v, status: "cancelled" } : v
              ),
            }
          : prev
      );
      setCancellingVisit(null);
    } catch (err) {
      setCancelError(
        err instanceof ApiError ? err.message : "Could not cancel this assessment. Please try again."
      );
    } finally {
      setIsCancelling(false);
    }
  }

  function clearFilters() {
    setConditionType("");
    setRiskLevel("");
    setConfidenceLabel("");
    setDateFrom("");
    setDateTo("");
    setSearchInput("");
  }

  const hasActiveFilters = Boolean(
    conditionType || riskLevel || confidenceLabel || dateFrom || dateTo || searchInput
  );

  if (error) {
    return (
      <div className="space-y-4 max-w-2xl mx-auto py-12">
        <Alert variant="danger" title="Visits Error">{error}</Alert>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-4xl mx-auto pb-24">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[hsl(var(--border))] pb-4">
        <div>
          <h1 className="text-2xl font-bold text-[hsl(var(--foreground))]">Clinical Visit History</h1>
          <p className="text-sm text-[hsl(var(--muted))]">
            Complete record of your past assessments, symptom captures, and decision-support evaluations.
          </p>
        </div>
        <Image
          src="/images/visit-history-infographic.jpg"
          alt=""
          width={240}
          height={160}
          className="hidden md:block h-28 w-auto shrink-0 rounded-2xl object-cover shadow-sm"
        />
        <Link href="/dashboard">
          <Button variant="primary" size="sm">
            Start New Assessment
          </Button>
        </Link>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4 space-y-3">
          <div className="flex items-center gap-2">
            <Search className="h-4 w-4 text-[hsl(var(--muted))]" />
            <input
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Search by condition, prediction, or symptom…"
              className="flex-1 h-9 rounded-[var(--radius)] border border-[hsl(var(--border))] bg-white dark:bg-slate-900 px-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--primary))]"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <select value={conditionType} onChange={(e) => setConditionType(e.target.value)} className={selectClassName}>
              <option value="">All conditions</option>
              <option value="heart_disease">Heart Disease</option>
              <option value="diabetes">Diabetes</option>
              <option value="parkinsons">Parkinson&apos;s</option>
            </select>

            <select value={riskLevel} onChange={(e) => setRiskLevel(e.target.value)} className={selectClassName}>
              <option value="">Any risk level</option>
              <option value="LOW">Low risk</option>
              <option value="MODERATE">Moderate risk</option>
              <option value="HIGH">High risk</option>
              <option value="UNCERTAIN">Uncertain risk</option>
            </select>

            <select
              value={confidenceLabel}
              onChange={(e) => setConfidenceLabel(e.target.value)}
              className={selectClassName}
            >
              <option value="">Any confidence</option>
              <option value="HIGH">High confidence</option>
              <option value="MODERATE">Moderate confidence</option>
              <option value="LOW">Low confidence</option>
              <option value="INSUFFICIENT_INFORMATION">Insufficient information</option>
            </select>

            <input
              type="date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              className={selectClassName}
              aria-label="From date"
            />
            <span className="text-xs text-[hsl(var(--muted))]">to</span>
            <input
              type="date"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
              className={selectClassName}
              aria-label="To date"
            />

            <select
              value={sort}
              onChange={(e) => setSort(e.target.value as VisitSort)}
              className={selectClassName}
            >
              <option value="created_at_desc">Newest first</option>
              <option value="created_at_asc">Oldest first</option>
            </select>

            {hasActiveFilters && (
              <Button variant="ghost" size="sm" onClick={clearFilters} leftIcon={<X className="h-3.5 w-3.5" />}>
                Clear filters
              </Button>
            )}
          </div>
        </CardContent>
      </Card>

      {isLoading && (
        <div className="space-y-4">
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-24 w-full" />
        </div>
      )}

      {!isLoading && data && data.items.length === 0 && (
        <Card className="text-center p-8 space-y-3">
          <History className="h-10 w-10 text-[hsl(var(--muted))] mx-auto" />
          <h3 className="text-base font-bold">No Visits Found</h3>
          <p className="text-xs text-[hsl(var(--muted))] max-w-md mx-auto">
            {hasActiveFilters || search
              ? "No visits match the current filters."
              : "You haven't created any assessment visits yet. Return to the dashboard to start one."}
          </p>
          {!hasActiveFilters && !search && (
            <Link href="/dashboard">
              <Button variant="outline" size="sm">Go to Dashboard</Button>
            </Link>
          )}
        </Card>
      )}

      {!isLoading && data && data.items.length > 0 && (
        <div className="space-y-4">
          {data.items.map((visit: VisitListItem) => {
            const isSelected = selected.includes(visit.id);
            return (
              <Card
                key={visit.id}
                className={`transition-colors ${isSelected ? "border-[hsl(var(--primary))] ring-1 ring-[hsl(var(--primary))]" : "hover:border-[hsl(var(--primary))]"}`}
              >
                <CardContent className="p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                  <div className="flex items-start gap-3">
                    <input
                      type="checkbox"
                      checked={isSelected}
                      onChange={() => toggleSelected(visit.id)}
                      className="mt-1.5 h-4 w-4 accent-[hsl(var(--primary))]"
                      aria-label={`Select visit ${visit.id.substring(0, 8)} for comparison`}
                    />
                    <div className="space-y-1.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <Activity className="h-4 w-4 text-[hsl(var(--primary))]" />
                        <span className="font-bold text-base text-[hsl(var(--foreground))]">
                          {CONDITION_LABELS[visit.condition_type] ?? visit.condition_type}
                        </span>
                        {visit.requires_professional_review && (
                          <Badge variant="warning" size="sm">Review Recommended</Badge>
                        )}
                        {visit.latest_prediction?.risk_level && (
                          <Badge variant={riskBadgeVariant(visit.latest_prediction.risk_level)} size="sm">
                            {RISK_LEVEL_TEXT[visit.latest_prediction.risk_level] ?? visit.latest_prediction.risk_level}
                          </Badge>
                        )}
                      </div>
                      <div className="flex items-center gap-2 text-xs text-[hsl(var(--muted))]">
                        <Calendar className="h-3.5 w-3.5" />
                        <span>{new Date(visit.created_at).toLocaleDateString()}</span>
                        <span>•</span>
                        <span className="font-mono">{visit.id.substring(0, 8)}…</span>
                      </div>
                      {visit.latest_prediction ? (
                        <p className="text-xs text-[hsl(var(--muted))]">
                          {predictionLabel(visit.latest_prediction.predicted_class)} —{" "}
                          {Math.round(visit.latest_prediction.probability * 100)}% (
                          {CONFIDENCE_LABEL_TEXT[visit.latest_prediction.confidence_label] ??
                            visit.latest_prediction.confidence_label}
                          )
                        </p>
                      ) : (
                        <p className="text-xs text-[hsl(var(--muted))]">No prediction generated yet.</p>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    {(() => {
                      const href = getResumeHref(visit.id, visit.status, visit.condition_type);
                      return href ? (
                        <Link href={href}>
                          <Button variant="outline" size="sm" rightIcon={<ArrowRight className="h-4 w-4" />}>
                            {RESUME_LABEL[visit.status] ?? "Continue Visit"}
                          </Button>
                        </Link>
                      ) : (
                        <Badge variant="secondary" size="sm">
                          {RESUME_LABEL[visit.status] ?? visit.status}
                        </Badge>
                      );
                    })()}
                    {CANCELLABLE_STATUSES.has(visit.status) && (
                      <Button
                        variant="ghost"
                        size="sm"
                        aria-label="Cancel this assessment"
                        title="Cancel this assessment"
                        onClick={() => {
                          setCancelError(null);
                          setCancellingVisit(visit);
                        }}
                      >
                        <Ban className="h-4 w-4 text-[hsl(var(--muted))]" />
                      </Button>
                    )}
                  </div>
                </CardContent>
              </Card>
            );
          })}

          {/* Pagination */}
          {data.total_pages > 1 && (
            <div className="flex items-center justify-between pt-2">
              <Button
                variant="outline"
                size="sm"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                leftIcon={<ArrowLeft className="h-4 w-4" />}
              >
                Previous
              </Button>
              <span className="text-xs text-[hsl(var(--muted))]">
                Page {data.page} of {data.total_pages} ({data.total} visit{data.total === 1 ? "" : "s"})
              </span>
              <Button
                variant="outline"
                size="sm"
                disabled={page >= data.total_pages}
                onClick={() => setPage((p) => Math.min(data.total_pages, p + 1))}
                rightIcon={<ArrowRight className="h-4 w-4" />}
              >
                Next
              </Button>
            </div>
          )}
        </div>
      )}

      {/* Floating compare bar */}
      {selected.length > 0 && (
        <div className="fixed bottom-4 left-1/2 -translate-x-1/2 z-10">
          <Card className="shadow-lg border-[hsl(var(--primary))]">
            <CardContent className="p-3 flex items-center gap-3">
              <span className="text-xs text-[hsl(var(--foreground))]">
                {selected.length} of 2 visits selected for comparison
              </span>
              {selected.length === 2 ? (
                <Link href={`/visits/compare?a=${selected[0]}&b=${selected[1]}`}>
                  <Button variant="primary" size="sm" leftIcon={<GitCompare className="h-4 w-4" />}>
                    Compare
                  </Button>
                </Link>
              ) : (
                <Button variant="outline" size="sm" disabled leftIcon={<GitCompare className="h-4 w-4" />}>
                  Select one more
                </Button>
              )}
              <Button variant="ghost" size="sm" onClick={() => setSelected([])}>
                Clear
              </Button>
            </CardContent>
          </Card>
        </div>
      )}

      <ConfirmationDialog
        open={cancellingVisit !== null}
        title="Cancel this assessment?"
        description={
          cancellingVisit
            ? `This will end the ${
                CONDITION_LABELS[cancellingVisit.condition_type] ?? cancellingVisit.condition_type
              } assessment started on ${new Date(cancellingVisit.created_at).toLocaleDateString()}. Any symptoms and data already entered stay in your visit history, but you won't be able to continue or run a prediction for it.`
            : ""
        }
        confirmLabel="Cancel Assessment"
        cancelLabel="Keep Assessment"
        destructive
        isLoading={isCancelling}
        error={cancelError}
        onConfirm={handleConfirmCancel}
        onCancel={() => setCancellingVisit(null)}
      />
    </div>
  );
}
