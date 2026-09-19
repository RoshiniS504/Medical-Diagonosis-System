"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ShieldCheck, User, Lock, Key, LogOut } from "lucide-react";

import { fetchMyProfile, getToken, logout } from "@/lib/auth";
import type { PatientProfile } from "@/types/auth";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card";
import { Skeleton } from "@/components/ui/Skeleton";

export default function ProfilePage() {
  const router = useRouter();
  const [profile, setProfile] = useState<PatientProfile | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }

    fetchMyProfile()
      .then(setProfile)
      .catch(() => setError("Could not load patient profile."));
  }, [router]);

  if (error) {
    return (
      <div className="space-y-4 max-w-2xl mx-auto py-12">
        <Alert variant="danger" title="Profile Error">{error}</Alert>
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="space-y-4 max-w-4xl mx-auto py-6">
        <Skeleton className="h-12 w-1/2" />
        <Skeleton className="h-48 w-full" />
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div className="border-b border-[hsl(var(--border))] pb-4">
        <h1 className="text-2xl font-bold text-[hsl(var(--foreground))]">Patient Profile & Security</h1>
        <p className="text-sm text-[hsl(var(--muted))]">
          Manage account details, view consent notices, and audit security settings.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Account Summary */}
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <User className="h-5 w-5 text-[hsl(var(--primary))]" />
              <CardTitle className="text-base">Account Information</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="space-y-4 text-sm">
            <div>
              <p className="text-xs text-[hsl(var(--muted))] uppercase font-semibold">Full Name</p>
              <p className="font-bold text-base">{profile.full_name}</p>
            </div>

            <div>
              <p className="text-xs text-[hsl(var(--muted))] uppercase font-semibold">Email Address</p>
              <p className="font-mono text-sm">{profile.email}</p>
            </div>

            <div>
              <p className="text-xs text-[hsl(var(--muted))] uppercase font-semibold">Account ID</p>
              <p className="font-mono text-xs text-[hsl(var(--muted))]">{profile.id}</p>
            </div>

            <div className="pt-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  logout();
                  router.push("/login");
                }}
                leftIcon={<LogOut className="h-4 w-4" />}
              >
                Sign Out
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Security & Audit Info */}
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-emerald-600 dark:text-emerald-400" />
              <CardTitle className="text-base">Security & Privacy Audit</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="space-y-4 text-sm">
            <div className="p-3 rounded bg-slate-50 dark:bg-slate-900 border space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-xs">Password Hashing:</span>
                <Badge variant="success" size="sm">Argon2id</Badge>
              </div>
              <p className="text-[11px] text-[hsl(var(--muted))]">
                Passwords hashed with Argon2id parameters per OWASP security guidelines.
              </p>
            </div>

            <div className="p-3 rounded bg-slate-50 dark:bg-slate-900 border space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-xs">Auth Token Strategy:</span>
                <Badge variant="secondary" size="sm">Stateless JWT</Badge>
              </div>
              <p className="text-[11px] text-[hsl(var(--muted))]">
                Short-lived JWT access tokens with strict rate-limiting endpoints.
              </p>
            </div>

            <div className="p-3 rounded bg-slate-50 dark:bg-slate-900 border space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-xs">Audit Logging:</span>
                <Badge variant="success" size="sm">Active</Badge>
              </div>
              <p className="text-[11px] text-[hsl(var(--muted))]">
                All patient logins, registrations, and assessment creations are logged to audit tables.
              </p>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
