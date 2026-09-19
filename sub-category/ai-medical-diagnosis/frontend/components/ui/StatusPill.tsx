"use client";

import React from "react";
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  HelpCircle,
  Shield,
  ShieldAlert,
  ShieldCheck,
  type LucideIcon,
} from "lucide-react";

/**
 * Icon + text + soft tinted background, always together — never color
 * alone (design brief §4/§33/§62: "each semantic color must have: icon,
 * text, optional background" and "never communicate medical meaning using
 * color alone"). One shared primitive so confidence, risk, and validation
 * status never drift into slightly different visual languages page to page.
 */
export type StatusTone = "ok" | "warning" | "danger" | "neutral";

const TONE_STYLES: Record<StatusTone, string> = {
  ok: "bg-[hsl(var(--risk-low-surface))] text-[hsl(var(--risk-low))]",
  warning: "bg-[hsl(var(--risk-moderate-surface))] text-[hsl(var(--risk-moderate))]",
  danger: "bg-[hsl(var(--risk-high-surface))] text-[hsl(var(--risk-high))]",
  neutral: "bg-[hsl(var(--risk-uncertain-surface))] text-[hsl(var(--risk-uncertain))]",
};

export interface StatusPillProps {
  tone: StatusTone;
  icon: LucideIcon;
  label: string;
  size?: "sm" | "md";
  className?: string;
}

export function StatusPill({ tone, icon: Icon, label, size = "md", className = "" }: StatusPillProps) {
  const sizeStyles = size === "sm" ? "text-xs px-2.5 py-1 gap-1.5" : "text-sm px-3.5 py-1.5 gap-2";
  const iconSize = size === "sm" ? "h-3.5 w-3.5" : "h-4 w-4";
  return (
    <span
      className={`inline-flex items-center rounded-full font-semibold ${sizeStyles} ${TONE_STYLES[tone]} ${className}`}
    >
      <Icon className={`${iconSize} shrink-0`} aria-hidden="true" />
      {label}
    </span>
  );
}

// --- Condition-specific resolvers: label string -> {tone, icon, label} ---
// Kept alongside the component (an icon choice is a presentation decision)
// rather than in lib/predictionLabels.ts (which owns the label *text*).

const CONFIDENCE_TEXT: Record<string, string> = {
  HIGH: "High Confidence",
  MODERATE: "Moderate Confidence",
  LOW: "Low Confidence",
  INSUFFICIENT_INFORMATION: "Insufficient Information",
};

const CONFIDENCE_TONE: Record<string, StatusTone> = {
  HIGH: "ok",
  MODERATE: "warning",
  // Low confidence is uncertain, not itself dangerous — "danger" stays
  // reserved for the risk axis (HIGH risk) so a red pill always means the
  // same thing everywhere in the product, never confidence alone.
  LOW: "warning",
  INSUFFICIENT_INFORMATION: "neutral",
};

const CONFIDENCE_ICON: Record<string, LucideIcon> = {
  HIGH: CheckCircle2,
  MODERATE: AlertCircle,
  LOW: AlertTriangle,
  INSUFFICIENT_INFORMATION: HelpCircle,
};

export function getConfidencePillProps(confidenceLabel: string): StatusPillProps {
  return {
    tone: CONFIDENCE_TONE[confidenceLabel] ?? "neutral",
    icon: CONFIDENCE_ICON[confidenceLabel] ?? HelpCircle,
    label: CONFIDENCE_TEXT[confidenceLabel] ?? confidenceLabel,
  };
}

const RISK_TEXT: Record<string, string> = {
  LOW: "Low Risk",
  MODERATE: "Moderate Risk",
  HIGH: "High Risk",
  UNCERTAIN: "Uncertain Risk",
};

const RISK_TONE: Record<string, StatusTone> = {
  LOW: "ok",
  MODERATE: "warning",
  HIGH: "danger",
  UNCERTAIN: "neutral",
};

const RISK_ICON: Record<string, LucideIcon> = {
  LOW: ShieldCheck,
  MODERATE: ShieldAlert,
  HIGH: ShieldAlert,
  UNCERTAIN: Shield,
};

export function getRiskPillProps(riskLevel: string): StatusPillProps {
  return {
    tone: RISK_TONE[riskLevel] ?? "neutral",
    icon: RISK_ICON[riskLevel] ?? Shield,
    label: RISK_TEXT[riskLevel] ?? riskLevel,
  };
}
