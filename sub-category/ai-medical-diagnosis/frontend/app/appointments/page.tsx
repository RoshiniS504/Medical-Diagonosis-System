"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { Calendar, Clock, Stethoscope, Building, XCircle, ArrowLeft, CheckCircle2 } from "lucide-react";

import { listAppointments, cancelAppointment } from "@/lib/appointments";
import type { AppointmentOut } from "@/types/appointment";

import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { Skeleton } from "@/components/ui/Skeleton";
import { ConfirmationDialog } from "@/components/ui/ConfirmationDialog";

function AppointmentsPageInner() {
  const searchParams = useSearchParams();
  const bookingSuccess = searchParams.get("booking_success");

  const [appointments, setAppointments] = useState<AppointmentOut[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [cancellingId, setCancellingId] = useState<string | null>(null);
  const [isCancelling, setIsCancelling] = useState(false);

  useEffect(() => {
    setIsLoading(true);
    listAppointments()
      .then(setAppointments)
      .catch(() => setError("Could not load your appointments."))
      .finally(() => setIsLoading(false));
  }, []);

  async function handleConfirmCancel() {
    if (!cancellingId) return;
    setIsCancelling(true);
    try {
      await cancelAppointment(cancellingId);
      setAppointments((prev) =>
        (prev ?? []).map((app) =>
          app.id === cancellingId ? { ...app, status: "cancelled" } : app
        )
      );
      setCancellingId(null);
    } catch {
      setError("Could not cancel appointment.");
    } finally {
      setIsCancelling(false);
    }
  }

  return (
    <div className="space-y-8 max-w-5xl mx-auto pb-12">
      {/* Header */}
      <div className="space-y-2 border-b border-[hsl(var(--border))] pb-5">
        <div className="flex items-center gap-2">
          <Badge variant="outline" className="bg-teal-50 text-teal-700 dark:bg-teal-950 dark:text-teal-300">
            Patient Consultations
          </Badge>
        </div>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
          My Appointments
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
          Manage your scheduled consultations with healthcare specialists.
        </p>
      </div>

      {bookingSuccess && (
        <Alert variant="success" title="Appointment Booked Successfully">
          Your consultation request has been confirmed. View details below.
        </Alert>
      )}

      {error && <Alert variant="danger" title="Appointment Error">{error}</Alert>}

      {isLoading ? (
        <div className="space-y-4">
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-32 w-full" />
        </div>
      ) : (appointments ?? []).length === 0 ? (
        <EmptyState
          title="No Scheduled Appointments"
          description="You currently have no upcoming or past doctor consultations."
          icon={Calendar}
          imageSrc="/images/empty-state-no-results.png"
          actionLabel="Book a Specialist"
          onAction={() => window.location.href = "/doctors"}
        />
      ) : (
        <div className="space-y-4">
          {(appointments ?? []).map((app) => {
            const scheduledDate = new Date(app.scheduled_at);
            const isCancelled = app.status === "cancelled";
            const isCompleted = app.status === "completed";

            return (
              <Card key={app.id} className={isCancelled ? "opacity-65" : ""}>
                <CardContent className="p-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6">
                  <div className="flex items-start gap-4">
                    <div className={`p-3.5 rounded-2xl shrink-0 ${isCancelled ? "bg-slate-100 text-slate-400" : "bg-teal-50 text-teal-700 dark:bg-teal-950 dark:text-teal-300"}`}>
                      <Stethoscope className="h-6 w-6" />
                    </div>
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">
                          {app.doctor_name || "Specialist Consultation"}
                        </h3>
                        <Badge
                          variant={isCancelled ? "secondary" : isCompleted ? "success" : "info"}
                          size="sm"
                          className="capitalize"
                        >
                          {app.status}
                        </Badge>
                      </div>

                      <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500 pt-1">
                        <span className="flex items-center gap-1.5 font-semibold text-slate-700 dark:text-slate-300">
                          <Calendar className="h-3.5 w-3.5 text-teal-600" />
                          {scheduledDate.toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric", year: "numeric" })}
                        </span>
                        <span className="flex items-center gap-1.5 font-semibold text-slate-700 dark:text-slate-300">
                          <Clock className="h-3.5 w-3.5 text-teal-600" />
                          {scheduledDate.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                        </span>
                      </div>

                      {app.notes && (
                        <p className="text-xs text-slate-500 pt-1 italic">
                          &ldquo;{app.notes}&rdquo;
                        </p>
                      )}
                    </div>
                  </div>

                  {!isCancelled && !isCompleted && (
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setCancellingId(app.id)}
                      className="text-rose-600 border-rose-200 hover:bg-rose-50 dark:hover:bg-rose-950/40 shrink-0"
                    >
                      Cancel Appointment
                    </Button>
                  )}
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {/* Confirmation Dialog for Cancellation */}
      <ConfirmationDialog
        open={Boolean(cancellingId)}
        onCancel={() => setCancellingId(null)}
        onConfirm={handleConfirmCancel}
        title="Cancel Appointment"
        description="Are you sure you want to cancel this scheduled specialist appointment?"
        confirmLabel="Yes, Cancel Appointment"
        destructive
        isLoading={isCancelling}
      />
    </div>
  );
}

export default function AppointmentsPage() {
  return (
    <Suspense fallback={<div className="p-8 text-slate-500">Loading appointments…</div>}>
      <AppointmentsPageInner />
    </Suspense>
  );
}
