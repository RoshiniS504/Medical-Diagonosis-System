"use client";

import Image from "next/image";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { BarChart2, Info, ArrowRight, Shield, Layers, HelpCircle, User, Code, FlaskConical } from "lucide-react";

import { ApiError } from "@/lib/api";
import { getGlobalExplanation, getLocalExplanation } from "@/lib/explanations";
import { getVisit } from "@/lib/visits";
import type { FeatureImportance, LocalExplanationResponse } from "@/types/explanation";
import type { ConditionType } from "@/types/symptom";

import { AssessmentStepper } from "@/components/medical/AssessmentStepper";
import { MedicalDisclaimer } from "@/components/medical/MedicalDisclaimer";
import { ContextualWhyCard } from "@/components/medical/ContextualWhyCard";
import { WhatIfSimulator } from "@/components/medical/WhatIfSimulator";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card";
import { SegmentedControl } from "@/components/ui/SegmentedControl";

interface ChartRow {
  feature: string;
  shap_value: number;
}

function combineContributors(explanation: LocalExplanationResponse): ChartRow[] {
  const rows: ChartRow[] = [
    ...explanation.top_positive_contributors,
    ...explanation.top_negative_contributors,
  ];
  return rows.sort((a, b) => Math.abs(b.shap_value) - Math.abs(a.shap_value));
}

function ExplanationPageInner() {
  const searchParams = useSearchParams();
  const predictionId = searchParams.get("prediction_id");
  const visitId = searchParams.get("visit_id");

  const [viewLevel, setViewLevel] = useState<"patient" | "technical" | "what_if">("patient");
  const [local, setLocal] = useState<LocalExplanationResponse | null>(null);
  const [conditionType, setConditionType] = useState<ConditionType>("heart_disease");
  const [localError, setLocalError] = useState<string | null>(null);
  const [globalRanking, setGlobalRanking] = useState<FeatureImportance[] | null>(null);

  useEffect(() => {
    if (!predictionId) return;
    getLocalExplanation(predictionId)
      .then(setLocal)
      .catch((err) => {
        setLocalError(err instanceof ApiError ? err.message : "Could not load this prediction's explanation.");
      });
  }, [predictionId]);

  useEffect(() => {
    if (!visitId) return;
    getVisit(visitId)
      .then((visit) => {
        setConditionType(visit.condition_type);
        return getGlobalExplanation(visit.condition_type);
      })
      .then((response) => setGlobalRanking(response.feature_importance_ranking))
      .catch(() => {});
  }, [visitId]);

  if (!predictionId) {
    return (
      <div className="space-y-4 max-w-2xl mx-auto py-12">
        <Alert variant="warning" title="No Prediction Selected">
          No prediction selected.{" "}
          <Link href="/dashboard" className="underline font-semibold">
            Return to dashboard
          </Link>
        </Alert>
      </div>
    );
  }

  const rows = local ? combineContributors(local) : [];

  return (
    <div className="space-y-8 max-w-4xl mx-auto pb-12">
      {/* Workflow Stepper */}
      <AssessmentStepper
        currentStep="explanation"
        visitId={visitId}
        conditionType={conditionType}
        predictionId={predictionId}
      />

      {/* Header */}
      <div className="flex items-center gap-6 border-b border-[hsl(var(--border))] pb-5">
        <div className="space-y-2 flex-1">
          <div className="flex items-center gap-2">
            <Badge variant="outline" className="bg-teal-50 text-teal-700 dark:bg-teal-950 dark:text-teal-300">
              Model Feature Attribution (SHAP)
            </Badge>
          </div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            Why did the model produce this result?
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400 max-w-3xl leading-relaxed">
            Quantifies how each patient input parameter contributed toward increasing or decreasing the model&apos;s estimated probability score.
          </p>
        </div>
        <Image
          src="/images/shap-explainability-infographic.jpg"
          alt=""
          width={240}
          height={160}
          className="hidden sm:block h-32 w-auto shrink-0 rounded-2xl object-cover shadow-sm"
        />
      </div>

      {localError && <Alert variant="danger" title="Explanation Error">{localError}</Alert>}

      {/* View Switcher: Patient View vs Technical View */}
      <div className="flex justify-center">
        <SegmentedControl
          options={[
            { value: "patient", label: "Patient Summary View", icon: User },
            { value: "technical", label: "Technical Feature Graph", icon: Code },
            { value: "what_if", label: "What-If Simulator", icon: FlaskConical },
          ]}
          value={viewLevel}
          onChange={setViewLevel}
        />
      </div>

      {/* LEVEL 1: PATIENT SUMMARY VIEW */}
      {viewLevel === "patient" && local && (
        <Card className="border-teal-200 dark:border-teal-900/60 bg-teal-50/20 dark:bg-teal-950/10">
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <HelpCircle className="h-5 w-5 text-teal-600" />
              <span>Top Factors Influencing Your Result</span>
            </CardTitle>
            <CardDescription>
              Plain-language overview of the key clinical measurements that influenced the model&apos;s analysis.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Factors Increasing Risk */}
              <div className="p-4 rounded-xl border border-rose-200 dark:border-rose-900/40 bg-white dark:bg-slate-900 space-y-3">
                <h4 className="text-xs font-bold uppercase tracking-wider text-rose-700 dark:text-rose-400">
                  Factors Increasing Risk Score
                </h4>
                {local.top_positive_contributors.length === 0 ? (
                  <p className="text-xs text-slate-500 italic">No significant risk-increasing factors identified.</p>
                ) : (
                  <ul className="space-y-2 text-xs">
                    {local.top_positive_contributors.map((item) => (
                      <li key={item.feature} className="flex items-center justify-between font-semibold text-slate-800 dark:text-slate-200">
                        <span>{item.feature}</span>
                        <span className="text-rose-600 font-mono">+{item.shap_value.toFixed(2)}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              {/* Factors Decreasing Risk */}
              <div className="p-4 rounded-xl border border-emerald-200 dark:border-emerald-900/40 bg-white dark:bg-slate-900 space-y-3">
                <h4 className="text-xs font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
                  Factors Lowering Risk Score
                </h4>
                {local.top_negative_contributors.length === 0 ? (
                  <p className="text-xs text-slate-500 italic">No significant risk-lowering factors identified.</p>
                ) : (
                  <ul className="space-y-2 text-xs">
                    {local.top_negative_contributors.map((item) => (
                      <li key={item.feature} className="flex items-center justify-between font-semibold text-slate-800 dark:text-slate-200">
                        <span>{item.feature}</span>
                        <span className="text-emerald-600 font-mono">{item.shap_value.toFixed(2)}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>

            <ContextualWhyCard
              title="What are SHAP values?"
              explanation="SHAP (SHapley Additive exPlanations) is an algorithmic method used in machine learning to explain which measurements had the strongest influence on the model output, ensuring transparency."
            />
          </CardContent>
        </Card>
      )}

      {/* LEVEL 2: TECHNICAL FEATURE GRAPH */}
      {viewLevel === "technical" && local && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <BarChart2 className="h-5 w-5 text-teal-600" />
                  <CardTitle className="text-base">Technical SHAP Attribution Chart</CardTitle>
                </div>
                <Badge variant="outline">TreeExplainer Model Output</Badge>
              </div>
              <CardDescription>
                Red bars increase risk probability; Green bars reduce risk probability.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div style={{ width: "100%", height: Math.max(240, rows.length * 38) }}>
                <ResponsiveContainer>
                  <BarChart data={rows} layout="vertical" margin={{ left: 30, right: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis type="number" />
                    <YAxis type="category" dataKey="feature" width={160} tick={{ fontSize: 12 }} />
                    <Tooltip formatter={(value: number) => value.toFixed(4)} />
                    <Bar dataKey="shap_value">
                      {rows.map((row) => (
                        <Cell
                          key={row.feature}
                          fill={row.shap_value >= 0 ? "hsl(var(--risk-high))" : "hsl(var(--risk-low))"}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div className="p-3 rounded-xl bg-slate-950 text-slate-100 text-xs font-mono space-y-1">
                <p>Model Expected Base Value: {local.base_value.toFixed(4)}</p>
              </div>
            </CardContent>
          </Card>

          {/* Global Feature Ranking */}
          {globalRanking && globalRanking.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Global Dataset Feature Importance</CardTitle>
                <CardDescription>
                  Precomputed mean absolute SHAP values across research training sets.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                  {globalRanking.slice(0, 10).map((entry, index) => (
                    <div key={entry.feature} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 flex justify-between items-center font-medium">
                      <span>{index + 1}. {entry.feature}</span>
                      <span className="font-mono text-slate-500">{entry.mean_abs_shap.toFixed(4)}</span>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      )}

      {/* LEVEL 3: WHAT-IF SIMULATOR */}
      {viewLevel === "what_if" && <WhatIfSimulator predictionId={predictionId} />}

      {/* Navigation Toolbar */}
      <div className="flex justify-between items-center pt-4 border-t border-slate-200 dark:border-slate-800">
        <Link href={`/prediction?visit_id=${visitId}`}>
          <Button variant="outline">← Back to Prediction</Button>
        </Link>
        <Link href={`/risk?prediction_id=${predictionId}&visit_id=${visitId}`}>
          <Button variant="primary" rightIcon={<ArrowRight className="h-4 w-4" />} className="bg-teal-700 hover:bg-teal-800 text-white">
            Proceed to Risk Matrix
          </Button>
        </Link>
      </div>

      <MedicalDisclaimer contextText="XAI Limitations: SHAP values describe internal model feature weights learned from research training datasets. They do not establish clinical causation or diagnostic certainty." />
    </div>
  );
}

export default function ExplanationPage() {
  return (
    <Suspense fallback={<div className="p-8 text-slate-500">Loading explainability workspace…</div>}>
      <ExplanationPageInner />
    </Suspense>
  );
}
