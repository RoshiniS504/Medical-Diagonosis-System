import { z } from "zod";

/** Mirrors backend/app/schemas/auth.py RegisterRequest. */
export const registerSchema = z.object({
  full_name: z.string().min(1, "Full name is required.").max(255),
  email: z.string().email("Enter a valid email address."),
  password: z.string().min(10, "Password must be at least 10 characters."),
  consent_acknowledged: z.literal(true, {
    message: "You must acknowledge the privacy notice to continue.",
  }),
});

export type RegisterFormValues = z.infer<typeof registerSchema>;

/** Mirrors backend/app/schemas/auth.py LoginRequest. */
export const loginSchema = z.object({
  email: z.string().email("Enter a valid email address."),
  password: z.string().min(1, "Password is required."),
});

export type LoginFormValues = z.infer<typeof loginSchema>;
