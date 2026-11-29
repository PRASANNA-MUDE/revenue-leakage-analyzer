"use client";

import type { AuthUser, LoginResponse } from "@/lib/api";

const STORAGE_KEY = "revaudit_session_v1";

export interface AuthSession {
  token: string;
  user: AuthUser;
}

export function getStoredSession(): AuthSession | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<AuthSession>;
    if (parsed?.token && parsed?.user?.email && parsed?.user?.role && parsed?.user?.name) {
      return { token: parsed.token, user: parsed.user };
    }
    return null;
  } catch {
    return null;
  }
}

export function saveSession(response: LoginResponse): AuthSession {
  const session: AuthSession = {
    token: response.access_token,
    user: response.user,
  };
  if (typeof window !== "undefined") {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
  }
  return session;
}

export function clearSession(): void {
  if (typeof window !== "undefined") {
    window.localStorage.removeItem(STORAGE_KEY);
  }
}
