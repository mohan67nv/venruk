/** P-05 — organization workspace sub-routes (registry M010–M016). */

export type OrganizationSubview = "portfolio" | "projects" | "people" | "reports";

const SUBVIEW_PREFIX: Record<Exclude<OrganizationSubview, "portfolio">, string> = {
  projects: "/organization/projects",
  people: "/organization/people",
  reports: "/organization/reports",
};

export function organizationSubviewFromPathname(pathname: string): OrganizationSubview {
  const normalized = pathname.replace(/\/$/, "") || "/";
  if (normalized.startsWith(SUBVIEW_PREFIX.projects)) {
    return "projects";
  }
  if (normalized.startsWith(SUBVIEW_PREFIX.people)) {
    return "people";
  }
  if (normalized.startsWith(SUBVIEW_PREFIX.reports)) {
    return "reports";
  }
  return "portfolio";
}

export function organizationSubviewPath(subview: OrganizationSubview): string {
  if (subview === "portfolio") {
    return "/organization";
  }
  return SUBVIEW_PREFIX[subview];
}
