import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

/** shadcn/ui's standard className combinator — used by every component from Phase 5 onward. */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
