import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/**
 * Reads the resolved value of a CSS custom property from the document root.
 *
 * FullCalendar (and other canvas-based libraries) require real color values
 * (hex / rgb strings), not `var(--x)` references. This helper bridges the gap
 * between Tailwind/CSS design tokens and runtime color consumption.
 *
 * @param name  CSS variable name, e.g. `"--color-cal-closure-bg"`.
 * @returns     The trimmed resolved value, e.g. `"#fecaca"`. Falls back to
 *              an empty string if the property is not defined.
 */
export function cssVar(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

/**
 * Extracts a human-readable error message from an unknown API error.
 * Handles the standard `{ response.data.detail.message }` shape returned
 * by the FastAPI backend, falling back to the provided `fallback` string.
 */
export function extractApiError(err: unknown, fallback = "An error occurred"): string {
  if (!isAxiosError(err)) return fallback;
  const detail = err.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (typeof detail?.message === "string") return detail.message;
  return fallback;
}

function isAxiosError(
  err: unknown,
): err is { response?: { data?: { detail?: { message?: string } | string } } } {
  return typeof err === "object" && err !== null && "response" in err;
}
