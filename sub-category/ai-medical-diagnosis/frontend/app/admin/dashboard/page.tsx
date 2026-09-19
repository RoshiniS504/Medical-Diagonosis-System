"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Brain, Database, SlidersHorizontal, Layers, FileSearch, Server, Activity, ShieldCheck, CheckCircle2 } from "lucide-react";

import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card";
import { HeroPattern } from "@/components/ui/HeroPattern";
import { SystemStatusBadge } from "@/components/ui/SystemStatusBadge";

export default function AdminDashboardPage() {
  return (
    <div className="space-y-8 max-w-6xl mx-auto pb-12">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-[var(--radius-lg)] border border-purple-200 dark:border-purple-900/40 bg-gradient-to-br from-purple-50/80 via-white to-indigo-50/50 dark:from-slate-900 dark:to-purple-950/30 p-8 shadow-sm">
        <HeroPattern accent="purple" />
        <div className="relative z-10 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="space-y-2">
            <Badge variant="outline" className="bg-purple-100 text-purple-800 dark:bg-purple-950 dark:text-purple-300">
              System Evaluator & Governance Portal
            </Badge>
            <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
              Academic System Dashboard
            </h1>
            <p className="text-sm text-slate-600 dark:text-slate-400 max-w-3xl leading-relaxed">
              Inspect model calibration, dataset lineage, diagnostic rule execution, global SHAP feature impact, and security audit logs.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <SystemStatusBadge status="OPERATIONAL" label="System Operational" />
          </div>
        </div>
      </div>

      {/* Governance Modules Navigation Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
        {/* Module 1: Model Registry */}
        <Card className="hover:border-purple-500/80 transition-all duration-200">
          <CardContent className="p-6 space-y-4">
            <div className="flex items-center gap-3">
              <div className="p-3 rounded-2xl bg-purple-50 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300">
                <Brain className="h-6 w-6" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">Model Registry</h3>
                <p className="text-xs text-slate-500">3 Trained ML Models</p>
              </div>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Inspect model hyperparameters, Platt-calibrated Brier scores, ROC-AUC metrics, and fail-closed status.
            </p>
            <Link href="/limitations" className="block pt-2">
              <Button variant="outline" size="sm" className="w-full">
                View Model Registry Details
              </Button>
            </Link>
          </CardContent>
        </Card>

        {/* Module 2: Rule Engine */}
        <Card className="hover:border-purple-500/80 transition-all duration-200">
          <CardContent className="p-6 space-y-4">
            <div className="flex items-center gap-3">
              <div className="p-3 rounded-2xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300">
                <SlidersHorizontal className="h-6 w-6" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">Rule Engine</h3>
                <p className="text-xs text-slate-500">diagnostic_rules.json</p>
              </div>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Versioned diagnostic rules and deterministic emergency short-circuit patterns.
            </p>
            <Link href="/limitations" className="block pt-2">
              <Button variant="outline" size="sm" className="w-full">
                Inspect Diagnostic Rules
              </Button>
            </Link>
          </CardContent>
        </Card>

        {/* Module 3: Explainability & SHAP */}
        <Card className="hover:border-purple-500/80 transition-all duration-200">
          <CardContent className="p-6 space-y-4">
            <div className="flex items-center gap-3">
              <div className="p-3 rounded-2xl bg-teal-50 dark:bg-teal-950/60 text-teal-700 dark:text-teal-300">
                <Layers className="h-6 w-6" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">Global SHAP</h3>
                <p className="text-xs text-slate-500">TreeSHAP & KernelSHAP</p>
              </div>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Global feature importance visualizations computed across training sets for all condition models.
            </p>
            <Link href="/explanation" className="block pt-2">
              <Button variant="outline" size="sm" className="w-full">
                View SHAP Visualizations
              </Button>
            </Link>
          </CardContent>
        </Card>

        {/* Module 4: Privacy & Audit Logs */}
        <Card className="hover:border-purple-500/80 transition-all duration-200">
          <CardContent className="p-6 space-y-4">
            <div className="flex items-center gap-3">
              <div className="p-3 rounded-2xl bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300">
                <FileSearch className="h-6 w-6" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">Audit Trail</h3>
                <p className="text-xs text-slate-500">Security & Access Logs</p>
              </div>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Immutable audit events covering patient logins, predictions, doctor data access, and consent changes.
            </p>
            <Link href="/privacy" className="block pt-2">
              <Button variant="outline" size="sm" className="w-full">
                View Audit Trail
              </Button>
            </Link>
          </CardContent>
        </Card>

        {/* Module 5: System Health */}
        <Card className="hover:border-purple-500/80 transition-all duration-200">
          <CardContent className="p-6 space-y-4">
            <div className="flex items-center gap-3">
              <div className="p-3 rounded-2xl bg-sky-50 dark:bg-sky-950/60 text-sky-700 dark:text-sky-300">
                <Server className="h-6 w-6" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">System Health</h3>
                <p className="text-xs text-slate-500">FastAPI & PostgreSQL</p>
              </div>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Real-time API response latency, database connectivity, and background worker status.
            </p>
            <div className="pt-2 flex items-center justify-between text-xs font-semibold text-emerald-600">
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4" />
                All Systems Operational
              </span>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
