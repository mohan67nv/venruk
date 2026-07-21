/** Mirrors src/venruk/platform/entitlements_manifest.json — keep in sync. */
import manifest from "@/lib/entitlements_manifest.json";

export type EntitlementFlag =
  | "venruk_ai"
  | "execution"
  | "knowledge_publishing"
  | "fix_pr_create"
  | "graph_intel"
  | "adaptive_composition";

export interface TierEntitlements {
  billing_tier: string;
  repos_max: number | null;
  ai_ask_monthly: number;
  face_modes_max: number;
  adaptive_composition: boolean;
  venruk_ai: boolean;
  execution: boolean;
  knowledge_publishing: boolean;
  fix_pr_create: boolean;
  graph_intel: boolean;
  org_learning_scope: string;
  watch_repos_max: number | null;
  watch_sse: boolean;
}

export interface GhostFeature {
  feature: string;
  first_used_at: string;
  last_used_at: string;
  message: string;
}

export interface AccountEntitlementsPayload {
  status: string;
  billing_tier: string;
  effective_tier: string;
  trial_active: boolean;
  trial_ends_at: string | null;
  trial_days_left: number | null;
  founding_dev: boolean;
  entitlements: TierEntitlements;
  ghost_features: GhostFeature[];
  manifest_version?: string;
  product_label?: { venruk_ai: string; upgrade_cta: string };
}

const tiers = manifest.tiers as Record<string, TierEntitlements>;
const sidebarGates = manifest.sidebar_gates as Record<string, EntitlementFlag>;

export const VENRUK_AI_LABEL = manifest.product_label.venruk_ai;
export const UPGRADE_CTA = manifest.product_label.upgrade_cta;

export function tierEntitlementsFor(tier: string): TierEntitlements {
  const key = tier.toLowerCase();
  if (key === "trial") {
    return tiers.pro;
  }
  return tiers[key] ?? tiers.free;
}

export function headerTierForEffective(effectiveTier: string): string {
  if (effectiveTier === "trial") {
    return "pro";
  }
  return effectiveTier;
}

export function sidebarGateKey(platformId: string, itemId: string): string {
  return `${platformId}:${itemId}`;
}

export function sidebarRequiredEntitlement(
  platformId: string,
  itemId: string,
): EntitlementFlag | undefined {
  return sidebarGates[sidebarGateKey(platformId, itemId)];
}

export function isEntitlementGranted(
  entitlements: TierEntitlements,
  flag: EntitlementFlag,
): boolean {
  return Boolean(entitlements[flag]);
}

export function ghostForFeature(
  ghosts: readonly GhostFeature[],
  feature: string,
): GhostFeature | undefined {
  return ghosts.find((ghost) => ghost.feature === feature);
}
