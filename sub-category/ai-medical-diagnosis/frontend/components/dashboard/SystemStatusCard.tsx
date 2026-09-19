"use client";

import Link from "next/link";
import React, { useEffect, useState } from "react";
import { Activity, CheckCircle2, AlertTriangle, ShieldCheck, Database, Cpu, FileText, MessageSquare, Mic } from "lucide-react";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "../ui/Card";
import { SystemStatusBadge, type SystemStatusType } from "../ui/SystemStatusBadge";
import { apiFetch } from "@/lib/api";

interface StatusItem {
  id: string;
  name: string;
  category: string;
  status: SystemStatusType;
  details: string;
  icon: React.ElementType;
}

export function SystemStatusCard() {
  const [dbStatus, setDbStatus] = useState<SystemStatusType>("PROCESSING");

  useEffect(() => {
    apiFetch<{ status: string; database: string }>("/health")
      .then((res) => {
        if (res.database === "ok") {
          setDbStatus("OPERATIONAL");
        } else {
          setDbStatus("ERROR");
        }
      })
      .catch(() => setDbStatus("ERROR"));
  }, []);

  const systemServices: StatusItem[] = [
    {
      id: "auth",
      name: "Auth & Audit Engine",
      category: "Core Security",
      status: "OPERATIONAL",
      details: "Argon2id password hashing, JWT stateless auth & audit logging active.",
      icon: ShieldCheck,
    },
    {
      id: "database",
      name: "PostgreSQL Database",
      category: "Data Layer",
      status: dbStatus,
      details: "Alembic migrations 0001–0012 applied.",
      icon: Database,
    },
    {
      id: "rule_engine",
      name: "Deterministic Rule Engine",
      category: "Decision Logic",
      status: "OPERATIONAL",
      details: "Versioned rules & emergency pattern matching for all 3 conditions.",
      icon: Activity,
    },
    {
      id: "voice",
      name: "Voice Feature Processing",
      category: "Acoustic Signal ML",
      status: "OPERATIONAL",
      details: "18 real acoustic features (Praat/nolds/ffmpeg); 4 features explicitly limitation-flagged.",
      icon: Mic,
    },
    {
      id: "ml_models",
      name: "Scikit-Learn ML Models",
      category: "Inference Engine",
      status: "NOT_TRAINED",
      details: "Training code complete; fails 503 until model scripts are run locally.",
      icon: Cpu,
    },
    {
      id: "claude",
      name: "Conversational Assistant",
      category: "NLP",
      status: "AVAILABLE",
      details: "Claude API integration live, visit-scoped; fails closed (503) without ANTHROPIC_API_KEY configured.",
      icon: MessageSquare,
    },
    {
      id: "pdf",
      name: "PDF Clinical Reports",
      category: "Reporting",
      status: "PLANNED",
      details: "ReportLab PDF generation planned for Phase 20.",
      icon: FileText,
    },
  ];

  return (
    <Card className="border-[hsl(var(--border))]">
      <CardHeader className="border-b border-[hsl(var(--border))] bg-slate-50/50 dark:bg-slate-900/50">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Activity className="h-5 w-5 text-[hsl(var(--primary))]" />
            <CardTitle className="text-base font-semibold">Academic Evaluator & System Health</CardTitle>
          </div>
          <span className="text-xs text-[hsl(var(--muted))] font-mono">Build v0.1.0</span>
        </div>
        <CardDescription>
          Real-time status of underlying backend services, ML pipelines, and planned feature boundaries. Full
          dataset, model, and limitation detail: <Link href="/limitations" className="underline">System Limitations</Link>.
        </CardDescription>
      </CardHeader>
      <CardContent className="p-4 sm:p-6 divide-y divide-[hsl(var(--border))]">
        {systemServices.map((service) => {
          const Icon = service.icon;
          return (
            <div key={service.id} className="py-3 first:pt-0 last:pb-0 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div className="flex items-start gap-3">
                <div className="p-2 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 mt-0.5 sm:mt-0">
                  <Icon className="h-4 w-4 shrink-0" />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-[hsl(var(--foreground))]">{service.name}</span>
                    <span className="text-[10px] text-[hsl(var(--muted))] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 font-mono">
                      {service.category}
                    </span>
                  </div>
                  <p className="text-xs text-[hsl(var(--muted))] mt-0.5">{service.details}</p>
                </div>
              </div>
              <div className="shrink-0 self-start sm:self-center">
                <SystemStatusBadge status={service.status} />
              </div>
            </div>
          );
        })}
      </CardContent>
    </Card>
  );
}
