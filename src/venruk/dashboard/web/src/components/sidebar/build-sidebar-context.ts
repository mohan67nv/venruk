import { organizationSubviewPath, type OrganizationSubview } from "@/lib/organization-workspace";
import type { FaceModeId, FaceModeRegistration } from "@/lib/workspace-modes";
import type { PlatformWorkspaceId } from "@/lib/workspace-platform-routes";

export interface SidebarContextItem {
  id: string;
  label: string;
  kind: "mode" | "platform" | "org" | "link" | "action";
  modeId?: FaceModeId;
  platformId?: PlatformWorkspaceId;
  orgSubview?: OrganizationSubview;
  href?: string;
}

export function buildSidebarContextItems(
  platformId: PlatformWorkspaceId,
  options: {
    modes: readonly FaceModeRegistration[];
    orgSubviews: readonly OrganizationSubview[];
    includePrReview?: boolean;
  },
): SidebarContextItem[] {
  switch (platformId) {
    case "home":
      return [
        { id: "home-mission", label: "Mission control", kind: "platform", platformId: "home" },
        { id: "home-engineering", label: "Engineering overview", kind: "mode", modeId: "engineering" },
        { id: "home-executive", label: "Executive brief", kind: "mode", modeId: "executive" },
        { id: "home-trends", label: "Trends", kind: "mode", modeId: "trends" },
      ];
    case "engineering":
      return [
        ...options.modes.map((mode) => ({
          id: `mode-${mode.modeId}`,
          label: mode.label,
          kind: "mode" as const,
          modeId: mode.modeId,
        })),
        ...(options.includePrReview
          ? [{ id: "pr-review", label: "PR Review", kind: "action" as const }]
          : []),
      ];
    case "execution":
      return [{ id: "execution-queue", label: "Remediation queue", kind: "platform", platformId: "execution" }];
    case "knowledge":
      return [
        { id: "knowledge-library", label: "Library", kind: "platform", platformId: "knowledge" },
        { id: "knowledge-passport", label: "Passport", kind: "link", href: "/knowledge" },
      ];
    case "organization":
      return options.orgSubviews.map((subview) => ({
        id: `org-${subview}`,
        label: orgSubviewLabel(subview),
        kind: "org" as const,
        orgSubview: subview,
        href: organizationSubviewPath(subview),
      }));
    case "settings":
      return [{ id: "settings-general", label: "General", kind: "platform", platformId: "settings" }];
    default:
      return [];
  }
}

function orgSubviewLabel(subview: OrganizationSubview): string {
  switch (subview) {
    case "portfolio":
      return "Portfolio";
    case "projects":
      return "Projects";
    case "people":
      return "People";
    case "reports":
      return "Reports";
    default:
      return subview;
  }
}

export function isSidebarContextItemActive(
  item: SidebarContextItem,
  context: {
    platformId: PlatformWorkspaceId;
    activeModeId: FaceModeId;
    activeOrgSubview: OrganizationSubview;
    prReviewOpen: boolean;
  },
): boolean {
  switch (item.kind) {
    case "mode":
      return context.platformId === "engineering" && item.modeId === context.activeModeId;
    case "platform":
      return item.platformId === context.platformId;
    case "org":
      return context.platformId === "organization" && item.orgSubview === context.activeOrgSubview;
    case "action":
      return item.id === "pr-review" && context.prReviewOpen;
    case "link":
      return context.platformId === "knowledge";
    default:
      return false;
  }
}
