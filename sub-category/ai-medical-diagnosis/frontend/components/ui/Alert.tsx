"use client";

import React from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, Info } from "lucide-react";

export interface AlertProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: "info" | "success" | "warning" | "danger";
  title?: string;
  icon?: React.ReactNode;
}

export function Alert({
  className = "",
  variant = "info",
  title,
  icon,
  children,
  ...props
}: AlertProps) {
  const variantStyles = {
    info: "border-sky-200 bg-sky-50 text-sky-900 dark:border-sky-900/50 dark:bg-sky-950/40 dark:text-sky-200",
    success:
      "border-emerald-200 bg-emerald-50 text-emerald-900 dark:border-emerald-900/50 dark:bg-emerald-950/40 dark:text-emerald-200",
    warning:
      "border-amber-200 bg-amber-50 text-amber-900 dark:border-amber-900/50 dark:bg-amber-950/40 dark:text-amber-200",
    danger:
      "border-[hsl(var(--risk-high))] bg-[hsl(var(--risk-high-surface))] text-rose-900 dark:text-rose-200",
  };

  const defaultIcons = {
    info: <Info className="h-5 w-5 text-sky-600 dark:text-sky-400 shrink-0" />,
    success: <CheckCircle2 className="h-5 w-5 text-emerald-600 dark:text-emerald-400 shrink-0" />,
    warning: <AlertTriangle className="h-5 w-5 text-amber-600 dark:text-amber-400 shrink-0" />,
    danger: <AlertCircle className="h-5 w-5 text-[hsl(var(--risk-high))] shrink-0" />,
  };

  return (
    <div
      role="alert"
      className={`flex items-start gap-3 rounded-[var(--radius)] border p-4 text-sm ${variantStyles[variant]} ${className}`}
      {...props}
    >
      {icon ?? defaultIcons[variant]}
      <div className="flex-1 space-y-1">
        {title && <h5 className="font-semibold leading-tight">{title}</h5>}
        <div className="text-xs sm:text-sm leading-relaxed">{children}</div>
      </div>
    </div>
  );
}
