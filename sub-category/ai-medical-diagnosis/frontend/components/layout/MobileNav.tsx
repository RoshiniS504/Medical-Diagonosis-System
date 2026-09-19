"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Activity, Home, History, User, X, PlusCircle, AlertCircle, ShieldCheck, Info } from "lucide-react";
import { Badge } from "../ui/Badge";

interface MobileNavProps {
  isOpen: boolean;
  onClose: () => void;
}

export function MobileNav({ isOpen, onClose }: MobileNavProps) {
  const pathname = usePathname();

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 lg:hidden">
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/50 backdrop-blur-sm transition-opacity"
        onClick={onClose}
      />

      {/* Drawer */}
      <aside className="fixed inset-y-0 left-0 w-72 bg-white dark:bg-slate-900 shadow-xl flex flex-col justify-between p-4 z-50">
        <div className="space-y-6">
          <div className="flex items-center justify-between border-b border-[hsl(var(--border))] pb-4">
            <Link href="/dashboard" onClick={onClose} className="flex items-center gap-2">
              <div className="p-1.5 rounded-[var(--radius)] bg-[hsl(var(--primary))] text-white">
                <Activity className="h-4 w-4" />
              </div>
              <span className="font-bold text-sm text-[hsl(var(--foreground))]">AI Medical System</span>
            </Link>
            <button
              onClick={onClose}
              className="p-1.5 rounded-[var(--radius)] text-[hsl(var(--muted))] hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          <Link
            href="/dashboard"
            onClick={onClose}
            className="flex items-center justify-center gap-2 w-full py-2.5 px-4 rounded-[var(--radius)] bg-[hsl(var(--primary))] text-white font-medium text-sm"
          >
            <PlusCircle className="h-4 w-4" />
            <span>Start New Assessment</span>
          </Link>

          <nav className="space-y-1">
            <Link
              href="/dashboard"
              onClick={onClose}
              className={`flex items-center gap-3 px-3 py-2 rounded-[var(--radius)] text-sm font-medium ${
                pathname === "/dashboard"
                  ? "bg-[hsl(var(--primary))]/10 text-[hsl(var(--primary))]"
                  : "text-[hsl(var(--muted))]"
              }`}
            >
              <Home className="h-4 w-4" />
              Dashboard
            </Link>
            <Link
              href="/visits"
              onClick={onClose}
              className={`flex items-center gap-3 px-3 py-2 rounded-[var(--radius)] text-sm font-medium ${
                pathname === "/visits"
                  ? "bg-[hsl(var(--primary))]/10 text-[hsl(var(--primary))]"
                  : "text-[hsl(var(--muted))]"
              }`}
            >
              <History className="h-4 w-4" />
              Visit History
            </Link>
            <Link
              href="/profile"
              onClick={onClose}
              className={`flex items-center gap-3 px-3 py-2 rounded-[var(--radius)] text-sm font-medium ${
                pathname === "/profile"
                  ? "bg-[hsl(var(--primary))]/10 text-[hsl(var(--primary))]"
                  : "text-[hsl(var(--muted))]"
              }`}
            >
              <User className="h-4 w-4" />
              Profile & Security
            </Link>
          </nav>

          <div>
            <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-[hsl(var(--muted))] mb-2">
              Resources
            </p>
            <nav className="space-y-1">
              <Link
                href="/privacy"
                onClick={onClose}
                className={`flex items-center gap-3 px-3 py-2 rounded-[var(--radius)] text-sm font-medium ${
                  pathname === "/privacy"
                    ? "bg-[hsl(var(--primary))]/10 text-[hsl(var(--primary))]"
                    : "text-[hsl(var(--muted))]"
                }`}
              >
                <ShieldCheck className="h-4 w-4" />
                Privacy Center
              </Link>
              <Link
                href="/limitations"
                onClick={onClose}
                className={`flex items-center gap-3 px-3 py-2 rounded-[var(--radius)] text-sm font-medium ${
                  pathname === "/limitations"
                    ? "bg-[hsl(var(--primary))]/10 text-[hsl(var(--primary))]"
                    : "text-[hsl(var(--muted))]"
                }`}
              >
                <Info className="h-4 w-4" />
                System Limitations
              </Link>
            </nav>
          </div>
        </div>

        <Link
          href="/limitations"
          onClick={onClose}
          className="block p-3 rounded-[var(--radius)] border border-amber-200 bg-amber-50 dark:border-amber-900/40 dark:bg-amber-950/20 text-xs"
        >
          <div className="flex items-center gap-1 font-semibold text-amber-900 dark:text-amber-200">
            <AlertCircle className="h-3.5 w-3.5 shrink-0" />
            <span>Academic Demonstration</span>
          </div>
          <p className="mt-1 text-[11px] text-amber-800 dark:text-amber-300">
            Decision support tool for research and evaluation — view full limitations.
          </p>
        </Link>
      </aside>
    </div>
  );
}
