"use client";

import { useQuery } from "@tanstack/react-query";

import { v1Headers } from "@/lib/v1-api";

async function fetchJson<T>(path: string): Promise<T> {
  const res = await fetch(path, { headers: v1Headers() });
  if (!res.ok) {
    throw new Error(`${path} ${res.status}`);
  }
  return (await res.json()) as T;
}

export function useIntegrationsCatalog() {
  return useQuery({
    queryKey: ["settings", "integrations"],
    queryFn: () =>
      fetchJson<{ status: string; integrations: Array<{ id: string; label: string; status: string }> }>(
        "/v1/api/integrations/catalog",
      ),
    staleTime: 30_000,
    retry: 1,
  });
}

export function useEnterpriseLicensing() {
  return useQuery({
    queryKey: ["settings", "licensing"],
    queryFn: () =>
      fetchJson<{
        status: string;
        billing_tier: string;
        usage: Record<string, number | null>;
        features: Record<string, unknown>;
        stripe_portal_url: string | null;
      }>("/v1/api/enterprise/licensing"),
    staleTime: 30_000,
    retry: 1,
  });
}

export function useTrustScopes() {
  return useQuery({
    queryKey: ["settings", "scopes"],
    queryFn: () =>
      fetchJson<{ status: string; roles: Record<string, string[]>; scopes: string[] }>(
        "/v1/api/trust/scopes",
      ),
    staleTime: 30_000,
    retry: 1,
  });
}

export function useTrustAudit(limit = 50) {
  return useQuery({
    queryKey: ["settings", "audit", limit],
    queryFn: () =>
      fetchJson<{ status: string; events: Array<Record<string, unknown>>; count: number }>(
        `/v1/api/trust/audit?limit=${limit}`,
      ),
    staleTime: 20_000,
    retry: 1,
  });
}

export function useIntegrationWebhooks() {
  return useQuery({
    queryKey: ["settings", "webhooks"],
    queryFn: () =>
      fetchJson<{ status: string; webhooks: Array<Record<string, unknown>> }>(
        "/v1/api/integrations/webhooks",
      ),
    staleTime: 20_000,
    retry: 1,
  });
}

export function useApiKeys() {
  return useQuery({
    queryKey: ["settings", "api-keys"],
    queryFn: () =>
      fetchJson<{
        status: string;
        api_keys: Array<Record<string, unknown>>;
        rotation_policy_days: number;
        note?: string;
      }>("/v1/api/trust/api-keys"),
    staleTime: 30_000,
    retry: 1,
  });
}

export function useSsoAdminConfig() {
  return useQuery({
    queryKey: ["settings", "sso"],
    queryFn: () =>
      fetchJson<{
        status: string;
        tenant_id: string;
        protocol: string;
        saml_status: string;
        production_profile: Record<string, unknown>;
      }>("/v1/api/auth/sso/config"),
    staleTime: 30_000,
    retry: 1,
  });
}
