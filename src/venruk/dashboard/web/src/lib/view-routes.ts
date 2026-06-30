import type { ViewKind } from "@/lib/types";
import { fetchWorkspaceView } from "@/lib/bff-fetch";
import type { Density } from "@/lib/workspace-modes";

export { BFF_DENSITY_HEADER } from "@/lib/bff-fetch";

/** Static workspace view endpoints — must match ViewKind in projections/models.py */
export const VIEW_API_PATHS: Record<ViewKind, string> = {
  executive: "/api/workspace/view/executive",
  engineering: "/api/workspace/view/engineering",
  security: "/api/workspace/view/security",
  platform: "/api/workspace/view/platform",
  fleet: "/api/workspace/view/fleet",
  repository: "/api/workspace/view/repository",
  trends: "/api/workspace/view/trends",
  compliance: "/api/workspace/view/compliance",
  workflow: "/api/workspace/view/workflow",
  benchmarks: "/api/workspace/view/benchmarks",
  policy: "/api/workspace/view/policy",
  pull_request: "/api/workspace/view/pull_request",
};

export function fetchViewProjection(viewKind: ViewKind, density: Density) {
  return fetchWorkspaceView(viewKind, density);
}
