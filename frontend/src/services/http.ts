import axios, { AxiosError, type AxiosRequestConfig } from "axios";

import { env } from "@/config/env";
import { useAuthStore } from "@/store/auth-store";

/** Normalized error for every failed API call. */
export class ApiError extends Error {
  status: number;
  type: string | null;
  isNetwork: boolean;

  constructor(message: string, status = 0, type: string | null = null, isNetwork = false) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.type = type;
    this.isNetwork = isNetwork;
  }
}

export const http = axios.create({
  baseURL: env.apiBaseUrl,
  timeout: 60_000,
});

http.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token;
  if (token) config.headers.set("Authorization", `Bearer ${token}`);
  return config;
});

type ErrorBody = { detail?: unknown; error_type?: string };

async function readBody(data: unknown): Promise<ErrorBody | null> {
  if (!data) return null;
  // Blob responses (downloads, audio) carry JSON errors as Blobs.
  if (data instanceof Blob) {
    try {
      return JSON.parse(await data.text()) as ErrorBody;
    } catch {
      return null;
    }
  }
  return typeof data === "object" ? (data as ErrorBody) : null;
}

function describeDetail(detail: unknown): string | null {
  if (typeof detail === "string") return detail;
  // FastAPI validation errors: [{ loc, msg }]
  if (Array.isArray(detail) && detail.length) {
    return detail
      .map((item) => {
        const entry = item as { msg?: string; loc?: unknown[] };
        const field = Array.isArray(entry.loc) ? entry.loc.filter((part) => part !== "body").join(".") : "";
        const message = (entry.msg ?? "Invalid value").replace(/^Value error, /, "");
        return field ? `${field}: ${message}` : message;
      })
      .join("; ");
  }
  return null;
}

http.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    if (axios.isCancel(error)) throw error;

    if (!error.response) {
      const timeout = error.code === "ECONNABORTED";
      throw new ApiError(
        timeout
          ? "The request timed out. The server may still be working — check again shortly."
          : "Cannot reach the server. Make sure the backend is running.",
        0,
        timeout ? "Timeout" : "NetworkError",
        true,
      );
    }

    const { status } = error.response;
    const body = await readBody(error.response.data);
    const message =
      describeDetail(body?.detail) ??
      (status >= 500 ? "The server hit an unexpected error." : `Request failed (${status}).`);

    if (status === 401) {
      // Token missing, invalid or expired: end the local session.
      useAuthStore.getState().signOut("expired");
    }

    throw new ApiError(message, status, body?.error_type ?? null);
  },
);

export async function get<T>(url: string, config?: AxiosRequestConfig) {
  return (await http.get<T>(url, config)).data;
}

export async function post<T>(url: string, data?: unknown, config?: AxiosRequestConfig) {
  return (await http.post<T>(url, data, config)).data;
}

export function errorMessage(error: unknown, fallback = "Something went wrong."): string {
  if (error instanceof ApiError || error instanceof Error) return error.message || fallback;
  return fallback;
}
