/**
 * Public frontend configuration. Values prefixed with VITE_ are
 * bundled into browser code: never put secrets in them.
 */
export const env = {
  /** Empty string = same origin (Vite proxies /api to the backend). */
  apiBaseUrl: (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ?? "",
  appName: "Interview Agent",
} as const;

/** Long-running AI operations (extraction, planning, evaluation). */
export const AI_TIMEOUT_MS = 10 * 60 * 1000;
