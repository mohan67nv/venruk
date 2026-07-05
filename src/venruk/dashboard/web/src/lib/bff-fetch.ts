import type { Density, ReportProfile } from "@/lib/workspace-modes";
import type { ViewKind } from "@/lib/types";
import { V1_DENSITY_HEADER, v1Headers } from "@/lib/v1-api";

/** BFF request headers — legacy aliases kept for compatibility. */
export const BFF_DENSITY_HEADER = V1_DENSITY_HEADER;
export const BFF_PROFILE_HEADER = "X-Venruk-Profile";

function viewInit(density: Density): RequestInit {
  return { headers: v1Headers(density) };
}

/** Sprint 5 — workspace views route through /v1/api/* (ENG-0407). */
export function fetchWorkspaceView(viewKind: ViewKind, density: Density): Promise<Response> {
  switch (viewKind) {
    case "executive":
      return fetch("/v1/api/workspace/view/executive", viewInit(density));
    case "engineering":
      return fetch("/v1/api/workspace/view/engineering", viewInit(density));
    case "security":
      return fetch("/v1/api/workspace/view/security", viewInit(density));
    case "platform":
      return fetch("/v1/api/workspace/view/platform", viewInit(density));
    case "fleet":
      return fetch("/v1/api/workspace/view/fleet", viewInit(density));
    case "repository":
      return fetch("/v1/api/workspace/view/repository", viewInit(density));
    case "trends":
      return fetch("/v1/api/workspace/view/trends", viewInit(density));
    case "compliance":
      return fetch("/v1/api/workspace/view/compliance", viewInit(density));
    case "workflow":
      return fetch("/v1/api/workspace/view/workflow", viewInit(density));
    case "benchmarks":
      return fetch("/v1/api/workspace/view/benchmarks", viewInit(density));
    case "policy":
      return fetch("/v1/api/workspace/view/policy", viewInit(density));
    case "pull_request":
      return fetch("/v1/api/workspace/view/pull_request", viewInit(density));
    default: {
      const _exhaustive: never = viewKind;
      return Promise.reject(new Error(`Unknown view kind: ${String(_exhaustive)}`));
    }
  }
}

export function fetchWorkspaceReport(profile: ReportProfile): Promise<Response> {
  return fetch("/api/workspace/report", {
    headers: { [BFF_PROFILE_HEADER]: profile },
  });
}

export function fetchWorkspaceDashboards(): Promise<Response> {
  return fetch("/api/workspace/dashboards");
}

export function fetchWorkspaceMeta(): Promise<Response> {
  return fetch("/api/workspace/meta");
}
