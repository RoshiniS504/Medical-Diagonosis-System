import Image from "next/image";
import Link from "next/link";
import { Activity, CheckCircle2 } from "lucide-react";

import { HeroPattern } from "@/components/ui/HeroPattern";

interface AuthSplitLayoutProps {
  /** Path under /public, e.g. "/images/doctor-tablet.png". */
  imageSrc: string;
  imageAlt: string;
  imageWidth: number;
  imageHeight: number;
  headline: string;
  subtext: string;
  highlights: string[];
  children: React.ReactNode;
}

/**
 * Two-column sign-in / registration shell: an illustrated brand panel on
 * large screens, the form on the right. Below `lg` the panel collapses and
 * only the form shows, so small screens keep the original single-card flow.
 *
 * The artwork is shown as a framed card near its native size rather than a
 * full-bleed cover — the source images are cropped from design mockups and
 * would go soft if stretched to half the viewport.
 */
export function AuthSplitLayout({
  imageSrc,
  imageAlt,
  imageWidth,
  imageHeight,
  headline,
  subtext,
  highlights,
  children,
}: AuthSplitLayoutProps) {
  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-[hsl(var(--background))]">
      <aside className="relative isolate hidden lg:flex flex-col justify-center overflow-hidden border-r border-[hsl(var(--border))] bg-gradient-to-br from-sky-50 via-white to-indigo-50 dark:from-slate-900 dark:via-slate-900 dark:to-sky-950/40 px-12 py-12">
        <HeroPattern accent="sky" dense />

        <div className="relative z-10 mx-auto w-full max-w-md space-y-8">
          <Link href="/" className="inline-flex items-center gap-2">
            <div className="p-2 rounded-lg bg-[hsl(var(--primary))] text-white shadow-md">
              <Activity className="h-5 w-5" />
            </div>
            <span className="font-extrabold text-lg tracking-tight text-[hsl(var(--foreground))]">
              AI Medical Platform
            </span>
          </Link>

          <div className="overflow-hidden rounded-[2rem] border border-white/70 dark:border-slate-700 bg-white shadow-[var(--shadow-md)] w-fit mx-auto">
            <Image
              src={imageSrc}
              alt={imageAlt}
              width={imageWidth}
              height={imageHeight}
              priority
              className="h-auto w-full max-w-[20rem] object-cover"
            />
          </div>

          <div className="space-y-3">
            <h2 className="text-2xl font-bold tracking-tight text-[hsl(var(--foreground))]">{headline}</h2>
            <p className="text-sm text-[hsl(var(--muted))] leading-relaxed">{subtext}</p>
            <ul className="space-y-2 pt-1">
              {highlights.map((item) => (
                <li key={item} className="flex items-center gap-2 text-sm text-[hsl(var(--foreground))]">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-teal-600 dark:text-teal-400" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </aside>

      <div className="flex flex-col justify-center items-center p-4 py-12">{children}</div>
    </div>
  );
}
