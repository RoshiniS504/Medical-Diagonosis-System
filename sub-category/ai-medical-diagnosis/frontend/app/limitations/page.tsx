"use client";

import {
  AlertTriangle,
  Database,
  Users,
  Mic,
  ShieldAlert,
  HelpCircle,
  Stethoscope,
  FlaskConical,
} from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { MedicalDisclaimer } from "@/components/medical/MedicalDisclaimer";

interface LimitationItem {
  icon: React.ElementType;
  title: string;
  body: string;
}

const LIMITATIONS: LimitationItem[] = [
  {
    icon: AlertTriangle,
    title: "This is an academic demonstration, not a medical device",
    body: "The system has not been certified, regulated, or clinically validated as a diagnostic device. It exists to demonstrate a decision-support architecture — rule-based reasoning, calibrated ML prediction, explainability, and risk escalation working together — not to provide clinical-grade accuracy.",
  },
  {
    icon: Database,
    title: "Small, public research datasets",
    body: "Heart disease: 918 records. Diabetes: 768 records. Parkinson's: 195 voice recordings from only 31 subjects. All three are small by clinical-research standards, and every prediction is only as generalizable as these datasets are — which is limited.",
  },
  {
    icon: Users,
    title: "Datasets are not representative of the general population",
    body: "The diabetes dataset (Pima Indians Diabetes Database) consists exclusively of adult female patients of Pima Indian heritage — a prediction for anyone outside that population is extrapolating well beyond what the model was trained on. The Parkinson's dataset consists of English-speaking subjects with an existing diagnosis, recorded as sustained vowel phonation only — not natural speech, other languages, or undiagnosed early-stage presentations.",
  },
  {
    icon: FlaskConical,
    title: "No clinical validation has been performed",
    body: "\"Calibrated confidence\" describes statistical calibration — how well a model's stated probability matches its own test-set accuracy — never clinical validity. A model can be well-calibrated on its own held-out data while remaining completely unvalidated for real clinical decision-making.",
  },
  {
    icon: Mic,
    title: "Parkinson's voice analysis is incomplete by design",
    body: "18 of 22 model input features are computed with established signal-processing libraries. The remaining 4 (RPDE, spread1, spread2, PPE) have no established open-source implementation and are never approximated — they are left honestly missing rather than estimated with an unvalidated, potentially misleading reimplementation.",
  },
  {
    icon: ShieldAlert,
    title: "Emergency detection is not exhaustive",
    body: "The system recognizes only a small, explicitly configured list of emergency symptom patterns (e.g. severe chest pain, severe shortness of breath). It does not claim to detect every possible medical emergency, and a diabetes or Parkinson's assessment does not currently have condition-specific emergency patterns of its own (e.g. diabetic ketoacidosis is not modeled). If you are experiencing a medical emergency, seek immediate emergency care regardless of what this system shows.",
  },
  {
    icon: HelpCircle,
    title: "Fairness across demographic groups cannot be meaningfully evaluated",
    body: "The datasets are too small to break down performance by demographic subgroup with any statistical reliability. Rather than present a fairness claim that isn't backed by real analysis, this is stated plainly as a limitation.",
  },
  {
    icon: Stethoscope,
    title: "Every prediction expects professional review",
    body: "A prediction is an estimated probability with a calibrated confidence label, not a diagnosis. High-risk or uncertain results are explicitly flagged for professional review — the system is designed to escalate to a human, not replace one.",
  },
];

interface ModelCard {
  condition: string;
  dataset: string;
  records: string;
  features: string;
  populationCaveat: string;
  algorithms: string;
  evaluation: string;
}

const MODEL_CARDS: ModelCard[] = [
  {
    condition: "Heart Disease",
    dataset: "Kaggle \"Heart Failure Prediction\" (heart.csv) — community dataset, no formal license file, academic use only.",
    records: "918 records, 0 exact duplicates.",
    features: "11 features — all derivable from patient profile, structured symptoms, and laboratory entry.",
    populationCaveat: "Source cohort demographics not independently verified beyond what the dataset itself documents.",
    algorithms: "Logistic Regression, Random Forest, and Gradient Boosting evaluated; the highest validation ROC-AUC is selected, then Platt-scale calibrated (CalibratedClassifierCV) before deployment — never used uncalibrated.",
    evaluation: "Training code is complete but has not been executed in this environment — no accuracy, precision, recall, or ROC-AUC figures exist yet for this condition. This page will only ever show a real, run number, never a placeholder presented as one.",
  },
  {
    condition: "Diabetes",
    dataset: "Pima Indians Diabetes Database — public research dataset, academic use only.",
    records: "768 records (500 negative, 268 positive).",
    features: "8 features — 7 via laboratory entry, 1 (age) via patient profile.",
    populationCaveat: "Exclusively adult female patients of Pima Indian heritage — not representative of the general population.",
    algorithms: "Same model-selection and calibration process as heart disease, evaluated independently on this dataset.",
    evaluation: "Training code is complete but has not been executed in this environment — same honest \"not yet run\" status as heart disease.",
  },
  {
    condition: "Parkinson's (Voice)",
    dataset: "Oxford Parkinson's Disease Detection Dataset — public research dataset, academic use only.",
    records: "195 recordings from 31 subjects (repeated measures — training/validation/test splits are grouped by subject so no individual's voice appears in more than one split).",
    features: "22 features — 18 computed via praat-parselmouth/nolds; RPDE, spread1, spread2, PPE are permanently unimplemented (no established library equivalent).",
    populationCaveat: "English-speaking subjects, all with an existing Parkinson's diagnosis, sustained-vowel phonation only — not natural speech or undiagnosed early-stage presentations.",
    algorithms: "Same model-selection and calibration process, evaluated independently on this dataset.",
    evaluation: "Training code is complete but has not been executed in this environment — same honest \"not yet run\" status as the other two conditions.",
  },
];

export default function LimitationsPage() {
  return (
    <div className="space-y-8 max-w-3xl mx-auto">
      <div className="space-y-1 border-b border-[hsl(var(--border))] pb-4">
        <div className="flex items-center gap-2">
          <AlertTriangle className="h-5 w-5 text-amber-600 dark:text-amber-400" />
          <h1 className="text-2xl font-bold text-[hsl(var(--foreground))]">System Limitations</h1>
        </div>
        <p className="text-sm text-[hsl(var(--muted))] leading-relaxed">
          A complex system is only trustworthy if its limits are visible, not hidden. These are stated
          plainly, not buried in a footer.
        </p>
      </div>

      <div className="space-y-3">
        {LIMITATIONS.map((item) => {
          const Icon = item.icon;
          return (
            <Card key={item.title}>
              <CardContent className="p-4 flex gap-3">
                <div className="shrink-0 h-9 w-9 rounded-full bg-amber-50 dark:bg-amber-950/40 text-amber-600 dark:text-amber-400 flex items-center justify-center">
                  <Icon className="h-4.5 w-4.5" aria-hidden="true" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-[hsl(var(--foreground))]">{item.title}</h3>
                  <p className="text-sm text-[hsl(var(--muted))] leading-relaxed mt-0.5">{item.body}</p>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Technical / evaluator section */}
      <section className="space-y-3 pt-2">
        <div className="flex items-center gap-2">
          <h2 className="text-lg font-bold text-[hsl(var(--foreground))]">Model Information</h2>
          <Badge variant="secondary" size="sm">Technical detail</Badge>
        </div>
        <p className="text-xs text-[hsl(var(--muted))]">
          Per-condition dataset, feature, and evaluation-methodology detail — for evaluators and anyone who
          wants the full picture behind the plain-language limitations above.
        </p>

        <div className="space-y-4">
          {MODEL_CARDS.map((card) => (
            <Card key={card.condition}>
              <CardHeader>
                <CardTitle className="text-base">{card.condition}</CardTitle>
                <CardDescription>{card.dataset}</CardDescription>
              </CardHeader>
              <CardContent className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-3 text-xs">
                <div>
                  <p className="font-semibold text-[hsl(var(--foreground))] mb-0.5">Records</p>
                  <p className="text-[hsl(var(--muted))]">{card.records}</p>
                </div>
                <div>
                  <p className="font-semibold text-[hsl(var(--foreground))] mb-0.5">Features</p>
                  <p className="text-[hsl(var(--muted))]">{card.features}</p>
                </div>
                <div className="sm:col-span-2">
                  <p className="font-semibold text-[hsl(var(--foreground))] mb-0.5">Population caveat</p>
                  <p className="text-[hsl(var(--muted))]">{card.populationCaveat}</p>
                </div>
                <div className="sm:col-span-2">
                  <p className="font-semibold text-[hsl(var(--foreground))] mb-0.5">Algorithms &amp; calibration</p>
                  <p className="text-[hsl(var(--muted))]">{card.algorithms}</p>
                </div>
                <div className="sm:col-span-2 pt-1 border-t border-[hsl(var(--border))]">
                  <p className="font-semibold text-[hsl(var(--foreground))] mb-0.5">Evaluation status</p>
                  <p className="text-[hsl(var(--muted))]">{card.evaluation}</p>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      <MedicalDisclaimer />
    </div>
  );
}
