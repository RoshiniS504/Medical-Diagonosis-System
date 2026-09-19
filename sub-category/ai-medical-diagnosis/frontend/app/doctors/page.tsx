"use client";

import Image from "next/image";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Stethoscope, Calendar, MapPin, Building, Star, Search, ArrowRight, ShieldCheck } from "lucide-react";

import { listDoctors } from "@/lib/doctors";
import type { DoctorOut } from "@/types/doctor";

import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { Input } from "@/components/ui/Input";
import { Skeleton } from "@/components/ui/Skeleton";

const SPECIALTY_OPTIONS = [
  { label: "All Specialties", slug: "" },
  { label: "Cardiology", slug: "cardiology" },
  { label: "Endocrinology", slug: "endocrinology" },
  { label: "Neurology", slug: "neurology" },
  { label: "General Practice", slug: "general_practice" },
];

export default function DoctorDirectoryPage() {
  const [doctors, setDoctors] = useState<DoctorOut[] | null>(null);
  const [selectedSpecialty, setSelectedSpecialty] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    setIsLoading(true);
    listDoctors(selectedSpecialty || undefined)
      .then(setDoctors)
      .catch(() => setError("Could not load specialist directory. Please try again."))
      .finally(() => setIsLoading(false));
  }, [selectedSpecialty]);

  const filteredDoctors = (doctors ?? []).filter((doc) =>
    doc.full_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    doc.specialty.toLowerCase().includes(searchQuery.toLowerCase()) ||
    (doc.hospital_affiliation && doc.hospital_affiliation.toLowerCase().includes(searchQuery.toLowerCase()))
  );

  return (
    <div className="space-y-8 max-w-6xl mx-auto pb-12">
      {/* Header */}
      <div className="flex items-center gap-6 border-b border-[hsl(var(--border))] pb-5">
        <div className="space-y-2 flex-1">
          <div className="flex items-center gap-2">
            <Badge variant="outline" className="bg-teal-50 text-teal-700 dark:bg-teal-950 dark:text-teal-300">
              Professional Healthcare Directory
            </Badge>
          </div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            Specialist & Physician Directory
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400 max-w-3xl leading-relaxed">
            Book consultations with licensed healthcare professionals to review your AI-assisted assessment, confirm diagnostic findings, or discuss treatment plans.
          </p>
        </div>
        <Image
          src="/images/consult-doctor-infographic.jpg"
          alt=""
          width={240}
          height={160}
          className="hidden sm:block h-32 w-auto shrink-0 rounded-2xl object-cover shadow-sm"
        />
      </div>

      {/* Filter and Search Toolbar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-4 bg-white dark:bg-slate-900 p-4 rounded-[var(--radius-md)] border border-slate-200 dark:border-slate-800 shadow-sm">
        <div className="relative flex-1 w-full">
          <Search className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
          <Input
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search doctor by name, specialty, or clinic..."
            className="pl-10 text-sm"
          />
        </div>

        <div className="flex items-center gap-2 overflow-x-auto w-full sm:w-auto pb-2 sm:pb-0">
          {SPECIALTY_OPTIONS.map((spec) => (
            <button
              key={spec.slug}
              onClick={() => setSelectedSpecialty(spec.slug)}
              className={`px-3.5 py-1.5 rounded-full text-xs font-semibold whitespace-nowrap transition-all duration-150 ${
                selectedSpecialty === spec.slug
                  ? "bg-teal-700 text-white shadow-sm"
                  : "bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200"
              }`}
            >
              {spec.label}
            </button>
          ))}
        </div>
      </div>

      {error && <Alert variant="danger" title="Directory Error">{error}</Alert>}

      {/* Doctor Cards Grid */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          <Skeleton className="h-64 w-full" />
          <Skeleton className="h-64 w-full" />
          <Skeleton className="h-64 w-full" />
        </div>
      ) : filteredDoctors.length === 0 ? (
        <EmptyState
          title="No Specialists Found"
          description={
            selectedSpecialty
              ? `No registered specialists currently match the "${selectedSpecialty}" filter.`
              : "No specialists found matching your search query."
          }
          icon={Stethoscope}
          imageSrc="/images/empty-state-no-results.png"
          actionLabel="Clear Filters"
          onAction={() => {
            setSelectedSpecialty("");
            setSearchQuery("");
          }}
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredDoctors.map((doc) => (
            <Card key={doc.id} className="flex flex-col justify-between hover:border-teal-500/80 transition-all duration-200">
              <CardContent className="p-6 space-y-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <div className="h-12 w-12 rounded-2xl bg-teal-50 dark:bg-teal-950/60 flex items-center justify-center text-teal-700 dark:text-teal-300 font-bold text-lg border border-teal-100 dark:border-teal-900/40">
                      {doc.full_name.split(" ").map((n) => n[0]).join("")}
                    </div>
                    <div>
                      <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">
                        {doc.full_name}
                      </h3>
                      <p className="text-xs font-semibold text-teal-700 dark:text-teal-400 capitalize">
                        {doc.specialty.replace("_", " ")}
                      </p>
                    </div>
                  </div>
                  <Badge variant="success" size="sm" className="shrink-0">
                    Verified
                  </Badge>
                </div>

                <div className="space-y-2 text-xs text-slate-600 dark:text-slate-400 pt-2 border-t border-slate-100 dark:border-slate-800">
                  {doc.hospital_affiliation && (
                    <div className="flex items-center gap-2">
                      <Building className="h-3.5 w-3.5 text-slate-400 shrink-0" />
                      <span className="truncate">{doc.hospital_affiliation}</span>
                    </div>
                  )}
                  {doc.years_experience && (
                    <div className="flex items-center gap-2">
                      <ShieldCheck className="h-3.5 w-3.5 text-slate-400 shrink-0" />
                      <span>{doc.years_experience} Years Clinical Experience</span>
                    </div>
                  )}
                </div>
              </CardContent>

              <div className="p-4 bg-slate-50/50 dark:bg-slate-900/50 border-t border-slate-100 dark:border-slate-800 rounded-b-[var(--radius-md)] flex items-center justify-between">
                <span className="text-xs text-slate-500 font-medium">Available for Review</span>
                <Link href={`/doctors/${doc.id}`}>
                  <Button variant="primary" size="sm" rightIcon={<ArrowRight className="h-3.5 w-3.5" />}>
                    View & Book
                  </Button>
                </Link>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
