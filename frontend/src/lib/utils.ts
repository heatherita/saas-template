import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}


export function extractErrorMessage(err: unknown): string {
  // prefer explicit fields
  const anyErr = err as any;
  if (anyErr?.detail) return String(anyErr.detail);
  if (anyErr?.body) {
    try {
      const j = JSON.parse(anyErr.body);
      if (j?.detail) return String(j.detail);
      if (j?.error) return String(j.error);
      return String(anyErr.body);
    } catch {
      return String(anyErr.body);
    }
  }

  // parse JSON tail inside Error.message (your current fetchWithAuth style)
  const msg = String(anyErr?.message ?? anyErr ?? "Unknown error");
  const m = msg.match(/\{[\s\S]*\}$/); // last {...}
  if (m) {
    try {
      const j = JSON.parse(m[0]);
      if (j?.detail) return String(j.detail);
      if (j?.error) return String(j.error);
    } catch { }
  }

  // clean "Error: " prefix
  return msg.replace(/^Error:\s*/i, "");
}

// Dedup by key (stable, keeps last occurrence)
export function dedupeByKey<T, K extends keyof T>(arr: T[], key: K): T[] {
  const map = new Map<T[K], T>();
  for (const item of arr) map.set(item[key], item);
  return Array.from(map.values());
}

export const SVG_MIME = "image/svg+xml";
export const RE_ALPHA_NUM_SPACE = /^[a-zA-Z0-9 ]+$/;
export const RE_ALPHA_NUM = /^[a-zA-Z0-9]+$/;
export const RE_ALPHA_NUM_HYPHEN = /^[a-zA-Z0-9_-]+$/;
export const RE_EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
// helper
export function joinUrl(base: string, path: string): string {
  if (!base) return path;
  if (path.startsWith("http")) return path;
  const slash = base.endsWith("/") ? "" : "/";
  const noLead = path.startsWith("/") ? path.slice(1) : path;
  return `${base}${slash}${noLead}`;
}
