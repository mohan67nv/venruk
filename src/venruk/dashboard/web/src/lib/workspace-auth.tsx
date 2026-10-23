"use client";

import React, { createContext, useCallback, useContext, useMemo, useState } from "react";

export const AUTH_SUBJECT_KEY = "venruk.face.subject";
export const AUTH_TENANT_KEY = "venruk.face.tenant";
export const AUTH_TOKEN_KEY = "venruk.face.token"; // venruk:ignore CC-JS-007 — localStorage key name, not a secret

const DEFAULT_SUBJECT = "developer@local";
const DEFAULT_TENANT = "default";

export type WorkspaceAuthState = {
  subject: string;
  tenantId: string;
  token: string | null;
  isAuthenticated: boolean;
  setTenantId: (tenantId: string) => void;
  loginDev: (subject: string) => void;
  loginOidc: (payload: { subject: string; tenantId: string; token: string }) => void;
  logout: () => void;
};

const WorkspaceAuthContext = createContext<WorkspaceAuthState | null>(null);

function readStoredSubject(): string {
  if (typeof window === "undefined") {
    return DEFAULT_SUBJECT;
  }
  return window.localStorage.getItem(AUTH_SUBJECT_KEY) ?? DEFAULT_SUBJECT;
}

function readStoredTenant(): string {
  if (typeof window === "undefined") {
    return DEFAULT_TENANT;
  }
  return window.localStorage.getItem(AUTH_TENANT_KEY) ?? DEFAULT_TENANT;
}

function readStoredToken(): string | null {
  if (typeof window === "undefined") {
    return null;
  }
  return window.localStorage.getItem(AUTH_TOKEN_KEY);
}

export function WorkspaceAuthProvider({ children }: { children: React.ReactNode }) {
  const [subject, setSubject] = useState(readStoredSubject);
  const [tenantId, setTenantIdState] = useState(readStoredTenant);
  const [token, setToken] = useState<string | null>(readStoredToken);

  const setTenantId = useCallback((next: string) => {
    const value = next.trim() || DEFAULT_TENANT;
    setTenantIdState(value);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(AUTH_TENANT_KEY, value);
    }
  }, []);

  const loginDev = useCallback((nextSubject: string) => {
    const value = nextSubject.trim() || DEFAULT_SUBJECT;
    setSubject(value);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(AUTH_SUBJECT_KEY, value);
    }
  }, []);

  const loginOidc = useCallback((payload: { subject: string; tenantId: string; token: string }) => {
    const nextSubject = payload.subject.trim() || DEFAULT_SUBJECT;
    const nextTenant = payload.tenantId.trim() || DEFAULT_TENANT;
    setSubject(nextSubject);
    setTenantIdState(nextTenant);
    setToken(payload.token);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(AUTH_SUBJECT_KEY, nextSubject);
      window.localStorage.setItem(AUTH_TENANT_KEY, nextTenant);
      window.localStorage.setItem(AUTH_TOKEN_KEY, payload.token);
    }
  }, []);

  const logout = useCallback(() => {
    setSubject(DEFAULT_SUBJECT);
    setTenantIdState(DEFAULT_TENANT);
    setToken(null);
    if (typeof window !== "undefined") {
      const currentSubject = window.localStorage.getItem(AUTH_SUBJECT_KEY) ?? DEFAULT_SUBJECT;
      window.localStorage.removeItem(AUTH_SUBJECT_KEY);
      window.localStorage.removeItem(AUTH_TOKEN_KEY);
      void fetch("/api/v1/auth/sso/logout", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ subject: currentSubject }),
      }).catch(() => undefined);
    }
  }, []);

  const value = useMemo(
    () => ({
      subject,
      tenantId,
      token,
      isAuthenticated: Boolean(subject),
      setTenantId,
      loginDev,
      loginOidc,
      logout,
    }),
    [subject, tenantId, token, setTenantId, loginDev, loginOidc, logout],
  );

  return <WorkspaceAuthContext.Provider value={value}>{children}</WorkspaceAuthContext.Provider>;
}

export function useWorkspaceAuth(): WorkspaceAuthState {
  const ctx = useContext(WorkspaceAuthContext);
  if (!ctx) {
    throw new Error("useWorkspaceAuth must be used within WorkspaceAuthProvider");
  }
  return ctx;
}

export function useWorkspaceAuthOptional(): WorkspaceAuthState | null {
  return useContext(WorkspaceAuthContext);
}

/** Headers propagated to BFF / v1 API calls. */
export function workspaceAuthHeaders(auth: WorkspaceAuthState | null): Record<string, string> {
  if (!auth) {
    return {};
  }
  const headers: Record<string, string> = {
    "X-Venruk-Subject": auth.subject,
    "X-Venruk-Tenant": auth.tenantId,
  };
  if (auth.token) {
    headers.Authorization = `Bearer ${auth.token}`;
  }
  return headers;
}
