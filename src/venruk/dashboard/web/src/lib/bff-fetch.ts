import type { Density, ReportProfile } from "@/lib/workspace-modes";
import type { ViewKind } from "@/lib/types";

/** BFF request headers — must match venruk.dashboard.server aliases. */
export const BFF_DENSITY_HEADER = "X-Venruk-Density";
export const BFF_PROFILE_HEADER = "X-Venruk-Profile";

function densityInit(density: Density): RequestInit {
  return { headers: { [BFF_DENSITY_HEADER]: density } };
}

/** Same-origin BFF fetch with literal paths only (CC-JS-005 safe). */
export function fetchWorkspaceView(viewKind: ViewKind, density: Density): Promise<Response> {
  switch (viewKind) {
    case "executive":
      return fetch("/api/workspace/view/executive", densityInit(density));
    case "engineering":
      return fetch("/api/workspace/view/engineering", densityInit(density));
    case "security":
      return fetch("/api/workspace/view/security", densityInit(density));
    case "platform":
      return fetch("/api/workspace/view/platform", densityInit(density));
    case "fleet":
      return fetch("/api/workspace/view/fleet", densityInit(density));
    case "repository":
      return fetch("/api/workspace/view/repository", densityInit(density));
    case "trends":
      return fetch("/api/workspace/view/trends", densityInit(density));
    case "compliance":
      return fetch("/api/workspace/view/compliance", densityInit(density));
    case "workflow":
      return fetch("/api/workspace/view/workflow", densityInit(density));
    case "benchmarks":
      return fetch("/api/workspace/view/benchmarks", densityInit(density));
    case "policy":
      return fetch("/api/workspace/view/policy", densityInit(density));
    case "pull_request":
      return fetch("/api/workspace/view/pull_request", densityInit(density));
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
