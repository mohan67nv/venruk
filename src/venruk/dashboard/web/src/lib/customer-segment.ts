import type { OrganizationSubview } from "@/lib/organization-workspace";
import type { PlatformWorkspaceId } from "@/lib/workspace-platform-routes";

export type CustomerSegment = "solo" | "small_team" | "medium" | "organization";

export interface SegmentSignals {
  repo_count: number;
  team_count: number;
  tenant_id: string;
  tier: string;
  fleet_enabled: boolean;
  org_tenant: boolean;
}

export interface SegmentPolicy {
  segment: CustomerSegment;
  platformWorkspaceIds: readonly PlatformWorkspaceId[];
  organizationSubviews: readonly OrganizationSubview[];
  defaultLanding: string;
  showOrganizationInSidebar: boolean;
  emptyStateCopy: {
    organizationHidden: string;
    organizationSubviewBlocked: string;
  };
}

const ALL_PLATFORM: readonly PlatformWorkspaceId[] = [
  "home",
  "engineering",
  "execution",
  "knowledge",
  "organization",
  "settings",
] as const;

const SOLO_PLATFORM: readonly PlatformWorkspaceId[] = [
  "home",
  "engineering",
  "execution",
  "knowledge",
  "settings",
] as const;

const ALL_ORG_SUBVIEWS: readonly OrganizationSubview[] = [
  "portfolio",
  "projects",
  "people",
  "reports",
] as const;

const SMALL_TEAM_ORG_SUBVIEWS: readonly OrganizationSubview[] = ["projects", "people"] as const;

const MEDIUM_ORG_SUBVIEWS: readonly OrganizationSubview[] = [
  "portfolio",
  "projects",
  "people",
  "reports",
] as const;

export function buildSegmentPolicy(segment: CustomerSegment): SegmentPolicy {
  switch (segment) {
    case "solo":
      return {
        segment,
        platformWorkspaceIds: SOLO_PLATFORM,
        organizationSubviews: [],
        defaultLanding: "/engineering",
        showOrganizationInSidebar: false,
        emptyStateCopy: {
          organizationHidden:
            "Organization workspace unlocks when you connect a second repository or join a team tenant.",
          organizationSubviewBlocked: "This organization view is not available on the solo segment.",
        },
      };
    case "small_team":
      return {
        segment,
        platformWorkspaceIds: ALL_PLATFORM,
        organizationSubviews: SMALL_TEAM_ORG_SUBVIEWS,
        defaultLanding: "/organization/projects",
        showOrganizationInSidebar: true,
        emptyStateCopy: {
          organizationHidden: "Portfolio and reports unlock on medium and organization segments.",
          organizationSubviewBlocked:
            "Upgrade to a medium segment (11+ repos or multiple teams) for portfolio and reports.",
        },
      };
    case "medium":
      return {
        segment,
        platformWorkspaceIds: ALL_PLATFORM,
        organizationSubviews: MEDIUM_ORG_SUBVIEWS,
        defaultLanding: "/organization",
        showOrganizationInSidebar: true,
        emptyStateCopy: {
          organizationHidden: "",
          organizationSubviewBlocked: "This view is not enabled for your segment.",
        },
      };
    case "organization":
      return {
        segment,
        platformWorkspaceIds: ALL_PLATFORM,
        organizationSubviews: ALL_ORG_SUBVIEWS,
        defaultLanding: "/organization",
        showOrganizationInSidebar: true,
        emptyStateCopy: {
          organizationHidden: "",
          organizationSubviewBlocked: "This view is not enabled for your segment.",
        },
      };
    default:
      return buildSegmentPolicy("solo");
  }
}

export function isOrganizationSubviewAllowed(
  segment: CustomerSegment,
  subview: OrganizationSubview,
): boolean {
  return buildSegmentPolicy(segment).organizationSubviews.includes(subview);
}

export function filterPlatformWorkspaces<T extends { id: PlatformWorkspaceId }>(
  workspaces: readonly T[],
  policy: SegmentPolicy,
): T[] {
  const allowed = new Set(policy.platformWorkspaceIds);
  return workspaces.filter((workspace) => allowed.has(workspace.id));
}
