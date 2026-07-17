import { useQuery } from "@tanstack/react-query";
import type { CSSProperties } from "react";

import { v1Headers, readAuthHeadersFromStorage, V1_TENANT_HEADER } from "@/lib/v1-api";

export interface OrganizationTeamRow {
  team_id: string;
  team_name: string;
  repos: string[];
  health_score: number;
  health_trend: "improving" | "stable" | "degrading";
  risk_trend: "reducing" | "stable" | "growing";
  mean_time_to_fix_hours: number;
  regression_rate: number;
  recommendation_acceptance_rate: number;
}

export interface OrganizationHealthSummary {
  total_teams: number;
  healthy_teams: number;
  degrading_teams: number;
  active_propagations: number;
  open_anomalies: number;
  fleet_mean_time_to_fix_hours: number;
  fleet_fix_rate: number;
}

export interface OrganizationOwnershipItem {
  team: string;
  path: string;
  finding_count: number;
}

export interface OrganizationAnomalyRow {
  anomaly_id: string;
  team_id: string;
  signal: string;
  severity: string;
  description: string;
  recommended_action: string;
  detected_at: string;
}

async function orgFetch(path: string): Promise<Response> {
  return fetch(path, { headers: v1Headers() });
}

export function useOrganizationPeople() {
  const teamsQuery = useQuery({
    queryKey: ["organization", "teams"],
    queryFn: async (): Promise<OrganizationTeamRow[]> => {
      const res = await orgFetch("/v1/api/organization/teams");
      if (res.status === 403) {
        throw new Error("People & teams requires Team tier or higher.");
      }
      if (!res.ok) {
        throw new Error(`teams ${res.status}`);
      }
      const data = (await res.json()) as { teams?: OrganizationTeamRow[] };
      return data.teams ?? [];
    },
    staleTime: 60_000,
  });

  const healthQuery = useQuery({
    queryKey: ["organization", "health"],
    queryFn: async (): Promise<OrganizationHealthSummary | null> => {
      const res = await orgFetch("/v1/api/organization/health");
      if (!res.ok) {
        return null;
      }
      const data = (await res.json()) as { health?: OrganizationHealthSummary };
      return data.health ?? null;
    },
    staleTime: 60_000,
  });

  const ownershipQuery = useQuery({
    queryKey: ["organization", "ownership"],
    queryFn: async (): Promise<OrganizationOwnershipItem[]> => {
      const res = await orgFetch("/v1/api/organization/ownership");
      if (!res.ok) {
        return [];
      }
      const data = (await res.json()) as {
        ownership?: { items?: OrganizationOwnershipItem[] };
      };
      return data.ownership?.items ?? [];
    },
    staleTime: 60_000,
  });

  const anomaliesQuery = useQuery({
    queryKey: ["organization", "anomalies"],
    queryFn: async (): Promise<OrganizationAnomalyRow[]> => {
      const res = await orgFetch("/v1/api/organization/anomalies");
      if (!res.ok) {
        return [];
      }
      const data = (await res.json()) as { anomalies?: OrganizationAnomalyRow[] };
      return data.anomalies ?? [];
    },
    staleTime: 60_000,
  });

  const tenant = readAuthHeadersFromStorage()[V1_TENANT_HEADER] ?? "default";

  return {
    teams: teamsQuery.data ?? [],
    health: healthQuery.data,
    ownership: ownershipQuery.data ?? [],
    anomalies: anomaliesQuery.data ?? [],
    tenant,
    isLoading: teamsQuery.isLoading || healthQuery.isLoading,
    isError: teamsQuery.isError,
    error: teamsQuery.error,
    refetch: teamsQuery.refetch,
  };
}

/** Deterministic avatar hue per team id (THEME_VISUAL_CONSISTENCY_ADDENDUM). */
export function teamAvatarStyle(teamId: string): CSSProperties {
  let hash = 0;
  for (let i = 0; i < teamId.length; i += 1) {
    hash = teamId.charCodeAt(i) + ((hash << 5) - hash);
  }
  const hue = Math.abs(hash) % 360;
  return {
    background: `hsl(${hue} 42% 38%)`,
    color: "#fff",
    width: "1.75rem",
    height: "1.75rem",
    borderRadius: "999px",
    display: "inline-flex",
    alignItems: "center",
    justifyContent: "center",
    fontSize: "0.7rem",
    fontWeight: 700,
  };
}
