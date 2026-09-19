"use client";

import Image from "next/image";
import Link from "next/link";
import {
  ShieldCheck,
  Database,
  Clock,
  Trash2,
  MessageCircle,
  Mic,
  ClipboardList,
  KeyRound,
} from "lucide-react";

import { PRIVACY_NOTICE_SECTIONS, CURRENT_CONSENT_NOTICE_VERSION } from "@/lib/consent";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { MedicalDisclaimer } from "@/components/medical/MedicalDisclaimer";

const LIFECYCLE_STAGES = [
  "Collection",
  "Validation",
  "Processing",
  "Storage",
  "Retrieval",
  "Prediction",
  "Report",
  "Audit",
  "Retention",
  "Deletion",
];

export default function PrivacyPage() {
  return (
    <div className="space-y-6 max-w-3xl mx-auto">
      <div className="flex items-center gap-6 border-b border-[hsl(var(--border))] pb-4">
        <div className="space-y-1 flex-1">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-[hsl(var(--primary))]" />
            <h1 className="text-2xl font-bold text-[hsl(var(--foreground))]">Privacy Center</h1>
          </div>
          <p className="text-sm text-[hsl(var(--muted))] leading-relaxed">
            What this system collects, why, where it goes, and what you control — in plain language. This is
            the same notice you acknowledged at registration (version {CURRENT_CONSENT_NOTICE_VERSION}), expanded
            with more detail.
          </p>
        </div>
        <Image
          src="/images/privacy-security-infographic.jpg"
          alt=""
          width={240}
          height={160}
          className="hidden sm:block h-32 w-auto shrink-0 rounded-2xl object-cover shadow-sm"
        />
      </div>

      {/* The registration notice, verbatim */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">The notice you agreed to</CardTitle>
          <CardDescription>Version {CURRENT_CONSENT_NOTICE_VERSION}, recorded with a timestamp when you registered.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {PRIVACY_NOTICE_SECTIONS.map((section) => (
            <div key={section.title}>
              <h3 className="text-sm font-semibold text-[hsl(var(--foreground))]">{section.title}</h3>
              <p className="text-sm text-[hsl(var(--muted))] leading-relaxed mt-0.5">{section.body}</p>
            </div>
          ))}
        </CardContent>
      </Card>

      {/* Data lifecycle */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <ClipboardList className="h-4 w-4 text-[hsl(var(--primary))]" />
            <CardTitle className="text-base">How your data moves through the system</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            {LIFECYCLE_STAGES.map((stage, i) => (
              <span key={stage} className="flex items-center gap-2">
                <span className="px-2.5 py-1 rounded-full border border-[hsl(var(--border))] bg-slate-50 dark:bg-slate-900 font-medium">
                  {stage}
                </span>
                {i < LIFECYCLE_STAGES.length - 1 && <span className="text-[hsl(var(--muted))]">→</span>}
              </span>
            ))}
          </div>
          <p className="text-xs text-[hsl(var(--muted))] mt-3 leading-relaxed">
            Every stage above enforces the same authorization check: only you can retrieve, process, or
            report on your own visits — never another patient&apos;s.
          </p>
        </CardContent>
      </Card>

      {/* Voice data specifically */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Mic className="h-4 w-4 text-[hsl(var(--primary))]" />
            <CardTitle className="text-base">Voice recordings (Parkinson&apos;s assessments)</CardTitle>
          </div>
        </CardHeader>
        <CardContent className="space-y-2 text-sm text-[hsl(var(--muted))] leading-relaxed">
          <p>
            A sustained-vowel recording is processed to extract acoustic measurements (pitch, jitter,
            shimmer, and related signal characteristics) used as model input. The audio file itself is
            stored on the server, associated with your account, so a recording can be reviewed or
            re-processed if needed — it is never sent to a third party.
          </p>
          <p>
            <strong className="text-[hsl(var(--foreground))]">Honestly stated, not glossed over:</strong> there
            is currently no separate, automated retention timer for voice files distinct from the rest of
            your account data — a recording is retained until you request account deletion, the same as
            your other visit data. If your consent version notice ever changes to promise a shorter,
            automated retention window, this page will be updated to match before that becomes true, not
            after.
          </p>
        </CardContent>
      </Card>

      {/* Conversational assistant */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <MessageCircle className="h-4 w-4 text-[hsl(var(--primary))]" />
            <CardTitle className="text-base">The conversational assistant</CardTitle>
          </div>
        </CardHeader>
        <CardContent className="space-y-2 text-sm text-[hsl(var(--muted))] leading-relaxed">
          <p>
            When you send a message, your current visit&apos;s data — symptoms, recommended tests, lab or
            voice results, prediction, confidence, risk, and SHAP explanation — is sent to Anthropic&apos;s
            Claude API to generate a response, along with a brief, outcome-only summary of your own most
            recent other visits. This scope is enforced by how the request is built on the server, not only
            by an instruction to the assistant — another patient&apos;s data is never in scope to include.
          </p>
          <p>
            Messages that match a configured emergency-symptom pattern never reach the assistant at all — a
            fixed safety response is returned instead, and no data leaves this system for that message.
          </p>
        </CardContent>
      </Card>

      {/* Audit logging */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <ClipboardList className="h-4 w-4 text-[hsl(var(--primary))]" />
            <CardTitle className="text-base">What&apos;s logged, and what isn&apos;t</CardTitle>
          </div>
        </CardHeader>
        <CardContent className="space-y-2 text-sm text-[hsl(var(--muted))] leading-relaxed">
          <p>
            Security-sensitive actions — registration, login attempts, visit creation and cancellation,
            prediction generation, and conversation messages — are recorded with a timestamp, an action
            type, and (where available) the IP address the request came from.
          </p>
          <p>
            <strong className="text-[hsl(var(--foreground))]">Never logged:</strong> the actual content of
            your symptoms, lab values, predictions, or chat messages. An audit entry records{" "}
            <em>that</em> something happened, never the medical detail of what it was.
          </p>
        </CardContent>
      </Card>

      {/* Controls */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-[hsl(var(--primary))]" />
            <CardTitle className="text-base">Your controls</CardTitle>
          </div>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="flex items-start gap-3">
            <Trash2 className="h-4 w-4 text-[hsl(var(--muted))] mt-0.5 shrink-0" />
            <p className="text-sm text-[hsl(var(--muted))] leading-relaxed">
              <strong className="text-[hsl(var(--foreground))]">Cancel an in-progress assessment</strong> from{" "}
              <Link href="/visits" className="underline">
                Visit History
              </Link>{" "}
              at any point before a prediction is generated.
            </p>
          </div>
          <div className="flex items-start gap-3">
            <Database className="h-4 w-4 text-[hsl(var(--muted))] mt-0.5 shrink-0" />
            <p className="text-sm text-[hsl(var(--muted))] leading-relaxed">
              <strong className="text-[hsl(var(--foreground))]">Change your password or sign out every
              session</strong> from{" "}
              <Link href="/profile" className="underline">
                Profile &amp; Security
              </Link>{" "}
              — either immediately invalidates any other active session.
            </p>
          </div>
          <div className="flex items-start gap-3">
            <Clock className="h-4 w-4 text-[hsl(var(--muted))] mt-0.5 shrink-0" />
            <p className="text-sm text-[hsl(var(--muted))] leading-relaxed">
              <strong className="text-[hsl(var(--foreground))]">Request account deletion</strong> from{" "}
              <Link href="/profile" className="underline">
                Profile &amp; Security
              </Link>
              . Your profile is deactivated immediately; historical visit records are retained for a grace
              period to preserve referential integrity before hard deletion — see the compliance note below.
            </p>
          </div>
        </CardContent>
      </Card>

      <div className="flex items-start gap-3 rounded-[var(--radius)] border border-[hsl(var(--border))] bg-slate-50 dark:bg-slate-900 p-4">
        <Badge variant="secondary" size="sm" className="mt-0.5 shrink-0">
          No compliance claim
        </Badge>
        <p className="text-xs text-[hsl(var(--muted))] leading-relaxed">
          This project does not claim HIPAA, GDPR, or any other regulatory compliance certification. It is
          an academic decision-support demonstration; the controls above are real and implemented as
          described, but no formal compliance audit has been performed.
        </p>
      </div>

      <MedicalDisclaimer />
    </div>
  );
}
