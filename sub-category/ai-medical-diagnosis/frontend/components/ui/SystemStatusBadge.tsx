"use client";

import React from "react";
import { Badge } from "./Badge";

export type SystemStatusType =
  | "OPERATIONAL"
  | "AVAILABLE"
  | "PROCESSING"
  | "NOT_TRAINED"
  | "PLANNED"
  | "ERROR";

export interface SystemStatusBadgeProps {
  status: SystemStatusType;
  label?: string;
}

export function SystemStatusBadge({ status, label }: SystemStatusBadgeProps) {
  const statusConfig: Record<
    SystemStatusType,
    { badgeVariant: "success" | "warning" | "danger" | "secondary" | "info"; dotColor: string; defaultLabel: string }
  > = {
    OPERATIONAL: { badgeVariant: "success", dotColor: "bg-emerald-400 animate-pulse", defaultLabel: "Operational" },
    AVAILABLE: { badgeVariant: "success", dotColor: "bg-emerald-400", defaultLabel: "Available" },
    PROCESSING: { badgeVariant: "info", dotColor: "bg-sky-400 animate-ping", defaultLabel: "Processing" },
    NOT_TRAINED: { badgeVariant: "warning", dotColor: "bg-amber-400", defaultLabel: "Not Trained (503)" },
    PLANNED: { badgeVariant: "secondary", dotColor: "bg-slate-400", defaultLabel: "Planned Phase" },
    ERROR: { badgeVariant: "danger", dotColor: "bg-rose-400", defaultLabel: "System Error" },
  };

  const config = statusConfig[status] || statusConfig.PLANNED;

  return (
    <Badge variant={config.badgeVariant} className="gap-1.5 font-mono text-[11px] tracking-tight">
      <span className={`h-2 w-2 rounded-full ${config.dotColor}`} />
      <span>{label ?? config.defaultLabel}</span>
    </Badge>
  );
}
