"use client";

import Link from "next/link";
import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Activity, UserPlus, ShieldAlert } from "lucide-react";

import { ApiError } from "@/lib/api";
import { register as registerPatient } from "@/lib/auth";
import { PRIVACY_NOTICE_SECTIONS } from "@/lib/consent";
import { registerSchema, type RegisterFormValues } from "@/lib/validation";

import { AuthSplitLayout } from "@/components/layout/AuthSplitLayout";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";

export default function RegisterPage() {
  const router = useRouter();
  const [serverError, setServerError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({ resolver: zodResolver(registerSchema) });

  async function onSubmit(values: RegisterFormValues) {
    setServerError(null);
    try {
      await registerPatient({
        email: values.email,
        password: values.password,
        full_name: values.full_name,
      });
      router.push("/login");
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Registration failed. Please try again.");
    }
  }

  return (
    <AuthSplitLayout
      imageSrc="/images/companions.png"
      imageAlt="Friendly cartoon doctor companions waving hello"
      imageWidth={262}
      imageHeight={188}
      headline="Meet your AI health companions."
      subtext="Always here to guide you with trusted information and a caring touch — with a real doctor in the loop when it matters."
      highlights={["Heart disease, diabetes & Parkinson's", "Transparent SHAP explanations", "Private & secure by design"]}
    >
      <div className="w-full max-w-lg space-y-6">
        <div className="text-center space-y-2">
          <Link href="/" className="inline-flex items-center gap-2 lg:hidden">
            <div className="p-2.5 rounded-lg bg-[hsl(var(--primary))] text-white shadow-md">
              <Activity className="h-6 w-6" />
            </div>
            <span className="font-extrabold text-xl tracking-tight text-[hsl(var(--foreground))]">
              AI Medical Platform
            </span>
          </Link>
          <p className="text-xs text-[hsl(var(--muted))]">Patient Registration Workspace</p>
        </div>

        <Card>
          <CardHeader className="space-y-1 text-center">
            <CardTitle className="text-xl">Create Account</CardTitle>
            <CardDescription className="text-xs">
              Register a secure patient account to begin multi-disease assessments.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
              <Input
                label="Full Name"
                placeholder="e.g. John Doe"
                error={errors.full_name?.message}
                {...register("full_name")}
              />

              <Input
                type="email"
                label="Email Address"
                placeholder="name@example.com"
                error={errors.email?.message}
                {...register("email")}
              />

              <Input
                type="password"
                label="Password"
                placeholder="••••••••"
                helperText="Minimum 10 characters"
                error={errors.password?.message}
                {...register("password")}
              />

              {/* Privacy & Consent Notice Box */}
              <div className="p-4 rounded-[var(--radius)] border border-[hsl(var(--border))] bg-slate-50 dark:bg-slate-900 space-y-3 text-xs">
                <p className="font-semibold text-[hsl(var(--foreground))] uppercase tracking-wider text-[11px]">
                  Privacy & Academic Decision Support Consent
                </p>
                {PRIVACY_NOTICE_SECTIONS.map((section) => (
                  <div key={section.title} className="space-y-0.5">
                    <p className="font-semibold text-[hsl(var(--foreground))]">{section.title}</p>
                    <p className="text-[hsl(var(--muted))] leading-relaxed">{section.body}</p>
                  </div>
                ))}
                <label className="flex items-start gap-2.5 pt-2 border-t border-[hsl(var(--border))] cursor-pointer">
                  <input
                    type="checkbox"
                    {...register("consent_acknowledged")}
                    className="mt-0.5 rounded border-slate-300 text-[hsl(var(--primary))] focus:ring-[hsl(var(--primary))]"
                  />
                  <span className="text-[11px] text-[hsl(var(--foreground))] leading-normal font-medium">
                    I acknowledge that this system provides decision-support information for demonstration and educational purposes, and is not a substitute for professional medical care.
                  </span>
                </label>
                {errors.consent_acknowledged && (
                  <p className="text-xs text-[hsl(var(--risk-high))] font-medium">
                    {errors.consent_acknowledged.message}
                  </p>
                )}
              </div>

              {serverError && <Alert variant="danger" title="Registration Error">{serverError}</Alert>}

              <Button
                type="submit"
                variant="primary"
                className="w-full"
                isLoading={isSubmitting}
                rightIcon={<UserPlus className="h-4 w-4" />}
              >
                Register Patient Account
              </Button>
            </form>
          </CardContent>
          <CardFooter className="justify-center border-t border-[hsl(var(--border))] pt-4">
            <p className="text-xs text-[hsl(var(--muted))]">
              Already have an account?{" "}
              <Link href="/login" className="font-semibold text-[hsl(var(--primary))] hover:underline">
                Sign In
              </Link>
            </p>
          </CardFooter>
        </Card>
      </div>
    </AuthSplitLayout>
  );
}
