/** P-02 — platform workspace routes (path-based navigation). */

import type { FaceModeId } from "@/lib/workspace-modes";
import type { Density, ReportProfile } from "@/lib/types";

export type PlatformWorkspaceId =
  | "home"
  | "engineering"
  | "execution"
  | "knowledge"
  | "organization"
  | "settings";

export interface PlatformWorkspace {
  id: PlatformWorkspaceId;
  path: string;
  label: string;
  description: string;
  /** Face modes appear in sidebar only for these workspaces. */
  showsFaceModes: boolean;
}

export const PLATFORM_WORKSPACES: readonly PlatformWorkspace[] = [
  {
    id: "home",
    path: "/",
    label: "Home",
    description: "Engineering briefing, quick actions, and recent activity.",
    showsFaceModes: false,
  },
  {
    id: "engineering",
    path: "/engineering",
    label: "Engineering",
    description: "Repository intelligence, security, quality, and delivery views.",
    showsFaceModes: true,
  },
  {
    id: "execution",
    path: "/execution",
    label: "Execution",
    description: "Sessions, workflows, and delivery execution.",
    showsFaceModes: false,
  },
  {
    id: "knowledge",
    path: "/knowledge",
    label: "Knowledge",
    description: "Engineering knowledge graph and published findings.",
    showsFaceModes: false,
  },
  {
    id: "organization",
    path: "/organization",
    label: "Organization",
    description: "Portfolio, fleet, and tenant administration.",
    showsFaceModes: false,
  },
  {
    id: "settings",
    path: "/settings",
    label: "Settings",
    description: "Profile, integrations, and workspace preferences.",
    showsFaceModes: false,
  },
] as const;

const PATH_TO_PLATFORM = new Map(
  PLATFORM_WORKSPACES.map((workspace) => [workspace.path, workspace.id]),
);

export function isPlatformWorkspaceId(value: string): value is PlatformWorkspaceId {
  return PLATFORM_WORKSPACES.some((workspace) => workspace.id === value);
}

export function getPlatformWorkspace(id: PlatformWorkspaceId): PlatformWorkspace {
  const match = PLATFORM_WORKSPACES.find((workspace) => workspace.id === id);
  if (!match) {
    return PLATFORM_WORKSPACES[0];
  }
  return match;
}

export function platformFromPathname(pathname: string): PlatformWorkspaceId {
  const normalized = pathname === "" ? "/" : pathname.replace(/\/$/, "") || "/";
  if (normalized === "/") {
    return "home";
  }
  if (normalized === "/notifications" || normalized.startsWith("/notifications/")) {
    return "settings";
  }
  if (normalized === "/onboarding" || normalized.startsWith("/onboarding/")) {
    return "home";
  }
  if (normalized === "/venruk-ai" || normalized.startsWith("/venruk-ai/")) {
    return "home";
  }
  if (normalized === "/copilot" || normalized.startsWith("/copilot/")) {
    return "home";
  }
  if (normalized.startsWith("/onboarding")) {
    return "home";
  }
  if (normalized.startsWith("/notifications")) {
    return "settings";
  }
  for (const workspace of PLATFORM_WORKSPACES) {
    if (workspace.path === "/") {
      continue;
    }
    if (normalized === workspace.path || normalized.startsWith(`${workspace.path}/`)) {
      return workspace.id;
    }
  }
  return "engineering";
}

export function platformPath(id: PlatformWorkspaceId): string {
  return getPlatformWorkspace(id).path;
}

export function buildWorkspaceUrl(options: {
  platform: PlatformWorkspaceId;
  modeId?: FaceModeId;
  profile?: ReportProfile;
  density?: Density;
}): string {
  const base = platformPath(options.platform);
  const params = new URLSearchParams();
  if (options.modeId && (options.platform === "engineering" || options.platform === "home")) {
    params.set("mode", options.modeId);
  }
  if (options.profile) {
    params.set("profile", options.profile);
  }
  if (options.density) {
    params.set("density", options.density);
  }
  const query = params.toString();
  return query ? `${base}?${query}` : base;
}

export function listPlatformWorkspaces(): readonly PlatformWorkspace[] {
  return PLATFORM_WORKSPACES;
}
