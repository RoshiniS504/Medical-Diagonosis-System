"use client";

import React, { useEffect, useRef } from "react";
import { AlertTriangle } from "lucide-react";
import { Button } from "./Button";

export interface ConfirmationDialogProps {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  cancelLabel?: string;
  /** Red confirm button + warning icon for a destructive action (§44:
   * "use confirmation for destructive actions... do not ask confirmation
   * for harmless navigation"). Non-destructive confirmations (rare in this
   * product) can omit this for a neutral primary button instead. */
  destructive?: boolean;
  isLoading?: boolean;
  /** Shown inline when the confirmed action itself failed — the dialog
   * stays open (never silently closes on error) so the user can retry
   * without re-triggering the confirmation from scratch. */
  error?: string | null;
  onConfirm: () => void;
  onCancel: () => void;
}

/**
 * A single, reusable confirmation modal — not a bespoke dialog per feature.
 * Reserved for destructive/hard-to-reverse actions (§43/§44 of the review
 * briefs: "Modal: Confirmation / focused task... do not use modals for
 * everything"); everything else in this product stays inline or on its own
 * page, matching how the rest of this codebase already avoids modals for
 * routine navigation.
 */
export function ConfirmationDialog({
  open,
  title,
  description,
  confirmLabel = "Confirm",
  cancelLabel = "Cancel",
  destructive = false,
  isLoading = false,
  error = null,
  onConfirm,
  onCancel,
}: ConfirmationDialogProps) {
  const confirmButtonRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    confirmButtonRef.current?.focus();

    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape" && !isLoading) onCancel();
    }
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div
        className="fixed inset-0 bg-black/50 backdrop-blur-sm"
        onClick={() => !isLoading && onCancel()}
        aria-hidden="true"
      />
      <div
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="confirmation-dialog-title"
        aria-describedby="confirmation-dialog-description"
        className="relative w-full max-w-sm rounded-[var(--radius-md)] border border-[hsl(var(--border))] bg-white dark:bg-slate-900 shadow-[var(--shadow-md)] p-6 space-y-4"
      >
        <div className="flex items-start gap-3">
          {destructive && (
            <div className="shrink-0 h-9 w-9 rounded-full bg-[hsl(var(--risk-high-surface))] text-[hsl(var(--risk-high))] flex items-center justify-center">
              <AlertTriangle className="h-4.5 w-4.5" aria-hidden="true" />
            </div>
          )}
          <div className="space-y-1">
            <h2 id="confirmation-dialog-title" className="text-base font-semibold text-[hsl(var(--foreground))]">
              {title}
            </h2>
            <p id="confirmation-dialog-description" className="text-sm text-[hsl(var(--muted))] leading-relaxed">
              {description}
            </p>
          </div>
        </div>
        {error && (
          <p role="alert" className="text-sm text-[hsl(var(--risk-high))] bg-[hsl(var(--risk-high-surface))] rounded-[var(--radius)] px-3 py-2">
            {error}
          </p>
        )}
        <div className="flex justify-end gap-3 pt-1">
          <Button variant="outline" onClick={onCancel} disabled={isLoading}>
            {cancelLabel}
          </Button>
          <Button
            ref={confirmButtonRef}
            variant={destructive ? "danger" : "primary"}
            onClick={onConfirm}
            isLoading={isLoading}
          >
            {confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  );
}
