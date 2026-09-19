"use client";

import Image from "next/image";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { AlertTriangle, ArrowRight, ShieldAlert, Cpu, RefreshCw, BarChart2, Shield, Stethoscope } from "lucide-react";

import { ApiError } from "@/lib/api";
import { createPrediction, getPrediction } from "@/lib/predictions";
import { getVisit } from "@/lib/visits";
import type { PredictionResponse } from "@/types/prediction";
import type { ConditionType } from "@/types/symptom";

import { AssessmentStepper } from "@/components/medical/AssessmentStepper";
import { MedicalDisclaimer } from "@/components/medical/MedicalDisclaimer";
import { PredictionCard } from "@/components/prediction/PredictionCard";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card";
import { Skeleton } from "@/components/ui/Skeleton";

function PredictionPageInner() {
  const searchParams = useSearchParams();
  const visitId = searchParams.get("visit_id");

  const [prediction, setPrediction] = useState<PredictionResponse | null>(null);
  const [conditionType, setConditionType] = useState<ConditionType>("heart_disease");
  const [error, setError] = useState<string | null>(null);
  const [isNoTrainedModel, setIsNoTrainedModel] = useState(false);
  const [isRunning, setIsRunning] = useState(false);
  const [checkedForExisting, setCheckedForExisting] = useState(false);

  useEffect(() => {
    if (!visitId) return;

    getVisit(visitId)
      .then((v) => setConditionType(v.condition_type))
      .catch(() => {});

    getPrediction(visitId)
      .then(setPrediction)
      .catch(() => {
        /* no prediction yet */
      })
      .finally(() => setCheckedForExisting(true));
  }, [visitId]);

  if (!visitId) {
    return (
      <div className="space-y-4 max-w-2xl mx-auto py-12">
        <Alert variant="warning" title="No Active Assessment">
          No assessment selected.{" "}
          <Link href="/dashboard" className="underline font-semibold">
            Return to dashboard
          </Link>
        </Alert>
      </div>
    );
  }

  async function handleRunPrediction() {
    setError(null);
    setIsNoTrainedModel(false);
    setIsRunning(true);
    try {
      const response = await createPrediction(visitId as string);
      setPrediction(response);
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.code === "NO_TRAINED_MODEL" || err.status === 503) {
          setIsNoTrainedModel(true);
          setError(
            "Model artifacts for this condition have not been trained yet in this environment. The prediction API fails closed with HTTP 503 until a model exists."
          );
        } else if (err.code === "LABORATORY_DATA_INCOMPLETE") {
          setError("All recommended tests need a valid laboratory result before a prediction can run.");
        } else if (err.code === "VOICE_SAMPLE_REQUIRED") {
          setError("A valid voice recording is needed before a prediction can run.");
        } else {
          setError(err.message);
        }
      } else {
        setError("Could not generate a prediction. Please try again.");
      }
    } finally {
      setIsRunning(false);
    }
  }

  return (
    <div className="space-y-8 max-w-4xl mx-auto pb-12">
      {/* Workflow Stepper */}
      <AssessmentStepper
        currentStep="prediction"
        visitId={visitId}
        conditionType={conditionType}
        predictionId={prediction?.id}
      />

      {/* Header */}
      <div className="space-y-2 border-b border-[hsl(var(--border))] pb-5">
        <div className="flex items-center gap-2">
          <Badge variant="outline" className="bg-teal-50 text-teal-700 dark:bg-teal-950 dark:text-teal-300">
            Calibrated Inference Output
          </Badge>
        </div>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
          AI Prediction Analysis
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400 max-w-3xl leading-relaxed">
          Evaluates validated clinical features against calibrated machine learning models trained on benchmark research datasets.
        </p>
      </div>

      {/* HTTP 503 Model Not Trained Special Banner */}
      {isNoTrainedModel && (
        <Card className="border-amber-300 dark:border-amber-900 bg-amber-50/50 dark:bg-amber-950/30">
          <CardHeader>
            <div className="flex items-center gap-2">
              <Cpu className="h-5 w-5 text-amber-600 dark:text-amber-400" />
              <CardTitle className="text-base text-amber-900 dark:text-amber-100">
                Model Artifacts Not Trained (HTTP 503 State)
              </CardTitle>
            </div>
            <CardDescription className="text-amber-800 dark:text-amber-300 text-xs">
              Model .pkl files have not been executed in this environment yet.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            <p className="font-semibold text-amber-950 dark:text-amber-200">
              To train model artifacts locally, run the following command in terminal:
            </p>
            <div className="p-3 rounded-xl bg-slate-950 text-slate-100 font-mono">
              python -m app.ml.training.train_{conditionType}
            </div>
            <div className="flex gap-3 pt-2">
              <Link href="/dashboard">
                <Button variant="outline" size="sm">
                  Return to Dashboard
                </Button>
              </Link>
              <Button variant="primary" size="sm" onClick={handleRunPrediction} isLoading={isRunning}>
                Retry Prediction
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Prediction Action Card (When no prediction yet) */}
      {!prediction && checkedForExisting && !isNoTrainedModel && (
        <Card className="text-center p-8 space-y-4">
          <Image
            src="/images/ai-analysis-loading.jpg"
            alt=""
            width={240}
            height={160}
            className="mx-auto h-32 w-auto rounded-2xl object-cover shadow-sm"
          />
          <div className="space-y-1 max-w-md mx-auto">
            <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100">Ready for AI Analysis</h3>
            <p className="text-xs text-slate-500">
              Laboratory data is validated. Click below to execute model inference and compute calibrated probability estimates.
            </p>
          </div>
          <Button
            variant="primary"
            size="lg"
            onClick={handleRunPrediction}
            isLoading={isRunning}
            className="bg-teal-700 hover:bg-teal-800 text-white"
          >
            Generate AI Prediction
          </Button>
        </Card>
      )}

      {error && !isNoTrainedModel && <Alert variant="danger" title="Prediction Error">{error}</Alert>}

      {/* Prediction Result Display Card */}
      {prediction && (
        <>
          <Image
            src="/images/assessment-complete.jpg"
            alt=""
            width={240}
            height={160}
            className="mx-auto h-24 w-auto rounded-2xl object-cover shadow-sm"
          />
          <PredictionCard
            prediction={prediction}
            visitId={visitId}
            riskLevel="moderate"
            requiresProfessionalReview={prediction.requires_professional_review ?? true}
          />
        </>
      )}

      <MedicalDisclaimer />
    </div>
  );
}

export default function PredictionPage() {
  return (
    <Suspense fallback={<div className="p-8 text-slate-500">Loading prediction workspace…</div>}>
      <PredictionPageInner />
    </Suspense>
  );
}
