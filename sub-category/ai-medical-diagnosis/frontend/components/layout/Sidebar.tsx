"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  Home,
  PlusCircle,
  User,
  History,
  AlertCircle,
  ShieldCheck,
  Info,
  CalendarDays,
  FileText,
  Stethoscope,
  HelpCircle,
  Users,
  Brain,
  Database,
  SlidersHorizontal,
  FileSearch,
  Server,
  Layers
} from "lucide-react";

interface NavItem {
  name: string;
  href: string;
  icon: React.ElementType;
}

const patientNavItems: NavItem[] = [
  { name: "Dashboard", href: "/dashboard", icon: Home },
  { name: "Medical History", href: "/visits", icon: History },
  { name: "Appointments", href: "/appointments", icon: CalendarDays },
  { name: "Doctor Directory", href: "/doctors", icon: Stethoscope },
  { name: "Reports", href: "/reports", icon: FileText },
  { name: "Profile & Security", href: "/profile", icon: User },
];

const patientResourceItems: NavItem[] = [
  { name: "Privacy Center", href: "/privacy", icon: ShieldCheck },
  { name: "System Limitations", href: "/limitations", icon: Info },
  { name: "Help & Support", href: "/help", icon: HelpCircle },
];

const doctorNavItems: NavItem[] = [
  { name: "Doctor Dashboard", href: "/doctor/dashboard", icon: Home },
  { name: "Appointments", href: "/doctor/appointments", icon: CalendarDays },
  { name: "Patient Cases", href: "/doctor/patients", icon: Users },
  { name: "Practitioner Profile", href: "/doctor/profile", icon: User },
];

const adminNavItems: NavItem[] = [
  { name: "Admin Dashboard", href: "/admin/dashboard", icon: Home },
  { name: "Model Registry", href: "/admin/models", icon: Brain },
  { name: "Datasets", href: "/admin/datasets", icon: Database },
  { name: "Rule Engine", href: "/admin/rules", icon: SlidersHorizontal },
  { name: "Global SHAP", href: "/admin/explainability", icon: Layers },
  { name: "Audit Trail", href: "/admin/audit", icon: FileSearch },
  { name: "System Health", href: "/admin/health", icon: Server },
];

export function Sidebar() {
  const pathname = usePathname();

  const isDoctorRoute = pathname.startsWith("/doctor");
  const isAdminRoute = pathname.startsWith("/admin");

  const currentNavItems = isAdminRoute
    ? adminNavItems
    : isDoctorRoute
    ? doctorNavItems
    : patientNavItems;

  const title = isAdminRoute
    ? "Evaluator Portal"
    : isDoctorRoute
    ? "Clinical Portal"
    : "AI Medical Platform";

  const subtitle = isAdminRoute
    ? "Governance & System Audit"
    : isDoctorRoute
    ? "Practitioner Decision Support"
    : "Decision Support System";

  return (
    <aside className="hidden lg:flex flex-col w-64 border-r border-[hsl(var(--border))] bg-white dark:bg-slate-900 min-h-screen shrink-0">
      {/* Brand Header */}
      <div className="p-6 border-b border-[hsl(var(--border))]">
        <Link
          href={isAdminRoute ? "/admin/dashboard" : isDoctorRoute ? "/doctor/dashboard" : "/dashboard"}
          className="flex items-center gap-3"
        >
          <div className={`p-2 rounded-[var(--radius)] text-white ${isAdminRoute ? "bg-purple-600" : isDoctorRoute ? "bg-blue-600" : "bg-[hsl(var(--primary))]"}`}>
            <Activity className="h-5 w-5" />
          </div>
          <div>
            <h1 className="font-bold text-sm leading-tight text-[hsl(var(--foreground))]">
              {title}
            </h1>
            <p className="text-[11px] text-[hsl(var(--muted))]">{subtitle}</p>
          </div>
        </Link>
      </div>

      {/* Navigation Sections */}
      <div className="flex-1 flex flex-col justify-between p-4 space-y-6 overflow-y-auto">
        <div className="space-y-6">
          {!isDoctorRoute && !isAdminRoute && (
            <Link
              href="/dashboard"
              className="flex items-center justify-center gap-2 w-full py-2.5 px-4 rounded-[var(--radius)] bg-[hsl(var(--primary))] text-white font-medium text-sm shadow-sm hover:opacity-90 transition-opacity"
            >
              <PlusCircle className="h-4 w-4" />
              <span>New Assessment</span>
            </Link>
          )}

          {/* Core Navigation */}
          <div>
            <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-[hsl(var(--muted))] mb-2">
              {isAdminRoute ? "Governance" : isDoctorRoute ? "Clinical Tools" : "Main Menu"}
            </p>
            <nav className="space-y-1">
              {currentNavItems.map((item) => {
                const isActive = pathname === item.href || (item.href !== "/dashboard" && pathname.startsWith(item.href));
                const Icon = item.icon;
                return (
                  <Link
                    key={item.name}
                    href={item.href}
                    className={`flex items-center gap-3 px-3 py-2 rounded-[var(--radius)] text-sm font-medium transition-colors ${
                      isActive
                        ? "bg-teal-50 dark:bg-teal-950/60 text-teal-700 dark:text-teal-300 font-semibold"
                        : "text-[hsl(var(--muted))] hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-[hsl(var(--foreground))]"
                    }`}
                  >
                    <Icon className={`h-4 w-4 shrink-0 ${isActive ? "text-teal-600 dark:text-teal-400" : ""}`} />
                    <span>{item.name}</span>
                  </Link>
                );
              })}
            </nav>
          </div>

          {/* Patient Resources (Only shown for patient views) */}
          {!isDoctorRoute && !isAdminRoute && (
            <div>
              <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-[hsl(var(--muted))] mb-2">
                Resources
              </p>
              <nav className="space-y-1">
                {patientResourceItems.map((item) => {
                  const isActive = pathname === item.href;
                  const Icon = item.icon;
                  return (
                    <Link
                      key={item.name}
                      href={item.href}
                      className={`flex items-center gap-3 px-3 py-2 rounded-[var(--radius)] text-sm font-medium transition-colors ${
                        isActive
                          ? "bg-teal-50 dark:bg-teal-950/60 text-teal-700 dark:text-teal-300 font-semibold"
                          : "text-[hsl(var(--muted))] hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-[hsl(var(--foreground))]"
                      }`}
                    >
                      <Icon className="h-4 w-4 shrink-0" />
                      <span>{item.name}</span>
                    </Link>
                  );
                })}
              </nav>
            </div>
          )}
        </div>

        {/* Academic Notice Box */}
        <Link
          href="/limitations"
          className="block p-3.5 rounded-[var(--radius)] border border-amber-200 bg-amber-50 dark:border-amber-900/40 dark:bg-amber-950/20 text-amber-900 dark:text-amber-200 text-xs space-y-1 hover:border-amber-300 dark:hover:border-amber-800 transition-colors"
        >
          <div className="flex items-center gap-1.5 font-semibold text-[11px]">
            <AlertCircle className="h-3.5 w-3.5 text-amber-600 shrink-0" />
            <span>Academic Demonstration</span>
          </div>
          <p className="text-[11px] leading-tight text-amber-800 dark:text-amber-300 opacity-90">
            Decision support tool for academic review. Not a diagnostic device — view full limitations.
          </p>
        </Link>
      </div>
    </aside>
  );
}
