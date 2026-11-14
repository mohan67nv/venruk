import type { WidgetDTO } from "@/lib/types";
import type { FaceWidgetId } from "@/lib/widget-registry";
import { resolveFaceWidgetId } from "@/lib/widget-registry";
import { getVenrukTier } from "@/lib/v1-api";

/** Executive portfolio widgets — team tier and above. */
const EXECUTIVE_WIDGETS: readonly FaceWidgetId[] = [
  "executive-summary",
  "executive-kpi-strip",
  "executive-risk-posture",
  "executive-decisions",
];

/** Fleet / portfolio widgets — pro tier and above. */
const FLEET_WIDGETS: readonly FaceWidgetId[] = [
  "fleet-health",
  "pipeline-health",
  "deployment-health",
  "repository-ranking",
  "portfolio-trend",
  "benchmark-against-fleet",
  "language-distribution",
  "dependency-graph",
  "ownership",
];

/** Advanced reasoning widgets — business tier and above. */
const ADVANCED_INTEL_WIDGETS: readonly FaceWidgetId[] = [
  "prediction",
  "explainability",
  "confidence-breakdown",
  "root-cause",
  "blast-radius",
  "correlation",
  "similar-issue",
  "source-attribution",
  "recommendation-impact",
];

const COMMUNITY_FREE_BLOCKED = new Set<string>([...EXECUTIVE_WIDGETS, ...FLEET_WIDGETS, ...ADVANCED_INTEL_WIDGETS]);
const PRO_BLOCKED = new Set<string>([...FLEET_WIDGETS, ...ADVANCED_INTEL_WIDGETS]);
const TEAM_BLOCKED = new Set<string>([...ADVANCED_INTEL_WIDGETS]);

function blockedWidgetIdsForTier(tier: string): ReadonlySet<string> {
  const normalized = tier.toLowerCase();
  if (normalized === "community" || normalized === "free") {
    return COMMUNITY_FREE_BLOCKED;
  }
  if (normalized === "pro") {
    return PRO_BLOCKED;
  }
  if (normalized === "team") {
    return TEAM_BLOCKED;
  }
  return new Set();
}

/** Returns true when the widget may render for the active tenant tier. */
export function isWidgetAllowedForTier(widgetId: string, tier?: string): boolean {
  const activeTier = tier ?? getVenrukTier();
  return !blockedWidgetIdsForTier(activeTier).has(widgetId);
}

/** Filter projection widgets before render — mirrors backend domain gating at the UI layer. */
export function filterWidgetsByTier(widgets: WidgetDTO[], tier?: string): WidgetDTO[] {
  const activeTier = tier ?? getVenrukTier();
  const blocked = blockedWidgetIdsForTier(activeTier);
  if (blocked.size === 0) {
    return widgets;
  }
  return widgets.filter((widget) => {
    const id = resolveFaceWidgetId(widget);
    if (!id) {
      return true;
    }
    return !blocked.has(id);
  });
}
