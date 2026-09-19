"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Stethoscope, Calendar, Clock, User, ArrowRight, Activity, FileText, CheckCircle2, ShieldAlert, Gauge } from "lucide-react";

import { getMyDoctorProfile, listMyAppointments } from "@/lib/doctorPortal";
import type { AppointmentOut } from "@/types/appointment";
import type { DoctorOut } from "@/types/doctor";

import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card";
import { HeroPattern } from "@/components/ui/HeroPattern";
import { Skeleton } from "@/components/ui/Skeleton";

export default function DoctorDashboardPage() {
  const [profile, setProfile] = useState<DoctorOut | null>(null);
  const [appointments, setAppointments] = useState<AppointmentOut[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    setIsLoading(true);
    Promise.all([
      getMyDoctorProfile(),
      listMyAppointments(),
    ])
      .then(([doc, apps]) => {
        setProfile(doc);
        setAppointments(apps);
      })
      .catch(() => {
        setError("Could not load doctor portal data. Please verify practitioner session credentials.");
      })
      .finally(() => setIsLoading(false));
  }, []);

  if (isLoading) {
    return (
      <div className="space-y-6 max-w-6xl mx-auto py-8">
        <Skeleton className="h-12 w-1/2" />
        <Skeleton className="h-48 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (error || !profile) {
    return (
      <div className="space-y-4 max-w-2xl mx-auto py-12">
        <Alert variant="danger" title="Clinical Access Error">
          {error || "Doctor profile not loaded."}
        </Alert>
        <Link href="/login">
          <Button variant="outline">Sign In with Practitioner Account</Button>
        </Link>
      </div>
    );
  }

  const upcomingAppointments = (appointments ?? []).filter((a) => a.status === "scheduled");

  return (
    <div className="space-y-8 max-w-6xl mx-auto pb-12">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-[var(--radius-lg)] border border-blue-200 dark:border-blue-900/40 bg-gradient-to-br from-blue-50/80 via-white to-sky-50/50 dark:from-slate-900 dark:to-blue-950/30 p-8 shadow-sm">
        <HeroPattern accent="blue" />
        <div className="relative z-10 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="space-y-2">
            <Badge variant="outline" className="bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300">
              Practitioner Clinical Portal
            </Badge>
            <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
              Welcome, Dr. {profile.full_name}
            </h1>
            <p className="text-sm text-slate-600 dark:text-slate-400 capitalize">
              {profile.specialty.replace("_", " ")} • {profile.hospital_affiliation || "Clinical Practice"}
            </p>
          </div>

          <div className="flex items-center gap-3">
            <Link href="/doctor/model-audit">
              <Button variant="outline" className="gap-2">
                <Gauge className="h-4 w-4" />
                <span>Model Accuracy Audit</span>
              </Button>
            </Link>
            <Link href="/doctor/appointments">
              <Button variant="primary" className="bg-blue-600 hover:bg-blue-700 text-white gap-2">
                <Calendar className="h-4 w-4" />
                <span>View Full Schedule</span>
              </Button>
            </Link>
          </div>
        </div>
      </div>

      {/* Clinical Metrics Summary */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
        <Card className="p-6 border-blue-100 dark:border-blue-900/40">
          <div className="flex items-center gap-4">
            <div className="p-3 rounded-2xl bg-blue-50 dark:bg-blue-950/60 text-blue-600 dark:text-blue-400">
              <Calendar className="h-6 w-6" />
            </div>
            <div>
              <p className="text-xs font-semibold text-slate-500">Upcoming Appointments</p>
              <h3 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
                {upcomingAppointments.length}
              </h3>
            </div>
          </div>
        </Card>

        <Card className="p-6 border-blue-100 dark:border-blue-900/40">
          <div className="flex items-center gap-4">
            <div className="p-3 rounded-2xl bg-teal-50 dark:bg-teal-950/60 text-teal-600 dark:text-teal-400">
              <User className="h-6 w-6" />
            </div>
            <div>
              <p className="text-xs font-semibold text-slate-500">Total Consultations</p>
              <h3 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
                {(appointments ?? []).length}
              </h3>
            </div>
          </div>
        </Card>

        <Card className="p-6 border-blue-100 dark:border-blue-900/40">
          <div className="flex items-center gap-4">
            <div className="p-3 rounded-2xl bg-amber-50 dark:bg-amber-950/60 text-amber-600 dark:text-amber-400">
              <ShieldAlert className="h-6 w-6" />
            </div>
            <div>
              <p className="text-xs font-semibold text-slate-500">Pending Reviews</p>
              <h3 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
                {upcomingAppointments.length}
              </h3>
            </div>
          </div>
        </Card>
      </div>

      {/* Today's / Upcoming Patient Queue */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
            <Stethoscope className="h-5 w-5 text-blue-600" />
            <span>Scheduled Patient Consultations</span>
          </h2>
        </div>

        {(appointments ?? []).length === 0 ? (
          <Card className="p-8 text-center text-slate-500">
            No patient appointments scheduled.
          </Card>
        ) : (
          <div className="space-y-3">
            {(appointments ?? []).map((app) => {
              const scheduledDate = new Date(app.scheduled_at);
              return (
                <Card key={app.id} className="hover:border-blue-500/80 transition-all duration-150">
                  <CardContent className="p-5 flex items-center justify-between gap-4">
                    <div className="flex items-center gap-4">
                      <div className="p-3 rounded-2xl bg-blue-50 dark:bg-blue-950/60 text-blue-600 dark:text-blue-400 shrink-0">
                        <User className="h-5 w-5" />
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <h4 className="text-sm font-bold text-slate-900 dark:text-slate-100">
                            Patient ID: {app.patient_id?.slice(0, 8) || "Confidential"}
                          </h4>
                          <Badge variant={app.status === "scheduled" ? "info" : "secondary"} size="sm" className="capitalize">
                            {app.status}
                          </Badge>
                        </div>
                        <p className="text-xs text-slate-500 mt-0.5">
                          {scheduledDate.toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" })}
                          {" at "}
                          {scheduledDate.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                          {app.notes && ` • "${app.notes}"`}
                        </p>
                      </div>
                    </div>

                    <Link href={`/doctor/patients/${app.id}`}>
                      <Button variant="primary" size="sm" className="bg-blue-600 hover:bg-blue-700 text-white gap-2">
                        <span>Review Clinical Case</span>
                        <ArrowRight className="h-3.5 w-3.5" />
                      </Button>
                    </Link>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
