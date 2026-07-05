import type { ViewKind } from "@/lib/types";
import { fetchWorkspaceView } from "@/lib/bff-fetch";
import type { Density } from "@/lib/workspace-modes";

export { BFF_DENSITY_HEADER } from "@/lib/bff-fetch";

/** Sprint 5 — v1 workspace view endpoints (ENG-0407). */
export const VIEW_API_PATHS: Record<ViewKind, string> = {
  executive: "/v1/api/workspace/view/executive",
  engineering: "/v1/api/workspace/view/engineering",
  security: "/v1/api/workspace/view/security",
  platform: "/v1/api/workspace/view/platform",
  fleet: "/v1/api/workspace/view/fleet",
  repository: "/v1/api/workspace/view/repository",
  trends: "/v1/api/workspace/view/trends",
  compliance: "/v1/api/workspace/view/compliance",
  workflow: "/v1/api/workspace/view/workflow",
  benchmarks: "/v1/api/workspace/view/benchmarks",
  policy: "/v1/api/workspace/view/policy",
  pull_request: "/v1/api/workspace/view/pull_request",
};

export function fetchViewProjection(viewKind: ViewKind, density: Density) {
  return fetchWorkspaceView(viewKind, density);
}
