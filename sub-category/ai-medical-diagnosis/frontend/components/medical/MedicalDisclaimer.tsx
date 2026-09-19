"use client";

import React from "react";
import { AlertCircle } from "lucide-react";

interface MedicalDisclaimerProps {
  variant?: "inline" | "box";
  contextText?: string;
}

export function MedicalDisclaimer({
  variant = "box",
  contextText = "This system provides AI-assisted decision-support information for demonstration and educational purposes. It is not a substitute for professional medical diagnosis, treatment, or emergency care.",
}: MedicalDisclaimerProps) {
  if (variant === "inline") {
    return (
      <p className="text-xs text-[hsl(var(--muted))] flex items-center gap-1.5 leading-normal">
        <AlertCircle className="h-3.5 w-3.5 shrink-0 text-amber-500" />
        <span>{contextText}</span>
      </p>
    );
  }

  return (
    <footer className="mt-8 rounded-[var(--radius)] border border-amber-200 bg-amber-50/70 dark:border-amber-900/40 dark:bg-amber-950/30 p-4 text-xs text-amber-900 dark:text-amber-200 flex items-start gap-3">
      <AlertCircle className="h-4 w-4 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
      <div className="space-y-1">
        <p className="font-semibold text-amber-950 dark:text-amber-100">Medical Decision-Support Notice</p>
        <p className="leading-relaxed opacity-90">{contextText}</p>
      </div>
    </footer>
  );
}
