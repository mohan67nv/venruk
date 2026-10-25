import { useQuery } from "@tanstack/react-query";

import { urlWithRepoScope } from "@/lib/organization-project-routes";
import { v1Headers } from "@/lib/v1-api";

import { useOrganizationProjects } from "./useOrganizationProjects";

export type ProjectScanRow = {
  scan_id: string;
  repo_id?: string;
  status?: string;
  scan_mode?: string;
  created_at?: string;
  updated_at?: string;
  timestamp?: string;
  grade?: string;
  findings_count?: number;
  critical_count?: number;
  high_count?: number;
  git_commit?: string | null;
  git_branch?: string | null;
  duration_seconds?: number;
  error_message?: string | null;
};

export type ScanCompareDelta = {
  findings_count: number;
  critical_count: number;
  high_count: number;
  grade_from?: string;
  grade_to?: string;
};

async function fetchProjectScans(
  repoId: string,
  projectRoot: string | null | undefined,
  statusFilter: string,
): Promise<ProjectScanRow[]> {
  const base = urlWithRepoScope("/v1/api/workspace/scans", repoId, projectRoot);
  const url = statusFilter ? `${base}&status=${encodeURIComponent(statusFilter)}` : base;
  const res = await fetch(url, { headers: v1Headers() });
  if (!res.ok) {
    throw new Error(`project scans ${res.status}`);
  }
  const data = (await res.json()) as { scans?: ProjectScanRow[] };
  return data.scans ?? [];
}

async function fetchScanCompare(
  repoId: string,
  projectRoot: string | null | undefined,
  scanA: string,
  scanB: string,
): Promise<{ scan_a: ProjectScanRow; scan_b: ProjectScanRow; delta: ScanCompareDelta }> {
  const params = new URLSearchParams({
    scan_a: scanA,
    scan_b: scanB,
    repo_id: repoId,
  });
  if (projectRoot) {
    params.set("project_root", projectRoot);
  }
  const res = await fetch(`/v1/api/workspace/scans/compare?${params.toString()}`, {
    headers: v1Headers(),
  });
  if (!res.ok) {
    throw new Error(`scan compare ${res.status}`);
  }
  const data = (await res.json()) as {
    scan_a: ProjectScanRow;
    scan_b: ProjectScanRow;
    delta: ScanCompareDelta;
  };
  return data;
}

export function useOrganizationProjectScans(
  repoId: string | null,
  options?: { statusFilter?: string; compareA?: string | null; compareB?: string | null },
) {
  const statusFilter = options?.statusFilter ?? "";
  const compareA = options?.compareA ?? null;
  const compareB = options?.compareB ?? null;
  const { projects, isLoading: projectsLoading } = useOrganizationProjects();

  const project = repoId ? projects.find((row) => row.repo_id === repoId) : undefined;
  const projectRoot = project?.project_root ?? null;

  const scansQuery = useQuery({
    queryKey: ["organization", "project-scans", repoId, projectRoot, statusFilter],
    queryFn: () => fetchProjectScans(repoId!, projectRoot, statusFilter),
    enabled: Boolean(repoId && project),
    staleTime: 15_000,
  });

  const compareQuery = useQuery({
    queryKey: ["organization", "scan-compare", repoId, compareA, compareB, projectRoot],
    queryFn: () => fetchScanCompare(repoId!, projectRoot, compareA!, compareB!),
    enabled: Boolean(repoId && project && compareA && compareB && compareA !== compareB),
    staleTime: 30_000,
  });

  return {
    project,
    scans: scansQuery.data ?? [],
    compare: compareQuery.data ?? null,
    isLoading: projectsLoading || (Boolean(repoId) && scansQuery.isLoading),
    isCompareLoading: compareQuery.isLoading,
    isError: scansQuery.isError,
    error: scansQuery.error,
    refetch: scansQuery.refetch,
    unknownProject: Boolean(repoId && !projectsLoading && !project),
  };
}

export function scanTimestamp(row: ProjectScanRow): string {
  return row.updated_at ?? row.timestamp ?? row.created_at ?? "";
}

export function formatScanWhen(iso: string): string {
  const parsed = Date.parse(iso);
  if (Number.isNaN(parsed)) {
    return iso || "—";
  }
  return new Date(parsed).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
