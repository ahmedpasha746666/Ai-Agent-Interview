import { create } from "zustand";

import type { AuthUser, TokenResponse } from "@/types/api";

/**
 * Local-development session handling.
 * The access token is kept in sessionStorage (cleared when the browser
 * closes) unless the user chooses "remember me" (localStorage). The token
 * is only a signed session ID: no API keys ever reach the browser.
 */

const STORAGE_KEY = "ia-auth";

type SignOutReason = "user" | "expired";

interface StoredSession {
  token: string;
  user: AuthUser;
  expiresAt: number;
}

interface AuthState {
  token: string | null;
  user: AuthUser | null;
  expiresAt: number | null;
  signOutReason: SignOutReason | null;
  signIn: (response: TokenResponse, remember: boolean) => void;
  updateToken: (response: TokenResponse) => void;
  signOut: (reason?: SignOutReason) => void;
  clearSignOutReason: () => void;
}

function readSession(): StoredSession | null {
  for (const storage of [sessionStorage, localStorage]) {
    try {
      const raw = storage.getItem(STORAGE_KEY);
      if (!raw) continue;
      const parsed = JSON.parse(raw) as StoredSession;
      if (parsed.token && parsed.expiresAt * 1000 > Date.now()) return parsed;
      storage.removeItem(STORAGE_KEY);
    } catch {
      storage.removeItem(STORAGE_KEY);
    }
  }
  return null;
}

function writeSession(session: StoredSession, remember: boolean) {
  const target = remember ? localStorage : sessionStorage;
  const other = remember ? sessionStorage : localStorage;
  other.removeItem(STORAGE_KEY);
  target.setItem(STORAGE_KEY, JSON.stringify(session));
}

function isRemembered() {
  return localStorage.getItem(STORAGE_KEY) !== null;
}

const initial = readSession();

let expiryTimer: number | undefined;

function scheduleExpiry(expiresAt: number | null) {
  window.clearTimeout(expiryTimer);
  if (!expiresAt) return;
  const delay = expiresAt * 1000 - Date.now();
  // setTimeout overflows above ~24.8 days.
  if (delay > 0 && delay < 2_147_000_000) {
    expiryTimer = window.setTimeout(() => useAuthStore.getState().signOut("expired"), delay);
  }
}

export const useAuthStore = create<AuthState>((set, get) => ({
  token: initial?.token ?? null,
  user: initial?.user ?? null,
  expiresAt: initial?.expiresAt ?? null,
  signOutReason: null,

  signIn: (response, remember) => {
    const session = { token: response.access_token, user: response.user, expiresAt: response.expires_at };
    writeSession(session, remember);
    scheduleExpiry(session.expiresAt);
    set({ ...session, signOutReason: null });
  },

  updateToken: (response) => {
    const session = { token: response.access_token, user: response.user, expiresAt: response.expires_at };
    writeSession(session, isRemembered());
    scheduleExpiry(session.expiresAt);
    set(session);
  },

  signOut: (reason = "user") => {
    if (!get().token) return;
    sessionStorage.removeItem(STORAGE_KEY);
    localStorage.removeItem(STORAGE_KEY);
    scheduleExpiry(null);
    set({ token: null, user: null, expiresAt: null, signOutReason: reason });
  },

  clearSignOutReason: () => set({ signOutReason: null }),
}));

scheduleExpiry(initial?.expiresAt ?? null);
