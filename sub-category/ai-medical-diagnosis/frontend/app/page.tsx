import Image from "next/image";
import Link from "next/link";
import {
  Activity,
  ShieldCheck,
  Cpu,
  BarChart2,
  ArrowRight,
  Heart,
  Mic,
  FileCode,
  MessageSquareText,
  FlaskConical,
  Sparkles,
  Stethoscope,
  Droplet,
  Brain,
} from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { MedicalDisclaimer } from "@/components/medical/MedicalDisclaimer";
import { HeroPattern } from "@/components/ui/HeroPattern";

const WORKFLOW_STEPS = [
  "Symptoms Capture",
  "Rule-Based Recommendations",
  "Clinical Data / Voice Analysis",
  "Scikit-Learn ML Inference",
  "Calibrated Confidence",
  "SHAP Explainability",
  "Safety Risk Matrix",
  "Professional Review",
];

const JOURNEY_STEPS = [
  {
    title: "Share Your Symptoms",
    description: "Describe how you feel in plain words, by typing or by voice.",
    icon: MessageSquareText,
  },
  {
    title: "Get Test Recommendations",
    description: "The rule engine suggests the right tests for your symptoms.",
    icon: FlaskConical,
  },
  {
    title: "AI Analysis",
    description: "Upload lab results or a voice recording for calibrated ML inference.",
    icon: Sparkles,
  },
  {
    title: "Review With a Professional",
    description: "See SHAP explanations and book a doctor for high-risk or uncertain cases.",
    icon: Stethoscope,
  },
];

const CONDITIONS = [
  {
    title: "Heart Disease Assessment",
    short: "Heart Disease",
    description: "Evaluates cardiovascular symptoms, blood pressure, cholesterol, and exercise ECG parameters.",
    cta: "Start Heart Disease Assessment",
    icon: Heart,
    tint: "bg-rose-50 text-rose-600 dark:bg-rose-950/60 dark:text-rose-400",
    image: "/images/heart-disease-infographic.jpg",
  },
  {
    title: "Diabetes Mellitus Assessment",
    short: "Diabetes",
    description: "Assesses glucose, BMI, insulin levels, age, and metabolic indicators from clinical lab data.",
    cta: "Start Diabetes Assessment",
    icon: Droplet,
    tint: "bg-sky-50 text-sky-600 dark:bg-sky-950/60 dark:text-sky-400",
    image: "/images/diabetes-infographic.jpg",
  },
  {
    title: "Parkinson's Voice Assessment",
    short: "Parkinson's",
    description: "Extracts 18 real acoustic features (Jitter, Shimmer, HNR, DFA) from sustained-vowel audio recordings.",
    cta: "Start Voice Assessment",
    icon: Mic,
    tint: "bg-violet-50 text-violet-600 dark:bg-violet-950/60 dark:text-violet-400",
    image: "/images/parkinsons-infographic.jpg",
  },
];

const TRUST_PRINCIPLES = [
  {
    title: "Transparent Rule Engine",
    description: "Diagnostic recommendations are driven by versioned, inspectable clinical rule sets — never black-box guesses.",
    icon: FileCode,
  },
  {
    title: "Explainable AI (SHAP)",
    description: "Model predictions are accompanied by feature attribution charts detailing exact local and global contributions.",
    icon: BarChart2,
  },
  {
    title: "Calibrated Confidence",
    description: "Platt-scaling calibration ensures output probabilities reflect honest uncertainty rather than over-confident scores.",
    icon: Cpu,
  },
  {
    title: "Human-Centered Safety",
    description: "Automatic risk-matrix escalation flags clinical cases requiring human evaluation by a medical professional.",
    icon: ShieldCheck,
  },
];

const HERO_CHIPS = [
  { label: "Evidence-Based Rules", icon: FileCode },
  { label: "Explainable AI (SHAP)", icon: Brain },
  { label: "Human Review Built In", icon: ShieldCheck },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[hsl(var(--background))] text-[hsl(var(--foreground))] flex flex-col justify-between">
      {/* Top Navbar */}
      <header className="border-b border-[hsl(var(--border))] bg-white/80 dark:bg-slate-900/80 backdrop-blur-md sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <Link href="/" className="flex items-center gap-3">
            <div className="p-2 rounded-[var(--radius)] bg-[hsl(var(--primary))] text-white">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <span className="font-bold text-sm text-[hsl(var(--foreground))]">AI Medical Decision Support</span>
              <p className="text-[10px] text-[hsl(var(--muted))] hidden sm:block">Academic Multi-Disease SaaS Platform</p>
            </div>
          </Link>

          <nav className="hidden lg:flex items-center gap-6 text-sm font-medium text-[hsl(var(--muted))]">
            <Link href="#how-it-works" className="hover:text-[hsl(var(--foreground))] transition-colors">
              How It Works
            </Link>
            <Link href="#conditions" className="hover:text-[hsl(var(--foreground))] transition-colors">
              Conditions
            </Link>
            <Link href="#trust" className="hover:text-[hsl(var(--foreground))] transition-colors">
              Trust & Safety
            </Link>
          </nav>

          <div className="flex items-center gap-1 sm:gap-3">
            <Link href="/login" className="hidden sm:block">
              <Button variant="ghost" size="sm">
                Patient Login
              </Button>
            </Link>
            <Link href="/doctor/login" className="hidden sm:block">
              <Button variant="ghost" size="sm">
                Doctor Login
              </Button>
            </Link>
            <Link href="/register">
              <Button variant="primary" size="sm">
                Start Session
              </Button>
            </Link>
          </div>
        </div>
      </header>

      <main className="flex-1">
        {/* Hero Section */}
        <section className="relative isolate overflow-hidden bg-gradient-to-br from-sky-50 via-white to-indigo-50/60 dark:from-slate-900 dark:via-[hsl(var(--background))] dark:to-sky-950/30">
          <HeroPattern accent="sky" dense />

          <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 py-12 sm:py-20 grid lg:grid-cols-2 gap-12 items-center">
            <div className="space-y-6">
              <Badge variant="secondary" className="px-3 py-1 font-semibold text-xs tracking-wider uppercase">
                Decision-Support Demonstration System
              </Badge>

              <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight leading-[1.1] text-[hsl(var(--foreground))]">
                AI-Powered{" "}
                <span className="bg-gradient-to-r from-sky-600 via-blue-600 to-violet-600 dark:from-sky-400 dark:via-blue-400 dark:to-violet-400 bg-clip-text text-transparent">
                  Medical Decision Support
                </span>
              </h1>

              <p className="text-base sm:text-lg text-[hsl(var(--muted))] leading-relaxed max-w-xl">
                Transform patient-reported symptoms, laboratory results, and voice-acoustic recordings into structured,
                transparent, explainable insights for heart disease, diabetes and Parkinson&apos;s.
              </p>

              <ul className="flex flex-wrap gap-3">
                {HERO_CHIPS.map(({ label, icon: Icon }) => (
                  <li
                    key={label}
                    className="flex items-center gap-2 rounded-full border border-[hsl(var(--border))] bg-white/80 dark:bg-slate-900/70 px-3 py-1.5 text-xs font-semibold shadow-[var(--shadow-sm)]"
                  >
                    <Icon className="h-4 w-4 text-[hsl(var(--primary))]" />
                    {label}
                  </li>
                ))}
              </ul>

              <div className="flex flex-wrap items-center gap-4 pt-2">
                <Link href="/register">
                  <Button variant="primary" size="lg" rightIcon={<ArrowRight className="h-5 w-5" />}>
                    Start Your Assessment
                  </Button>
                </Link>
                <Link href="#how-it-works">
                  <Button variant="outline" size="lg" className="bg-white/70 dark:bg-slate-900/60">
                    Explore How It Works
                  </Button>
                </Link>
              </div>
            </div>

            {/* Hero Image with floating cards */}
            <div className="relative mx-auto w-full max-w-xl">
              <div className="overflow-hidden rounded-[2rem] border border-white/80 dark:border-slate-700 shadow-[var(--shadow-md)]">
                <Image
                  src="/images/hero-doctor-patient.png"
                  alt="Doctor reviewing assessment results on a tablet with a patient"
                  width={514}
                  height={408}
                  priority
                  className="h-auto w-full object-cover"
                />
              </div>

              <div className="absolute -top-4 -right-2 sm:-right-6 hidden sm:block rounded-2xl border border-[hsl(var(--border))] bg-white/95 dark:bg-slate-900/95 backdrop-blur p-3 shadow-[var(--shadow-md)] space-y-2 w-44">
                <p className="text-[11px] font-semibold text-[hsl(var(--muted))] px-1">Supported Conditions</p>
                {CONDITIONS.map(({ title, short, icon: Icon, tint }) => (
                  <div key={title} className="flex items-center gap-2">
                    <span className={`p-1.5 rounded-lg ${tint}`}>
                      <Icon className="h-3.5 w-3.5" />
                    </span>
                    <span className="text-xs font-semibold">{short}</span>
                  </div>
                ))}
              </div>

              <div className="absolute -bottom-5 left-4 sm:-left-6 flex items-center gap-3 rounded-2xl border border-[hsl(var(--border))] bg-white/95 dark:bg-slate-900/95 backdrop-blur px-4 py-3 shadow-[var(--shadow-md)]">
                <span className="p-2 rounded-xl bg-teal-50 text-teal-600 dark:bg-teal-950/60 dark:text-teal-400">
                  <ShieldCheck className="h-5 w-5" />
                </span>
                <div>
                  <p className="text-xs font-bold">Every Prediction Explained</p>
                  <p className="text-[11px] text-[hsl(var(--muted))]">SHAP • Calibrated • Reviewable</p>
                </div>
              </div>
            </div>
          </div>
        </section>

        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-16 sm:py-20 space-y-20">
          {/* How It Works */}
          <section id="how-it-works" className="scroll-mt-24 space-y-8">
            <div className="grid lg:grid-cols-[1fr_22rem] gap-8 items-center">
              <div className="space-y-6">
                <div className="space-y-1">
                  <h2 className="text-xs font-bold uppercase tracking-widest text-[hsl(var(--primary))]">How It Works</h2>
                  <p className="text-2xl sm:text-3xl font-bold">Simple Steps. Powerful Insights.</p>
                </div>

                <ol className="grid sm:grid-cols-2 gap-4">
                  {JOURNEY_STEPS.map(({ title, description, icon: Icon }, idx) => (
                    <li
                      key={title}
                      className="relative flex gap-4 p-5 rounded-[var(--radius-md)] border border-[hsl(var(--border))] bg-white dark:bg-slate-900/50 shadow-[var(--shadow-sm)]"
                    >
                      <div className="relative shrink-0">
                        <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-sky-50 dark:bg-sky-950/60 text-[hsl(var(--primary))]">
                          <Icon className="h-5 w-5" />
                        </span>
                        <span className="absolute -top-2 -left-2 flex h-5 w-5 items-center justify-center rounded-full bg-[hsl(var(--primary))] text-[10px] font-bold text-white">
                          {idx + 1}
                        </span>
                      </div>
                      <div className="space-y-1">
                        <h3 className="text-sm font-bold">{title}</h3>
                        <p className="text-xs text-[hsl(var(--muted))] leading-relaxed">{description}</p>
                      </div>
                    </li>
                  ))}
                </ol>
              </div>

              <div className="relative mx-auto w-full max-w-sm">
                <div className="overflow-hidden rounded-[2rem] border border-[hsl(var(--border))] shadow-[var(--shadow-md)]">
                  <Image
                    src="/images/patient-phone.png"
                    alt="Patient checking their health assessment on a phone"
                    width={265}
                    height={208}
                    className="h-auto w-full object-cover"
                  />
                </div>
                <p className="absolute -bottom-4 right-4 rounded-full bg-[hsl(var(--primary))] px-4 py-1.5 text-xs font-semibold text-white shadow-[var(--shadow-md)]">
                  Take control of your health
                </p>
              </div>
            </div>

            {/* Detailed pipeline */}
            <div className="space-y-3">
              <p className="text-sm font-semibold text-[hsl(var(--muted))]">Under the hood — structured multi-stage workflow</p>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {WORKFLOW_STEPS.map((step, idx) => (
                  <div
                    key={step}
                    className="p-3.5 rounded-[var(--radius)] border border-[hsl(var(--border))] bg-white dark:bg-slate-900 text-xs font-medium space-y-1 shadow-sm"
                  >
                    <span className="text-[10px] font-mono text-[hsl(var(--primary))] font-bold">Stage 0{idx + 1}</span>
                    <p className="text-[hsl(var(--foreground))] font-semibold">{step}</p>
                  </div>
                ))}
              </div>
            </div>
          </section>

          {/* Supported Conditions */}
          <section id="conditions" className="scroll-mt-24 space-y-6">
            <div className="relative isolate overflow-hidden rounded-[var(--radius-lg)] bg-gradient-to-br from-sky-600 via-blue-600 to-indigo-700 text-white shadow-[var(--shadow-md)]">
              <div className="grid sm:grid-cols-[1fr_auto] items-center">
                <div className="p-8 sm:p-10 space-y-3">
                  <h2 className="text-xs font-bold uppercase tracking-widest text-sky-100">Supported Conditions</h2>
                  <p className="text-2xl sm:text-3xl font-bold">Three Conditions. One Platform.</p>
                  <p className="text-sm text-sky-100 max-w-lg leading-relaxed">
                    Disease-aware clinical workflows — from symptoms to validated lab data or voice analysis — each with
                    transparent, explainable results.
                  </p>
                </div>
                <Image
                  src="/images/heart-brain.png"
                  alt="Illustration of a heart, brain and stethoscope"
                  width={176}
                  height={225}
                  className="hidden sm:block h-full max-h-60 w-auto object-cover [mask-image:linear-gradient(to_right,transparent,black_30%)]"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {CONDITIONS.map(({ title, description, cta, icon: Icon, tint, image }) => (
                <Card key={title} className="flex flex-col overflow-hidden hover:shadow-[var(--shadow-md)]">
                  <Image
                    src={image}
                    alt=""
                    width={480}
                    height={320}
                    className="h-36 w-full object-cover object-top"
                  />
                  <CardHeader>
                    <div className={`p-2.5 rounded-xl w-fit mb-2 ${tint}`}>
                      <Icon className="h-6 w-6" />
                    </div>
                    <CardTitle className="text-base">{title}</CardTitle>
                    <CardDescription className="text-xs leading-relaxed">{description}</CardDescription>
                  </CardHeader>
                  <CardContent className="pt-0 mt-auto">
                    <Link href="/register">
                      <Button variant="outline" size="sm" className="w-full">
                        {cta}
                      </Button>
                    </Link>
                  </CardContent>
                </Card>
              ))}
            </div>
          </section>

          {/* Trust Principles */}
          <section id="trust" className="scroll-mt-24 grid lg:grid-cols-[20rem_1fr] gap-10 items-center">
            <div className="relative mx-auto w-full max-w-xs">
              <div className="overflow-hidden rounded-[2rem] border border-[hsl(var(--border))] shadow-[var(--shadow-md)]">
                <Image
                  src="/images/doctors-tablet.png"
                  alt="Two doctors reviewing an AI explanation together"
                  width={297}
                  height={350}
                  className="h-auto w-full object-cover"
                />
              </div>
              <div className="absolute -bottom-5 -right-4 overflow-hidden rounded-2xl border-4 border-[hsl(var(--background))] shadow-[var(--shadow-md)] w-24">
                <Image
                  src="/images/body-scan.png"
                  alt=""
                  width={132}
                  height={255}
                  className="h-auto w-full object-cover"
                />
              </div>
            </div>

            <div className="space-y-6">
              <div className="space-y-1">
                <h2 className="text-xs font-bold uppercase tracking-widest text-[hsl(var(--primary))]">Core Principles</h2>
                <p className="text-2xl sm:text-3xl font-bold">Built for Trust, Transparency & Safety</p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {TRUST_PRINCIPLES.map((principle) => {
                  const Icon = principle.icon;
                  return (
                    <Card key={principle.title} className="p-5 space-y-3">
                      <div className="p-2 rounded-md bg-sky-50 dark:bg-sky-950/60 text-[hsl(var(--primary))] w-fit">
                        <Icon className="h-5 w-5" />
                      </div>
                      <h3 className="font-bold text-sm text-[hsl(var(--foreground))]">{principle.title}</h3>
                      <p className="text-xs text-[hsl(var(--muted))] leading-relaxed">{principle.description}</p>
                    </Card>
                  );
                })}
              </div>
            </div>
          </section>

          {/* Closing CTA */}
          <section className="relative isolate overflow-hidden rounded-[var(--radius-lg)] border border-[hsl(var(--border))] bg-gradient-to-br from-teal-50 via-white to-sky-50 dark:from-slate-900 dark:via-slate-900 dark:to-teal-950/30">
            <HeroPattern accent="teal" />
            <div className="relative z-10 grid sm:grid-cols-[1fr_auto] items-end gap-6">
              <div className="p-8 sm:p-10 space-y-4">
                <p className="text-2xl sm:text-3xl font-bold leading-snug">
                  &ldquo;Better insights. Better care.
                  <br />A healthier you.&rdquo;
                </p>
                <p className="text-sm text-[hsl(var(--muted))] max-w-md leading-relaxed">
                  Start a guided assessment in minutes. High-risk or uncertain results are always routed to a healthcare
                  professional.
                </p>
                <Link href="/register" className="inline-block">
                  <Button variant="primary" rightIcon={<ArrowRight className="h-4 w-4" />}>
                    Create Your Free Account
                  </Button>
                </Link>
              </div>
              <Image
                src="/images/doctor-portrait.png"
                alt="Smiling doctor"
                width={190}
                height={192}
                className="hidden sm:block h-auto w-48 m-8 self-center rounded-[1.5rem] border-4 border-white dark:border-slate-700 object-cover shadow-[var(--shadow-md)]"
              />
            </div>
          </section>

          <MedicalDisclaimer />
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-[hsl(var(--border))] py-8 bg-white dark:bg-slate-900 text-center text-xs text-[hsl(var(--muted))]">
        <div className="max-w-7xl mx-auto px-4">
          <p>© 2026 AI Medical Diagnosis Decision-Support System • Academic Demonstration & Research Project</p>
        </div>
      </footer>
    </div>
  );
}
