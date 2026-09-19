"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Clock } from "lucide-react";
import { clearToken, getToken, getTokenExpiryMs, renewSession } from "@/lib/auth";
import { Button } from "@/components/ui/Button";

const WARNING_THRESHOLD_MS = 5 * 60 * 1000; // show the warning in the last 5 minutes
const POLL_INTERVAL_MS = 15 * 1000;

/**
 * Proactive session-expiry warning (R2-04, review-brief §45: "if session is
 * about to expire, show a calm warning... never suddenly log the user out
 * without explanation"). A persistent banner, not a toast — it stays until
 * the user acts (renews) or the session actually expires, matching how
 * every other safety/status message in this product stays on-screen rather
 * than auto-dismissing.
 *
 * Mounted once in AppShell, for authenticated pages only. Reads the JWT's
 * own `exp` claim on a lightweight interval rather than a single `setTimeout`
 * scheduled at mount — a renewal (or a login on another tab) changes the
 * stored token out from under an already-running timer, and re-reading the
 * source of truth each tick is simpler than reconciling that.
 */
export function SessionExpiryWarning() {
  const router = useRouter();
  const [remainingMs, setRemainingMs] = useState<number | null>(null);
  const [isRenewing, setIsRenewing] = useState(false);
  const [renewError, setRenewError] = useState<string | null>(null);

  const handleExpired = useCallback(() => {
    clearToken();
    router.push("/login");
  }, [router]);

  useEffect(() => {
    function tick() {
      if (!getToken()) {
        setRemainingMs(null);
        return;
      }
      const expiryMs = getTokenExpiryMs();
      if (expiryMs === null) {
        setRemainingMs(null);
        return;
      }
      const remaining = expiryMs - Date.now();
      if (remaining <= 0) {
        handleExpired();
        return;
      }
      setRemainingMs(remaining);
    }

    tick();
    const interval = setInterval(tick, POLL_INTERVAL_MS);
    return () => clearInterval(interval);
  }, [handleExpired]);

  async function handleContinueSession() {
    setIsRenewing(true);
    setRenewError(null);
    try {
      await renewSession();
      setRemainingMs(null); // next tick re-reads the fresh expiry and hides the banner
    } catch {
      setRenewError("Couldn't extend your session. Please save your work and sign in again.");
    } finally {
      setIsRenewing(false);
    }
  }

  if (remainingMs === null || remainingMs > WARNING_THRESHOLD_MS) return null;

  const minutesLeft = Math.max(1, Math.ceil(remainingMs / 60000));

  return (
    <div
      role="alert"
      className="sticky top-16 z-20 mx-4 sm:mx-6 mt-3 flex flex-wrap items-center gap-3 rounded-[var(--radius)] border border-amber-200 bg-amber-50 dark:border-amber-900/40 dark:bg-amber-950/30 px-4 py-2.5 text-sm text-amber-900 dark:text-amber-200"
    >
      <Clock className="h-4 w-4 shrink-0" aria-hidden="true" />
      <span className="flex-1 min-w-[200px]">
        {renewError ?? (
          <>
            Your session will expire in about {minutesLeft} minute{minutesLeft === 1 ? "" : "s"}.
          </>
        )}
      </span>
      <Button variant="outline" size="sm" onClick={handleContinueSession} isLoading={isRenewing}>
        Continue Session
      </Button>
    </div>
  );
}
