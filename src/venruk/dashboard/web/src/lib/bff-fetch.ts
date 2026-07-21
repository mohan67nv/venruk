import type { Density, ReportProfile } from "@/lib/workspace-modes";
import type { ViewKind } from "@/lib/types";
import { withWorkspaceScope } from "@/lib/workspace-repo-context";
import { V1_DENSITY_HEADER, v1Headers } from "@/lib/v1-api";

/** BFF request headers — legacy aliases kept for compatibility. */
export const BFF_DENSITY_HEADER = V1_DENSITY_HEADER;
export const BFF_PROFILE_HEADER = "X-Venruk-Profile";

function viewInit(density: Density): RequestInit {
  return { headers: v1Headers(density) };
}

/** Sprint 5 — workspace views route through /v1/api/* (ENG-0407). */
export function fetchWorkspaceView(viewKind: ViewKind, density: Density): Promise<Response> {
  const scoped = (path: string) => fetch(withWorkspaceScope(path), viewInit(density));
  switch (viewKind) {
    case "executive":
      return scoped("/v1/api/workspace/view/executive");
    case "engineering":
      return scoped("/v1/api/workspace/view/engineering");
    case "security":
      return scoped("/v1/api/workspace/view/security");
    case "platform":
      return scoped("/v1/api/workspace/view/platform");
    case "fleet":
      return scoped("/v1/api/workspace/view/fleet");
    case "repository":
      return scoped("/v1/api/workspace/view/repository");
    case "trends":
      return scoped("/v1/api/workspace/view/trends");
    case "compliance":
      return scoped("/v1/api/workspace/view/compliance");
    case "workflow":
      return scoped("/v1/api/workspace/view/workflow");
    case "benchmarks":
      return scoped("/v1/api/workspace/view/benchmarks");
    case "policy":
      return scoped("/v1/api/workspace/view/policy");
    case "pull_request":
      return scoped("/v1/api/workspace/view/pull_request");
    default: {
      const _exhaustive: never = viewKind;
      return Promise.reject(new Error(`Unknown view kind: ${String(_exhaustive)}`));
    }
  }
}

export function fetchWorkspaceReport(profile: ReportProfile): Promise<Response> {
  return fetch(withWorkspaceScope("/api/workspace/report"), {
    headers: { [BFF_PROFILE_HEADER]: profile, ...v1Headers() },
  });
}

export function fetchWorkspaceDashboards(): Promise<Response> {
  return fetch(withWorkspaceScope("/api/workspace/dashboards"), { headers: v1Headers() });
}

export function fetchWorkspaceMeta(): Promise<Response> {
  return fetch(withWorkspaceScope("/api/workspace/meta"), { headers: v1Headers() });
}
