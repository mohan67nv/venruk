import { organizationSubviewPath, type OrganizationSubview } from "@/lib/organization-workspace";
import type { FaceModeId, FaceModeRegistration } from "@/lib/workspace-modes";
import type { PlatformWorkspaceId } from "@/lib/workspace-platform-routes";
import type { EntitlementFlag, GhostFeature, TierEntitlements } from "@/lib/entitlements";
import {
  ghostForFeature,
  isEntitlementGranted,
  sidebarRequiredEntitlement,
} from "@/lib/entitlements";

export type SidebarContextAction = "pr-review" | "command-palette";

export interface SidebarContextItem {
  id: string;
  label: string;
  kind: "mode" | "route" | "action";
  modeId?: FaceModeId;
  href?: string;
  action?: SidebarContextAction;
  locked?: boolean;
  ghostMessage?: string;
}

const ORG_LABELS: Record<OrganizationSubview, string> = {
  portfolio: "Portfolio",
  projects: "Projects",
  people: "People",
  reports: "Reports",
};

export function getSidebarContextItems(
  platformId: PlatformWorkspaceId,
  options: {
    modes: readonly FaceModeRegistration[];
    orgSubviews: readonly OrganizationSubview[];
    entitlements?: TierEntitlements;
    ghostFeatures?: readonly GhostFeature[];
  },
): SidebarContextItem[] {
  const applyLocks = (items: SidebarContextItem[]): SidebarContextItem[] => {
    if (!options.entitlements) {
      return items;
    }
    return items.map((item) => {
      const required = sidebarRequiredEntitlement(platformId, item.id);
      if (!required) {
        return item;
      }
      const granted = isEntitlementGranted(options.entitlements!, required as EntitlementFlag);
      if (granted) {
        return item;
      }
      const ghost = ghostForFeature(options.ghostFeatures ?? [], required);
      return {
        ...item,
        locked: true,
        ghostMessage: ghost?.message,
      };
    });
  };

  switch (platformId) {
    case "home":
      return applyLocks([
        { id: "mission-control", label: "Mission control", kind: "route", href: "/" },
        { id: "venruk-ai", label: "Venruk AI", kind: "route", href: "/venruk-ai" },
      ]);
    case "engineering":
      return applyLocks([
        ...options.modes.map((mode) => ({
          id: mode.modeId,
          label: mode.label,
          kind: "mode" as const,
          modeId: mode.modeId,
        })),
        { id: "venruk-ai", label: "Venruk AI", kind: "route", href: "/venruk-ai" },
        { id: "pr-review", label: "PR Review", kind: "action", action: "pr-review" as const },
      ]);
    case "execution":
      return applyLocks([{ id: "queue", label: "Remediation queue", kind: "route", href: "/execution" }]);
    case "knowledge":
      return applyLocks([
        { id: "library", label: "Library", kind: "route", href: "/knowledge" },
        { id: "passport", label: "Passport", kind: "route", href: "/knowledge/passport" },
      ]);
    case "organization":
      return applyLocks(
        options.orgSubviews.map((subview) => ({
          id: subview,
          label: ORG_LABELS[subview],
          kind: "route" as const,
          href: organizationSubviewPath(subview),
        })),
      );
    case "settings":
      return applyLocks([
        { id: "general", label: "General", kind: "route", href: "/settings" },
        { id: "policies", label: "Policies", kind: "route", href: "/settings/policies" },
        { id: "suppressions", label: "Suppressions", kind: "route", href: "/settings/suppressions" },
      ]);
    default:
      return [];
  }
}

export function isSidebarContextItemActive(
  platformId: PlatformWorkspaceId,
  item: SidebarContextItem,
  options: {
    activeModeId: FaceModeId;
    activeOrgSubview: OrganizationSubview;
    pathname: string;
  },
): boolean {
  if (item.kind === "mode" && item.modeId) {
    return platformId === "engineering" && options.activeModeId === item.modeId;
  }
  if (item.kind === "route" && item.href) {
    if (platformId === "organization") {
      if (item.id === "portfolio") {
        return options.activeOrgSubview === "portfolio";
      }
      if (item.id === "projects") {
        return options.activeOrgSubview === "projects";
      }
      if (item.id === "people") {
        return options.activeOrgSubview === "people";
      }
      if (item.id === "reports") {
        return options.activeOrgSubview === "reports";
      }
    }
    return options.pathname === item.href || options.pathname.startsWith(`${item.href}/`);
  }
  return false;
}
