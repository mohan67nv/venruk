/** M015 / M016 — static-export-safe project URLs (?repo_id=; slug is display-only). */

export type OrganizationProjectTab = "overview" | "scans" | "settings";

export function organizationProjectListHref(): string {
  return "/organization/projects";
}

export function organizationProjectOverviewHref(repoId: string): string {
  return `/organization/projects?repo_id=${encodeURIComponent(repoId)}`;
}

export function organizationProjectScansHref(repoId: string): string {
  return `/organization/projects/scans?repo_id=${encodeURIComponent(repoId)}`;
}

export function organizationProjectSettingsHref(repoId: string): string {
  return `/settings?repo_id=${encodeURIComponent(repoId)}`;
}

export function urlWithRepoScope(
  url: string,
  repoId: string,
  projectRoot?: string | null,
): string {
  const params = new URLSearchParams();
  params.set("repo_id", repoId);
  if (projectRoot) {
    params.set("project_root", projectRoot);
  }
  const joiner = url.includes("?") ? "&" : "?";
  return `${url}${joiner}${params.toString()}`;
}

export function isOrganizationProjectScansPath(pathname: string): boolean {
  return pathname.replace(/\/$/, "").endsWith("/organization/projects/scans");
}
