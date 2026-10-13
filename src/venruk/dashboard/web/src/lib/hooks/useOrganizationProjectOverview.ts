import { useQuery } from "@tanstack/react-query";

import { urlWithRepoScope } from "@/lib/organization-project-routes";
import type { ViewDTO } from "@/lib/types";
import { v1Headers, V1_DENSITY_HEADER } from "@/lib/v1-api";
import type { Density } from "@/lib/workspace-modes";
import type { WorkspaceRepoOption } from "@/lib/workspace-repo-context";

import { useOrganizationProjects } from "./useOrganizationProjects";

async function fetchEngineeringViewForRepo(
  repoId: string,
  projectRoot: string | null | undefined,
  density: Density,
): Promise<ViewDTO | null> {
  const url = urlWithRepoScope("/v1/api/workspace/view/engineering", repoId, projectRoot);
  const res = await fetch(url, {
    headers: {
      ...v1Headers(density),
      [V1_DENSITY_HEADER]: density,
    },
  });
  if (!res.ok) {
    throw new Error(`engineering view ${res.status}`);
  }
  const data = (await res.json()) as { view?: ViewDTO; status?: string; message?: string };
  if (data.status === "error") {
    throw new Error(data.message ?? "engineering view error");
  }
  return data.view ?? null;
}

export function useOrganizationProjectOverview(repoId: string | null, density: Density) {
  const { projects, isLoading: projectsLoading } = useOrganizationProjects();

  const project: WorkspaceRepoOption | undefined = repoId
    ? projects.find((row) => row.repo_id === repoId)
    : undefined;

  const viewQuery = useQuery({
    queryKey: ["organization", "project-overview", repoId, density],
    queryFn: () =>
      fetchEngineeringViewForRepo(repoId!, project?.project_root ?? null, density),
    enabled: Boolean(repoId && project),
    staleTime: 30_000,
  });

  return {
    project,
    view: viewQuery.data ?? null,
    isLoading: projectsLoading || (Boolean(repoId) && viewQuery.isLoading),
    isError: viewQuery.isError,
    error: viewQuery.error,
    refetch: viewQuery.refetch,
    unknownProject: Boolean(repoId && !projectsLoading && !project),
  };
}
