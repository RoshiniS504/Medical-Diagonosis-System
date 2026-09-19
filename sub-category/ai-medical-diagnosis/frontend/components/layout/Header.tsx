"use client";

import { useEffect, useState } from "react";
import { useRouter, usePathname } from "next/navigation";
import { LogOut, Menu, ShieldCheck } from "lucide-react";
import { fetchMyProfile, getToken, logout } from "@/lib/auth";
import type { PatientProfile } from "@/types/auth";
import { Button } from "../ui/Button";

interface HeaderProps {
  onMobileMenuToggle?: () => void;
}

// Longest/most-specific prefix wins — checked in this order, so
// "/visits/compare" resolves before the plainer "/visits" entry.
const PAGE_TITLES: [prefix: string, title: string][] = [
  ["/dashboard", "Overview"],
  ["/visits/compare", "Compare Visits"],
  ["/visits", "Visit History"],
  ["/symptoms", "Symptoms"],
  ["/tests", "Recommended Tests"],
  ["/laboratory", "Laboratory Results"],
  ["/voice", "Voice Assessment"],
  ["/prediction", "Prediction"],
  ["/explanation", "Explanation"],
  ["/risk", "Risk Assessment"],
  ["/conversation", "Conversation"],
  ["/profile", "Profile & Security"],
];

function pageTitleFor(pathname: string): string {
  const match = PAGE_TITLES.find(([prefix]) => pathname.startsWith(prefix));
  return match?.[1] ?? "Decision Support";
}

export function Header({ onMobileMenuToggle }: HeaderProps) {
  const router = useRouter();
  const pathname = usePathname();
  const [profile, setProfile] = useState<PatientProfile | null>(null);

  useEffect(() => {
    if (getToken()) {
      fetchMyProfile()
        .then(setProfile)
        .catch(() => {
          // Silent catch for non-authenticated pages
        });
    }
  }, [pathname]);

  const handleLogout = () => {
    logout();
    router.push("/login");
  };

  return (
    <header className="sticky top-0 z-30 flex h-16 w-full items-center justify-between border-b border-[hsl(var(--border))] bg-white/80 dark:bg-slate-900/80 px-4 sm:px-6 backdrop-blur-md">
      {/* Mobile Menu Toggle & Title */}
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onMobileMenuToggle}
          className="p-2 rounded-[var(--radius)] text-[hsl(var(--muted))] hover:bg-slate-100 dark:hover:bg-slate-800 lg:hidden"
          aria-label="Open Navigation Menu"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-[hsl(var(--primary))] shrink-0" />
          <h1 className="text-sm sm:text-base font-semibold text-[hsl(var(--foreground))]">
            {pageTitleFor(pathname)}
          </h1>
        </div>
      </div>

      {/* User Actions */}
      <div className="flex items-center gap-3">
        {profile ? (
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2 text-right">
              <div className="hidden md:block">
                <p className="text-xs font-semibold text-[hsl(var(--foreground))]">{profile.full_name}</p>
                <p className="text-[10px] text-[hsl(var(--muted))]">{profile.email}</p>
              </div>
              <div className="h-8 w-8 rounded-full bg-[hsl(var(--primary))]/10 text-[hsl(var(--primary))] flex items-center justify-center font-bold text-xs">
                {profile.full_name.charAt(0).toUpperCase()}
              </div>
            </div>

            <Button
              variant="ghost"
              size="sm"
              onClick={handleLogout}
              className="text-[hsl(var(--muted))] hover:text-[hsl(var(--risk-high))]"
              title="Log out"
            >
              <LogOut className="h-4 w-4" />
              <span className="hidden sm:inline">Logout</span>
            </Button>
          </div>
        ) : (
          <div className="flex items-center gap-2">
            <Button variant="ghost" size="sm" onClick={() => router.push("/login")}>
              Sign In
            </Button>
            <Button variant="primary" size="sm" onClick={() => router.push("/register")}>
              Register
            </Button>
          </div>
        )}
      </div>
    </header>
  );
}
