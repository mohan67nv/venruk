"use client";

import { usePathname, useSearchParams } from "next/navigation";
import React from "react";

import DashboardShell from "@/components/DashboardShell";
import OrganizationPeoplePanel from "@/components/organization/OrganizationPeoplePanel";
import OrganizationReportsPanel from "@/components/organization/OrganizationReportsPanel";
import OrganizationProjectOverviewPanel from "@/components/organization/OrganizationProjectOverviewPanel";
import OrganizationProjectScansPanel from "@/components/organization/OrganizationProjectScansPanel";
import OrganizationProjectsPanel from "@/components/organization/OrganizationProjectsPanel";
import { isOrganizationProjectScansPath } from "@/lib/organization-project-routes";
import { isOrganizationSubviewAllowed } from "@/lib/customer-segment";
import { useCustomerSegment } from "@/lib/hooks/useCustomerSegment";
import type { OrganizationSubview } from "@/lib/organization-workspace";
import type { Density, ReportProfile } from "@/lib/types";
import EmptyState from "@/vds/primitives/EmptyState";

interface OrganizationWorkspacePanelProps {
  profile: ReportProfile;
  density: Density;
  subview: OrganizationSubview;
}

const SUBVIEW_HEADERS: Record<
  Exclude<OrganizationSubview, "portfolio">,
  { title: string; description: string }
> = {
  projects: {
    title: "Projects",
    description: "Organization and solo projects across your fleet.",
  },
  people: {
    title: "People & teams",
    description: "Team health, reviewer load, and ownership — aggregate metrics only.",
  },
  reports: {
    title: "Reports",
    description: "Exportable engineering reports and scheduled delivery for stakeholders.",
  },
};

/** Organization portfolio (M010) — BFF: GET /v1/api/workspace/view/fleet */
export default function OrganizationWorkspacePanel({
  profile,
  density,
  subview,
}: OrganizationWorkspacePanelProps) {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const repoId = searchParams.get("repo_id");
  const { segment, policy } = useCustomerSegment();

  if (!policy.showOrganizationInSidebar) {
    return (
      <EmptyState
        title="Organization unavailable"
        description={policy.emptyStateCopy.organizationHidden}
      />
    );
  }

  if (!isOrganizationSubviewAllowed(segment, subview)) {
    return (
      <EmptyState
        title="View not available"
        description={policy.emptyStateCopy.organizationSubviewBlocked}
      />
    );
  }

  const isPortfolio = subview === "portfolio";
  const isProjects = subview === "projects";
  const isPeople = subview === "people";
  const isReports = subview === "reports";
  const isScansRoute = isOrganizationProjectScansPath(pathname);
  const subHeader = !isPortfolio ? SUBVIEW_HEADERS[subview] : null;

  const projectsBody = (() => {
    if (isScansRoute) {
      if (!repoId) {
        return (
          <EmptyState
            title="Select a project"
            description="Open a project from the list to view scan history."
          />
        );
      }
      return (
        <OrganizationProjectScansPanel repoId={repoId} profile={profile} density={density} />
      );
    }
    if (repoId) {
      return (
        <OrganizationProjectOverviewPanel
          repoId={repoId}
          profile={profile}
          density={density}
          activeTab="overview"
        />
      );
    }
    return <OrganizationProjectsPanel />;
  })();

  const showListHeader = isProjects && !repoId && !isScansRoute;

  return (
    <div style={{ display: "grid", gap: "var(--space-3)" }}>
      {showListHeader || !isProjects ? (
        <header>
          <h2 className="text-xl font-bold" style={{ margin: 0 }}>
            Organization
          </h2>
          <p className="text-muted" style={{ marginTop: "var(--space-1)" }}>
            {isPortfolio
              ? "Portfolio overview, fleet health, and repos needing attention."
              : subHeader?.description}
          </p>
        </header>
      ) : null}

      {isPortfolio ? (
        <DashboardShell viewKind="fleet" profile={profile} density={density} />
      ) : isProjects ? (
        projectsBody
      ) : isPeople ? (
        <OrganizationPeoplePanel />
      ) : isReports ? (
        <OrganizationReportsPanel />
      ) : (
        <EmptyState
          title={subHeader?.title ?? "Organization"}
          description={subHeader?.description ?? ""}
        />
      )}
    </div>
  );
}
