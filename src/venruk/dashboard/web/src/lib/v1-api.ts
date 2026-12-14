/** Sprint 5 — v1 API client headers (ENG-0407). */

import { AUTH_SUBJECT_KEY, AUTH_TENANT_KEY, AUTH_TOKEN_KEY } from "@/lib/workspace-auth";

export const V1_TIER_HEADER = "X-Venruk-Tier";
export const V1_DENSITY_HEADER = "X-Venruk-Density";
export const V1_BYOK_HEADER = "X-Venruk-Byok";
export const V1_SUBJECT_HEADER = "X-Venruk-Subject";
export const V1_TENANT_HEADER = "X-Venruk-Tenant";

const TIER_STORAGE_KEY = "venruk.tier";
const DOGFOOD_TIER_KEY = "venruk.dogfood.tier";

/** Default Pro/Business for local dogfood; Org needs Team+, Execution needs Pro+. */
const DEFAULT_TIER = "business";
const DEFAULT_SUBJECT = "developer@local";
const DEFAULT_TENANT = "default";

export function getVenrukTier(): string {
  if (typeof window === "undefined") {
    return DEFAULT_TIER;
  }
  return (
    localStorage.getItem(DOGFOOD_TIER_KEY) ??
    localStorage.getItem(TIER_STORAGE_KEY) ??
    DEFAULT_TIER
  );
}

export function setVenrukTier(tier: string, options?: { dogfood?: boolean }): void {
  if (typeof window === "undefined") {
    return;
  }
  localStorage.setItem(TIER_STORAGE_KEY, tier);
  if (options?.dogfood) {
    localStorage.setItem(DOGFOOD_TIER_KEY, tier);
  }
}

export function clearDogfoodTier(): void {
  if (typeof window === "undefined") {
    return;
  }
  localStorage.removeItem(DOGFOOD_TIER_KEY);
}

export function readAuthHeadersFromStorage(): Record<string, string> {
  if (typeof window === "undefined") {
    return {};
  }
  const headers: Record<string, string> = {
    [V1_SUBJECT_HEADER]: localStorage.getItem(AUTH_SUBJECT_KEY) ?? DEFAULT_SUBJECT,
    [V1_TENANT_HEADER]: localStorage.getItem(AUTH_TENANT_KEY) ?? DEFAULT_TENANT,
  };
  const token = localStorage.getItem(AUTH_TOKEN_KEY);
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  return headers;
}

export function v1Headers(density?: string): HeadersInit {
  const headers: Record<string, string> = {
    [V1_TIER_HEADER]: getVenrukTier(),
    ...readAuthHeadersFromStorage(),
  };
  if (density) {
    headers[V1_DENSITY_HEADER] = density;
  }
  return headers;
}

export interface ExperienceSearchHit {
  item_id: string;
  title: string;
  category?: string;
  snippet?: string;
  metadata?: Record<string, unknown>;
}

export interface ExperienceSearchResponse {
  schema: string;
  results: ExperienceSearchHit[];
  query: string;
}

export async function fetchExperienceSearch(query: string, limit = 25): Promise<ExperienceSearchResponse> {
  const params = new URLSearchParams({ q: query, limit: String(limit) });
  const url = new URL("/v1/api/workspace/search", window.location.origin);
  url.search = params.toString();
  const res = await fetch(url.href, {
    headers: v1Headers(),
  });
  if (!res.ok) {
    throw new Error("Experience search failed");
  }
  return (await res.json()) as ExperienceSearchResponse;
}

export interface DecisionActionPayload {
  action: string;
  finding_id?: string;
  finding_fingerprint?: string;
  finding_category?: string;
  actor?: string;
  decision_reason?: string;
}

export async function postDecisionAction(
  decisionId: string,
  payload: DecisionActionPayload,
): Promise<Response> {
  const url = new URL(
    `/v1/api/workspace/decisions/${encodeURIComponent(decisionId)}/action`,
    window.location.origin,
  );
  return fetch(url.href, {
    method: "POST",
    headers: {
      ...v1Headers(),
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });
}

export interface CopilotCitation {
  label?: string;
  source?: string;
}

export interface CopilotAnswer {
  answer?: string;
  citations?: Array<string | CopilotCitation>;
}

export interface CopilotPanelWidget {
  type: string;
  title?: string;
  data?: Record<string, unknown>;
}

export interface WorkspaceFindingDetailResponse {
  status: string;
  finding: Record<string, unknown>;
}

export async function fetchWorkspaceFinding(findingId: string): Promise<WorkspaceFindingDetailResponse> {
  const res = await fetch(`/v1/api/workspace/findings/${encodeURIComponent(findingId)}`, {
    headers: v1Headers(),
  });
  if (!res.ok) {
    throw new Error(`finding detail ${res.status}`);
  }
  return (await res.json()) as WorkspaceFindingDetailResponse;
}

export async function fetchCopilotPanel(): Promise<{
  status: string;
  copilot?: { widgets?: CopilotPanelWidget[] };
}> {
  const res = await fetch("/api/workspace/copilot", { headers: v1Headers() });
  if (!res.ok) {
    throw new Error(`copilot panel ${res.status}`);
  }
  return (await res.json()) as { status: string; copilot?: { widgets?: CopilotPanelWidget[] } };
}

export async function fetchCopilotExplain(topic = "health"): Promise<{ answer?: CopilotAnswer }> {
  const params = new URLSearchParams({ topic });
  const res = await fetch(`/v1/api/product/copilot/explain?${params.toString()}`, {
    headers: v1Headers(),
  });
  if (!res.ok) {
    throw new Error(`copilot explain ${res.status}`);
  }
  return (await res.json()) as { answer?: CopilotAnswer };
}

export async function fetchCopilotChat(query: string, sessionId?: string): Promise<{ answer?: CopilotAnswer }> {
  const res = await fetch("/v1/api/product/copilot/chat", {
    method: "POST",
    headers: {
      ...v1Headers(),
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ query, session_id: sessionId }),
  });
  if (!res.ok) {
    throw new Error(`Venruk AI chat ${res.status}`);
  }
  return (await res.json()) as { answer?: CopilotAnswer };
}

export async function fetchAccountEntitlements(): Promise<import("@/lib/entitlements").AccountEntitlementsPayload> {
  const res = await fetch("/v1/api/account/entitlements", { headers: v1Headers() });
  if (!res.ok) {
    throw new Error(`account entitlements ${res.status}`);
  }
  return (await res.json()) as import("@/lib/entitlements").AccountEntitlementsPayload;
}

export async function recordFeatureUsage(feature: string): Promise<void> {
  const res = await fetch("/v1/api/account/feature-usage", {
    method: "POST",
    headers: {
      ...v1Headers(),
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ feature }),
  });
  if (!res.ok) {
    throw new Error(`feature usage ${res.status}`);
  }
}

export interface KnowledgeBlueprintDetailResponse {
  status: string;
  blueprint: Record<string, unknown>;
  manifest?: Record<string, unknown>;
}

export interface KnowledgePassportDetailResponse {
  status: string;
  passport: Record<string, unknown>;
}

export interface KnowledgePublishResponse {
  status: string;
  manifest: Record<string, unknown>;
}

export async function fetchKnowledgeBlueprint(blueprintId: string): Promise<KnowledgeBlueprintDetailResponse> {
  const res = await fetch(
    `/v1/api/product/knowledge/blueprints/${encodeURIComponent(blueprintId)}`,
    { headers: v1Headers() },
  );
  if (!res.ok) {
    throw new Error(`knowledge blueprint ${res.status}`);
  }
  return (await res.json()) as KnowledgeBlueprintDetailResponse;
}

export async function fetchKnowledgePassport(refresh = false): Promise<KnowledgePassportDetailResponse> {
  const params = new URLSearchParams({ refresh: refresh ? "true" : "false" });
  const res = await fetch(`/v1/api/product/knowledge/passport?${params.toString()}`, {
    headers: v1Headers(),
  });
  if (!res.ok) {
    throw new Error(`knowledge passport ${res.status}`);
  }
  return (await res.json()) as KnowledgePassportDetailResponse;
}

export async function publishKnowledgeArtifact(options: {
  artifactKind: "blueprint" | "passport" | "report";
  artifactId: string;
  targets?: string[];
  publisher?: string;
}): Promise<KnowledgePublishResponse> {
  const res = await fetch("/v1/api/product/knowledge/publish", {
    method: "POST",
    headers: {
      ...v1Headers(),
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      artifact_kind: options.artifactKind,
      artifact_id: options.artifactId,
      targets: options.targets,
      publisher: options.publisher ?? "dashboard",
    }),
  });
  if (!res.ok) {
    throw new Error(`knowledge publish ${res.status}`);
  }
  return (await res.json()) as KnowledgePublishResponse;
}

