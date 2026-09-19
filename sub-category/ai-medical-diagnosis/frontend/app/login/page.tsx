"use client";

import Link from "next/link";
import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Activity, LogIn, Lock, Mail } from "lucide-react";

import { ApiError } from "@/lib/api";
import { login, logout } from "@/lib/auth";
import { loginSchema, type LoginFormValues } from "@/lib/validation";

import { AuthSplitLayout } from "@/components/layout/AuthSplitLayout";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";

export default function LoginPage() {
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
      if (role !== "patient") {
        logout();
        setServerError("This is a doctor account. Please use the doctor sign-in instead.");
        return;
      }
      router.push("/dashboard");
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
      imageSrc="/images/doctor-tablet.png"
      imageAlt="Doctor holding a tablet with assessment results"
      imageWidth={241}
      imageHeight={330}
      headline="Your health journey, simplified."
      subtext="Pick up where you left off — review your assessments, explanations and appointments in one place."
      highlights={["Easy symptom input", "Smart test recommendations", "Clear, explainable results"]}
    >
      <div className="w-full max-w-md space-y-6">
        <div className="text-center space-y-2">
          <Link href="/" className="inline-flex items-center gap-2 lg:hidden">
            <div className="p-2.5 rounded-lg bg-[hsl(var(--primary))] text-white shadow-md">
              <Activity className="h-6 w-6" />
            </div>
            <span className="font-extrabold text-xl tracking-tight text-[hsl(var(--foreground))]">
              AI Medical Platform
            </span>
          </Link>
          <p className="text-xs text-[hsl(var(--muted))]">Patient Sign In</p>
        </div>

        <Card>
          <CardHeader className="space-y-1 text-center">
            <CardTitle className="text-xl">Welcome Back</CardTitle>
            <CardDescription className="text-xs">
              Sign in with your patient email address to access your assessments and appointments.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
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
              Don&apos;t have an account?{" "}
              <Link href="/register" className="font-semibold text-[hsl(var(--primary))] hover:underline">
                Create Account
              </Link>
            </p>
            <p className="text-xs text-[hsl(var(--muted))]">
              Signing in as a doctor?{" "}
              <Link href="/doctor/login" className="font-semibold text-[hsl(var(--primary))] hover:underline">
                Doctor Sign In
              </Link>
            </p>
          </CardFooter>
        </Card>
      </div>
    </AuthSplitLayout>
  );
}
