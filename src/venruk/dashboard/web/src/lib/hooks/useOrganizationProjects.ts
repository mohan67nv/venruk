import { useQuery } from "@tanstack/react-query";

import type { WorkspaceRepoOption } from "@/lib/workspace-repo-context";
import { withWorkspaceScope } from "@/lib/workspace-repo-context";
import { v1Headers, readAuthHeadersFromStorage, V1_TENANT_HEADER } from "@/lib/v1-api";

export interface OrganizationPortfolioSummary {
  org_id: string;
  repo_count: number;
  health_score: number;
  critical_count: number;
  stale_repos: number;
}

export interface OrganizationProjectRow extends WorkspaceRepoOption {
  segment: "organization" | "solo";
  archived: boolean;
}

interface ReposResponse {
  status: string;
  repos?: WorkspaceRepoOption[];
}

interface FleetSummaryResponse {
  status: string;
  org_id?: string;
  repo_count?: number;
  health_score?: number;
  critical_count?: number;
  stale_repos?: number;
}

interface EnterprisePortfolioResponse {
  status: string;
  portfolio_view?: {
    portfolio?: {
      repo_count?: number;
      health_score?: number;
      critical_count?: number;
      stale_repos?: number;
    };
  };
}

function inferSegment(repo: WorkspaceRepoOption, totalRepos: number): "organization" | "solo" {
  if (repo.source === "fleet_registry") {
    return "organization";
  }
  if (totalRepos <= 1 || repo.source === "active_workspace") {
    return "solo";
  }
  return "organization";
}

function isArchived(lastScanAt: string | null | undefined): boolean {
  if (!lastScanAt) {
    return false;
  }
  const scanned = Date.parse(lastScanAt);
  if (Number.isNaN(scanned)) {
    return false;
  }
  const thirtyDaysMs = 30 * 24 * 60 * 60 * 1000;
  return Date.now() - scanned > thirtyDaysMs;
}

function enrichProjects(repos: WorkspaceRepoOption[]): OrganizationProjectRow[] {
  return repos.map((repo) => ({
    ...repo,
    segment: inferSegment(repo, repos.length),
    archived: isArchived(repo.last_scan_at),
  }));
}

async function fetchWorkspaceRepos(): Promise<WorkspaceRepoOption[]> {
  const res = await fetch(withWorkspaceScope("/api/workspace/repos"), {
    headers: v1Headers(),
  });
  if (!res.ok) {
    throw new Error(`repos ${res.status}`);
  }
  const data = (await res.json()) as ReposResponse;
  return data.repos ?? [];
}

async function fetchFleetSummary(): Promise<OrganizationPortfolioSummary | null> {
  const res = await fetch(withWorkspaceScope("/api/workspace/fleet/summary"), {
    headers: v1Headers(),
  });
  if (!res.ok) {
    return null;
  }
  const data = (await res.json()) as FleetSummaryResponse;
  if (data.status !== "ok") {
    return null;
  }
  return {
    org_id: data.org_id ?? "default",
    repo_count: data.repo_count ?? 0,
    health_score: data.health_score ?? 0,
    critical_count: data.critical_count ?? 0,
    stale_repos: data.stale_repos ?? 0,
  };
}

async function fetchEnterprisePortfolio(orgId: string): Promise<OrganizationPortfolioSummary | null> {
  const headers = v1Headers();
  const res = await fetch(`/v1/api/enterprise/portfolio/${encodeURIComponent(orgId)}`, { headers });
  if (!res.ok) {
    return null;
  }
  const data = (await res.json()) as EnterprisePortfolioResponse;
  const portfolio = data.portfolio_view?.portfolio;
  if (!portfolio) {
    return null;
  }
  return {
    org_id: orgId,
    repo_count: portfolio.repo_count ?? 0,
    health_score: portfolio.health_score ?? 0,
    critical_count: portfolio.critical_count ?? 0,
    stale_repos: portfolio.stale_repos ?? 0,
  };
}

export function useOrganizationProjects() {
  const reposQuery = useQuery({
    queryKey: ["organization", "repos"],
    queryFn: fetchWorkspaceRepos,
    staleTime: 30_000,
  });

  const summaryQuery = useQuery({
    queryKey: ["organization", "portfolio-summary"],
    queryFn: async (): Promise<OrganizationPortfolioSummary | null> => {
      const fleet = await fetchFleetSummary();
      if (fleet) {
        return fleet;
      }
      const tenant = readAuthHeadersFromStorage()[V1_TENANT_HEADER] ?? "default";
      return fetchEnterprisePortfolio(tenant);
    },
    staleTime: 60_000,
  });

  const projects = enrichProjects(reposQuery.data ?? []);
  const orgCount = projects.filter((row) => row.segment === "organization").length;
  const soloCount = projects.filter((row) => row.segment === "solo").length;

  return {
    projects,
    orgCount,
    soloCount,
    summary: summaryQuery.data,
    isLoading: reposQuery.isLoading,
    isError: reposQuery.isError,
    error: reposQuery.error,
    refetch: reposQuery.refetch,
  };
}
