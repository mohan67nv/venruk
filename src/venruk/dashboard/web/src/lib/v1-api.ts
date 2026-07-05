/** Sprint 5 — v1 API client headers (ENG-0407). */

export const V1_TIER_HEADER = "X-Venruk-Tier";
export const V1_DENSITY_HEADER = "X-Venruk-Density";
export const V1_BYOK_HEADER = "X-Venruk-Byok";

const TIER_STORAGE_KEY = "venruk.tier";

/** Default business tier enables adaptive composition in local dev. */
const DEFAULT_TIER = "business";

export function getVenrukTier(): string {
  if (typeof window === "undefined") {
    return DEFAULT_TIER;
  }
  return localStorage.getItem(TIER_STORAGE_KEY) ?? DEFAULT_TIER;
}

export function setVenrukTier(tier: string): void {
  if (typeof window === "undefined") {
    return;
  }
  localStorage.setItem(TIER_STORAGE_KEY, tier);
}

export function v1Headers(density?: string): HeadersInit {
  const headers: Record<string, string> = {
    [V1_TIER_HEADER]: getVenrukTier(),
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
