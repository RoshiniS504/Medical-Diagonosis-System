"use client";

import { useEffect, useMemo, useState } from "react";
import { FlaskConical, RefreshCw, TrendingDown, TrendingUp, Minus } from "lucide-react";

import { ApiError } from "@/lib/api";
import { getSimulationOptions, runSimulation } from "@/lib/simulation";
import { CONFIDENCE_LABEL_TEXT, predictionLabel } from "@/lib/predictionLabels";
import type { SimulatableFeature, SimulationOptionsResponse, SimulationResponse } from "@/types/simulation";

import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { ContextualWhyCard } from "@/components/medical/ContextualWhyCard";

interface WhatIfSimulatorProps {
  predictionId: string;
}

const RISK_BADGE_VARIANT: Record<string, "danger" | "warning" | "secondary" | "info"> = {
  HIGH: "danger",
  MODERATE: "warning",
  LOW: "secondary",
  UNCERTAIN: "info",
};

function defaultValueFor(feature: SimulatableFeature): number | string {
  if (feature.current_value !== null && feature.current_value !== undefined) return feature.current_value;
  if (feature.value_type === "numeric") {
    const min = feature.plausible_min ?? 0;
    const max = feature.plausible_max ?? 100;
    return Math.round((min + max) / 2);
  }
  return feature.allowed_values?.[0] ?? "";
}

export function WhatIfSimulator({ predictionId }: WhatIfSimulatorProps) {
  const [options, setOptions] = useState<SimulationOptionsResponse | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [values, setValues] = useState<Record<string, number | string>>({});
  const [result, setResult] = useState<SimulationResponse | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [runError, setRunError] = useState<string | null>(null);

  useEffect(() => {
    getSimulationOptions(predictionId)
      .then((response) => {
        setOptions(response);
        const initial: Record<string, number | string> = {};
        for (const feature of response.features) {
          initial[feature.feature_name] = defaultValueFor(feature);
        }
        setValues(initial);
      })
      .catch((err) => {
        setLoadError(err instanceof ApiError ? err.message : "Could not load the what-if simulator.");
      });
  }, [predictionId]);

  const hasChanges = useMemo(() => {
    if (!options) return false;
    return options.features.some((f) => String(values[f.feature_name]) !== String(defaultValueFor(f)));
  }, [options, values]);

  function resetToActualValues() {
    if (!options) return;
    const initial: Record<string, number | string> = {};
    for (const feature of options.features) {
      initial[feature.feature_name] = defaultValueFor(feature);
    }
    setValues(initial);
    setResult(null);
    setRunError(null);
  }

  async function handleRun() {
    setIsRunning(true);
    setRunError(null);
    try {
      const response = await runSimulation(predictionId, values);
      setResult(response);
    } catch (err) {
      setRunError(err instanceof ApiError ? err.message : "Could not compute a simulated prediction.");
    } finally {
      setIsRunning(false);
    }
  }

  if (loadError) {
    return <Alert variant="danger" title="What-If Simulator Unavailable">{loadError}</Alert>;
  }

  if (!options) {
    return <div className="h-48 rounded-xl bg-slate-100 dark:bg-slate-800 animate-pulse" />;
  }

  if (!options.supported) {
    return (
      <Alert variant="info" title="Simulator Not Available for This Condition">
        The what-if simulator only supports conditions with directly patient-adjustable lab values (Heart Disease,
        Diabetes). {options.condition_type === "parkinsons" ? "Parkinson's" : "This condition"}&apos;s inputs are
        extracted automatically from a voice recording, not something a value can be hand-adjusted for.
      </Alert>
    );
  }

  const deltaDirection = result ? Math.sign(result.probability_delta) : 0;

  return (
    <Card className="border-indigo-200 dark:border-indigo-900/60 bg-indigo-50/20 dark:bg-indigo-950/10">
      <CardHeader>
        <CardTitle className="text-base flex items-center gap-2">
          <FlaskConical className="h-5 w-5 text-indigo-600" />
          <span>What-If Simulator</span>
        </CardTitle>
        <CardDescription>
          Adjust a value below to see how the model&apos;s prediction would change — a hypothetical projection only.
          It does not create a new saved result and does not replace professional advice.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-5">
          {options.features.map((feature) => {
            const value = values[feature.feature_name] ?? defaultValueFor(feature);
            const isChanged = String(value) !== String(defaultValueFor(feature));

            return (
              <div key={feature.feature_name} className="space-y-1.5">
                <div className="flex items-center justify-between">
                  <label className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                    {feature.label}
                    {feature.unit ? <span className="text-slate-400 font-normal"> ({feature.unit})</span> : null}
                  </label>
                  <span
                    className={`text-xs font-mono font-bold ${
                      isChanged ? "text-indigo-600 dark:text-indigo-400" : "text-slate-500"
                    }`}
                  >
                    {value}
                  </span>
                </div>

                {feature.value_type === "numeric" ? (
                  <input
                    type="range"
                    min={feature.plausible_min ?? 0}
                    max={feature.plausible_max ?? 100}
                    step={
                      (feature.plausible_max ?? 100) - (feature.plausible_min ?? 0) > 20 ? 1 : 0.1
                    }
                    value={typeof value === "number" ? value : Number(value) || 0}
                    onChange={(e) =>
                      setValues((prev) => ({ ...prev, [feature.feature_name]: Number(e.target.value) }))
                    }
                    className="w-full accent-indigo-600"
                  />
                ) : (
                  <select
                    value={String(value)}
                    onChange={(e) =>
                      setValues((prev) => ({ ...prev, [feature.feature_name]: e.target.value }))
                    }
                    className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-1.5 text-xs"
                  >
                    {feature.allowed_values?.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                )}
              </div>
            );
          })}
        </div>

        <div className="flex flex-wrap items-center gap-3 pt-2 border-t border-slate-200 dark:border-slate-800">
          <Button
            onClick={handleRun}
            isLoading={isRunning}
            variant="primary"
            className="bg-indigo-600 hover:bg-indigo-700 text-white gap-2"
            leftIcon={<FlaskConical className="h-4 w-4" />}
          >
            Run Simulation
          </Button>
          <Button onClick={resetToActualValues} variant="outline" size="sm" leftIcon={<RefreshCw className="h-3.5 w-3.5" />} disabled={!hasChanges}>
            Reset to My Actual Values
          </Button>
        </div>

        {runError && <Alert variant="danger" title="Simulation Failed">{runError}</Alert>}

        {result && (
          <div className="rounded-xl border border-indigo-200 dark:border-indigo-900/60 bg-white dark:bg-slate-900 p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">Hypothetical Result</p>
                <p className="text-lg font-bold text-slate-900 dark:text-slate-100">
                  {predictionLabel(result.predicted_class)}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <Badge variant={RISK_BADGE_VARIANT[result.risk_level] ?? "secondary"}>{result.risk_level} risk</Badge>
                <Badge variant="outline">
                  {CONFIDENCE_LABEL_TEXT[result.confidence_label] ?? result.confidence_label}
                </Badge>
              </div>
            </div>

            <div className="flex items-center gap-4 text-sm">
              <div>
                <span className="text-slate-500">Your actual result: </span>
                <span className="font-mono font-semibold">{(result.baseline_probability * 100).toFixed(1)}%</span>
              </div>
              <div className="flex items-center gap-1.5 font-mono font-bold">
                {deltaDirection > 0 && <TrendingUp className="h-4 w-4 text-rose-600" />}
                {deltaDirection < 0 && <TrendingDown className="h-4 w-4 text-emerald-600" />}
                {deltaDirection === 0 && <Minus className="h-4 w-4 text-slate-400" />}
                <span>
                  {result.probability_delta >= 0 ? "+" : ""}
                  {(result.probability_delta * 100).toFixed(1)} pts
                </span>
              </div>
              <div>
                <span className="text-slate-500">Hypothetical: </span>
                <span className="font-mono font-semibold">{(result.probability * 100).toFixed(1)}%</span>
              </div>
            </div>

            {(result.top_positive_contributors.length > 0 || result.top_negative_contributors.length > 0) && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs pt-3 border-t border-slate-100 dark:border-slate-800">
                <div className="space-y-1">
                  <p className="font-bold text-rose-700 dark:text-rose-400 uppercase text-[10px] tracking-wider">
                    Increasing factors
                  </p>
                  {result.top_positive_contributors.slice(0, 3).map((c) => (
                    <div key={c.feature} className="flex justify-between">
                      <span>{c.feature}</span>
                      <span className="font-mono text-rose-600">+{c.shap_value.toFixed(2)}</span>
                    </div>
                  ))}
                </div>
                <div className="space-y-1">
                  <p className="font-bold text-emerald-700 dark:text-emerald-400 uppercase text-[10px] tracking-wider">
                    Decreasing factors
                  </p>
                  {result.top_negative_contributors.slice(0, 3).map((c) => (
                    <div key={c.feature} className="flex justify-between">
                      <span>{c.feature}</span>
                      <span className="font-mono text-emerald-600">{c.shap_value.toFixed(2)}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        <ContextualWhyCard
          title="Why this isn't a new diagnosis"
          explanation="This projection re-runs the same trained model on hypothetical values you chose — it is not based on a new test you took, is never saved to your record, and does not by itself confirm any real-world change. Always confirm real changes with an actual test and a qualified professional."
        />
      </CardContent>
    </Card>
  );
}
