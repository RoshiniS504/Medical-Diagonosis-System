"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Stethoscope, Calendar, Clock, MapPin, Building, ShieldCheck, ArrowRight, ArrowLeft, CheckCircle2 } from "lucide-react";

import { getDoctor, getDoctorAvailability } from "@/lib/doctors";
import { bookAppointment } from "@/lib/appointments";
import type { AppointmentSlotOut, DoctorOut } from "@/types/doctor";

import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card";
import { HeroPattern } from "@/components/ui/HeroPattern";
import { Skeleton } from "@/components/ui/Skeleton";

export default function DoctorDetailPage() {
  const params = useParams();
  const router = useRouter();
  const doctorId = params.id as string;

  const [doctor, setDoctor] = useState<DoctorOut | null>(null);
  const [slots, setSlots] = useState<AppointmentSlotOut[]>([]);
  const [selectedSlot, setSelectedSlot] = useState<AppointmentSlotOut | null>(null);
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isBooking, setIsBooking] = useState(false);

  useEffect(() => {
    if (!doctorId) return;
    setIsLoading(true);
    Promise.all([
      getDoctor(doctorId),
      getDoctorAvailability(doctorId),
    ])
      .then(([doc, availableSlots]) => {
        setDoctor(doc);
        setSlots(availableSlots);
      })
      .catch(() => setError("Could not load specialist profile or availability."))
      .finally(() => setIsLoading(false));
  }, [doctorId]);

  async function handleBook() {
    if (!selectedSlot) return;
    setIsBooking(true);
    setError(null);
    try {
      await bookAppointment({
        doctor_id: doctorId,
        scheduled_at: selectedSlot.start_time,
        notes: notes.trim() || undefined,
      });
      router.push("/appointments?booking_success=true");
    } catch (err) {
      setError("Could not book appointment. Slot may no longer be available.");
    } finally {
      setIsBooking(false);
    }
  }

  if (isLoading) {
    return (
      <div className="space-y-6 max-w-4xl mx-auto py-8">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-48 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (error || !doctor) {
    return (
      <div className="space-y-4 max-w-2xl mx-auto py-12">
        <Alert variant="danger" title="Specialist Profile Error">
          {error || "Doctor not found."}
        </Alert>
        <Link href="/doctors">
          <Button variant="outline" leftIcon={<ArrowLeft className="h-4 w-4" />}>
            Back to Directory
          </Button>
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-8 max-w-4xl mx-auto pb-12">
      {/* Back Link */}
      <Link href="/doctors" className="inline-flex items-center gap-2 text-xs font-semibold text-teal-700 dark:text-teal-400 hover:underline">
        <ArrowLeft className="h-3.5 w-3.5" />
        <span>Back to Specialist Directory</span>
      </Link>

      {/* Doctor Header Banner */}
      <Card className="relative overflow-hidden p-8 border-teal-100 dark:border-teal-900/40 bg-gradient-to-br from-white via-teal-50/20 to-sky-50/20 dark:from-slate-900 dark:to-slate-900">
        <HeroPattern accent="teal" />
        <div className="relative z-10 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6">
          <div className="flex items-center gap-5">
            <div className="h-20 w-20 rounded-3xl bg-teal-100 dark:bg-teal-950 text-teal-700 dark:text-teal-300 flex items-center justify-center font-bold text-2xl border border-teal-200 dark:border-teal-800 shadow-sm shrink-0">
              {doctor.full_name.split(" ").map((n) => n[0]).join("")}
            </div>
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">{doctor.full_name}</h1>
                <Badge variant="success" size="sm">Licensed</Badge>
              </div>
              <p className="text-sm font-semibold text-teal-700 dark:text-teal-400 capitalize">
                {doctor.specialty.replace("_", " ")}
              </p>
              {doctor.hospital_affiliation && (
                <p className="text-xs text-slate-500 flex items-center gap-1.5 pt-1">
                  <Building className="h-3.5 w-3.5 text-slate-400" />
                  <span>{doctor.hospital_affiliation}</span>
                </p>
              )}
            </div>
          </div>

          <div className="flex flex-col items-end text-xs text-slate-500">
            <div className="flex items-center gap-1 font-semibold text-slate-700 dark:text-slate-300">
              <ShieldCheck className="h-4 w-4 text-teal-600" />
              <span>{doctor.years_experience ?? 10}+ Years Experience</span>
            </div>
          </div>
        </div>
      </Card>

      {/* Appointment Slot Booking Section */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Calendar className="h-5 w-5 text-teal-600" />
            <span>Select Available Appointment Slot</span>
          </CardTitle>
          <CardDescription>
            Choose a date and time slot for your consultation review.
          </CardDescription>
        </CardHeader>

        <CardContent className="space-y-6">
          {slots.length === 0 ? (
            <Alert variant="info" title="No Appointment Slots Available">
              Dr. {doctor.full_name} currently has no open consultation slots listed. Please check back later or select another specialist.
            </Alert>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
              {slots.map((slot) => {
                const isSelected = selectedSlot?.start_time === slot.start_time;
                const startDate = new Date(slot.start_time);
                return (
                  <button
                    key={slot.start_time}
                    type="button"
                    onClick={() => setSelectedSlot(slot)}
                    className={`p-4 rounded-xl border text-left transition-all duration-150 ${
                      isSelected
                        ? "border-teal-600 bg-teal-50 dark:bg-teal-950/60 ring-2 ring-teal-600/30"
                        : "border-slate-200 dark:border-slate-800 hover:border-teal-300"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-slate-900 dark:text-slate-100">
                        {startDate.toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" })}
                      </span>
                      {isSelected && <CheckCircle2 className="h-4 w-4 text-teal-600" />}
                    </div>
                    <p className="text-sm font-semibold text-teal-700 dark:text-teal-400 mt-1 flex items-center gap-1">
                      <Clock className="h-3.5 w-3.5" />
                      <span>
                        {startDate.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                      </span>
                    </p>
                  </button>
                );
              })}
            </div>
          )}

          {selectedSlot && (
            <div className="space-y-4 pt-4 border-t border-slate-100 dark:border-slate-800">
              <div>
                <label className="text-xs font-bold text-slate-700 dark:text-slate-300 mb-1 block">
                  Consultation Notes / Reason for Visit (Optional)
                </label>
                <textarea
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  rows={3}
                  placeholder="Describe your concerns or mention your AI assessment visit..."
                  className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600"
                />
              </div>

              {error && <Alert variant="danger" title="Booking Failed">{error}</Alert>}

              <div className="flex justify-end">
                <Button
                  variant="primary"
                  onClick={handleBook}
                  isLoading={isBooking}
                  className="bg-teal-700 hover:bg-teal-800 text-white gap-2"
                >
                  <span>Confirm & Book Appointment</span>
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
