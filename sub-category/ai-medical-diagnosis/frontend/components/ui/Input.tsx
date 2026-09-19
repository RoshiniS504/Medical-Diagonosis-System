"use client";

import React from "react";

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  helperText?: string;
}

export const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({ className = "", label, error, helperText, id, ...props }, ref) => {
    const inputId = id || (label ? label.toLowerCase().replace(/\s+/g, "-") : undefined);

    return (
      <div className="flex flex-col space-y-1.5 w-full">
        {label && (
          <label htmlFor={inputId} className="text-xs font-semibold uppercase tracking-wider text-[hsl(var(--foreground))]">
            {label}
            {props.required && <span className="text-[hsl(var(--risk-high))] ml-1">*</span>}
          </label>
        )}
        <input
          id={inputId}
          ref={ref}
          className={`h-10 w-full rounded-[var(--radius)] border border-[hsl(var(--border))] bg-white dark:bg-slate-900 px-3 py-2 text-sm transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--primary))] focus-visible:border-transparent disabled:cursor-not-allowed disabled:opacity-50 ${
            error ? "border-[hsl(var(--risk-high))] focus-visible:ring-[hsl(var(--risk-high))]" : ""
          } ${className}`}
          {...props}
        />
        {error ? (
          <p className="text-xs text-[hsl(var(--risk-high))] font-medium">{error}</p>
        ) : (
          helperText && <p className="text-xs text-[hsl(var(--muted))]">{helperText}</p>
        )}
      </div>
    );
  }
);

Input.displayName = "Input";
