import type { Metadata } from "next";
import { Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";
import { AppShell } from "@/components/layout/AppShell";

// One primary typeface across the whole product (design-system pass) —
// self-hosted at build time by next/font, so there's no external request
// or layout shift at runtime. --font-sans is consumed by tailwind.config.ts.
const plusJakartaSans = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

export const metadata: Metadata = {
  title: "AI Medical Diagnosis — Decision Support",
  description:
    "AI-assisted decision-support information for demonstration and educational purposes. Not a substitute for professional medical diagnosis, treatment, or emergency care.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={plusJakartaSans.variable}>
      <body className="min-h-screen antialiased font-sans">
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
