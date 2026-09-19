"use client";

import Link from "next/link";
import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { LogIn, Stethoscope } from "lucide-react";

import { ApiError } from "@/lib/api";
import { login, logout } from "@/lib/auth";
import { loginSchema, type LoginFormValues } from "@/lib/validation";

import { AuthSplitLayout } from "@/components/layout/AuthSplitLayout";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";

export default function DoctorLoginPage() {
  const router = useRouter();
  const [serverError, setServerError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({ resolver: zodResolver(loginSchema) });

  async function onSubmit(values: LoginFormValues) {
    setServerError(null);
    try {
      const { role } = await login(values.email, values.password);
      if (role !== "doctor") {
        logout();
        setServerError("This is a patient account. Please use the patient sign-in instead.");
        return;
      }
      router.push("/doctor/dashboard");
    } catch (err) {
      if (err instanceof ApiError) {
        setServerError(err.code === "INVALID_CREDENTIALS" ? "Incorrect email or password." : err.message);
      } else {
        setServerError("Login failed. Please check your credentials and try again.");
      }
    }
  }

  return (
    <AuthSplitLayout
      imageSrc="/images/doctor-smiling.png"
      imageAlt="Smiling doctor with a stethoscope"
      imageWidth={160}
      imageHeight={208}
      headline="Better data. Better decisions."
      subtext="Review booked cases with the patient's symptoms, validated lab values and model explanations side by side."
      highlights={["Calibrated risk scores", "Feature-level SHAP attributions", "Full visit history & audit trail"]}
    >
      <div className="w-full max-w-md space-y-6">
        <div className="text-center space-y-2">
          <Link href="/" className="inline-flex items-center gap-2 lg:hidden">
            <div className="p-2.5 rounded-lg bg-slate-800 dark:bg-slate-700 text-white shadow-md">
              <Stethoscope className="h-6 w-6" />
            </div>
            <span className="font-extrabold text-xl tracking-tight text-[hsl(var(--foreground))]">
              AI Medical Platform
            </span>
          </Link>
          <p className="text-xs text-[hsl(var(--muted))]">Doctor Sign In</p>
        </div>

        <Card>
          <CardHeader className="space-y-1 text-center">
            <CardTitle className="text-xl">Practitioner Portal</CardTitle>
            <CardDescription className="text-xs">
              Sign in with your practitioner email address to review booked cases and patient assessments.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
              <Input
                type="email"
                label="Email Address"
                placeholder="doctor@example.com"
                error={errors.email?.message}
                {...register("email")}
              />

              <Input
                type="password"
                label="Password"
                placeholder="••••••••"
                error={errors.password?.message}
                {...register("password")}
              />

              {serverError && <Alert variant="danger" title="Authentication Error">{serverError}</Alert>}

              <Button
                type="submit"
                variant="primary"
                className="w-full"
                isLoading={isSubmitting}
                rightIcon={<LogIn className="h-4 w-4" />}
              >
                Sign In
              </Button>
            </form>
          </CardContent>
          <CardFooter className="flex flex-col gap-2 justify-center border-t border-[hsl(var(--border))] pt-4">
            <p className="text-xs text-[hsl(var(--muted))]">
              Doctor accounts are provisioned by the clinic administrator, not self-registered.
            </p>
            <p className="text-xs text-[hsl(var(--muted))]">
              Signing in as a patient?{" "}
              <Link href="/login" className="font-semibold text-[hsl(var(--primary))] hover:underline">
                Patient Sign In
              </Link>
            </p>
          </CardFooter>
        </Card>
      </div>
    </AuthSplitLayout>
  );
}
