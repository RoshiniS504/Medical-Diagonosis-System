"use client";

import React from "react";
import { Heart, Activity, Mic, ArrowRight } from "lucide-react";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "../ui/Card";
import { Button } from "../ui/Button";
import { Badge } from "../ui/Badge";
import type { ConditionType } from "@/types/symptom";

interface DiseaseCardProps {
  condition: ConditionType;
  isSelected: boolean;
  onSelect: (condition: ConditionType) => void;
  onStart: (condition: ConditionType) => void;
  isLoading?: boolean;
}

const CONDITION_CONFIG: Record<
  ConditionType,
  {
    title: string;
    description: string;
    inputMethod: string;
    datasetInfo: string;
    icon: React.ElementType;
    badgeText: string;
    ctaText: string;
  }
> = {
  heart_disease: {
    title: "Heart Disease",
    description: "Evaluates cardiovascular symptoms, resting blood pressure, cholesterol levels, and exercise ECG metrics.",
    inputMethod: "Structured Symptoms + Laboratory Data",
    datasetInfo: "Kaggle Heart Failure Dataset (918 samples)",
    icon: Heart,
    badgeText: "Clinical Lab Input",
    ctaText: "Start Heart Disease Assessment",
  },
  diabetes: {
    title: "Diabetes Mellitus",
    description: "Assesses glucose levels, BMI, blood pressure, insulin measurements, and metabolic risk indicators.",
    inputMethod: "Structured Symptoms + Laboratory Data",
    datasetInfo: "Pima Indians Diabetes Dataset (768 samples)",
    icon: Activity,
    badgeText: "Clinical Lab Input",
    ctaText: "Start Diabetes Assessment",
  },
  parkinsons: {
    title: "Parkinson's Disease",
    description: "Analyzes voice-acoustic features (jitter, shimmer, HNR, DFA) from sustained-vowel audio recordings.",
    inputMethod: "Voice-Acoustic Recording (Praat / nolds)",
    datasetInfo: "Oxford Voice Audio Dataset (195 recordings)",
    icon: Mic,
    badgeText: "Voice Assessment",
    ctaText: "Start Voice Assessment",
  },
};

export function DiseaseCard({
  condition,
  isSelected,
  onSelect,
  onStart,
  isLoading = false,
}: DiseaseCardProps) {
  const config = CONDITION_CONFIG[condition];
  const Icon = config.icon;

  return (
    <Card
      className={`cursor-pointer transition-all duration-200 hover:border-[hsl(var(--primary))] flex flex-col justify-between ${
        isSelected
          ? "border-2 border-[hsl(var(--primary))] shadow-md bg-sky-50/30 dark:bg-sky-950/20"
          : "border-[hsl(var(--border))]"
      }`}
      onClick={() => onSelect(condition)}
    >
      <CardHeader>
        <div className="flex items-center justify-between mb-2">
          <div
            className={`p-2.5 rounded-lg ${
              isSelected
                ? "bg-[hsl(var(--primary))] text-white"
                : "bg-slate-100 dark:bg-slate-800 text-[hsl(var(--primary))]"
            }`}
          >
            <Icon className="h-6 w-6" />
          </div>
          <Badge variant={condition === "parkinsons" ? "info" : "secondary"}>
            {config.badgeText}
          </Badge>
        </div>
        <CardTitle className="text-lg font-bold">{config.title}</CardTitle>
        <CardDescription className="text-xs leading-relaxed mt-1">
          {config.description}
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-3 text-xs text-[hsl(var(--muted))] pt-0">
        <div className="pt-3 border-t border-[hsl(var(--border))] space-y-1">
          <p className="font-semibold text-[hsl(var(--foreground))]">Assessment Inputs:</p>
          <p>{config.inputMethod}</p>
        </div>
        <div>
          <p className="font-semibold text-[hsl(var(--foreground))]">Reference Dataset:</p>
          <p className="font-mono text-[11px]">{config.datasetInfo}</p>
        </div>
      </CardContent>

      <CardFooter className="pt-2">
        <Button
          variant={isSelected ? "primary" : "outline"}
          className="w-full"
          isLoading={isLoading}
          onClick={(e) => {
            e.stopPropagation();
            onStart(condition);
          }}
          rightIcon={<ArrowRight className="h-4 w-4" />}
        >
          {config.ctaText}
        </Button>
      </CardFooter>
    </Card>
  );
}
