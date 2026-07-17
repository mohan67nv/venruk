import { organizationSubviewPath, type OrganizationSubview } from "@/lib/organization-workspace";
import type { FaceModeId, FaceModeRegistration } from "@/lib/workspace-modes";
import type { PlatformWorkspaceId } from "@/lib/workspace-platform-routes";

export type SidebarContextAction = "pr-review" | "command-palette";

export interface SidebarContextItem {
  id: string;
  label: string;
  kind: "mode" | "route" | "action";
  modeId?: FaceModeId;
  href?: string;
  action?: SidebarContextAction;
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
  },
): SidebarContextItem[] {
  switch (platformId) {
    case "home":
      return [{ id: "mission-control", label: "Mission control", kind: "route", href: "/" }];
    case "engineering":
      return [
        ...options.modes.map((mode) => ({
          id: mode.modeId,
          label: mode.label,
          kind: "mode" as const,
          modeId: mode.modeId,
        })),
        { id: "pr-review", label: "PR Review", kind: "action", action: "pr-review" as const },
      ];
    case "execution":
      return [{ id: "queue", label: "Remediation queue", kind: "route", href: "/execution" }];
    case "knowledge":
      return [{ id: "library", label: "Library", kind: "route", href: "/knowledge" }];
    case "organization":
      return options.orgSubviews.map((subview) => ({
        id: subview,
        label: ORG_LABELS[subview],
        kind: "route" as const,
        href: organizationSubviewPath(subview),
      }));
    case "settings":
      return [{ id: "general", label: "General", kind: "route", href: "/settings" }];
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
