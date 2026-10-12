"use client";

import React from "react";

import DashboardShell from "@/components/DashboardShell";
import OrganizationProjectsPanel from "@/components/organization/OrganizationProjectsPanel";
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
    description: "Reviewer load, ownership, and team health — Wave 1 K-04 (M011).",
  },
  reports: {
    title: "Reports",
    description: "Exportable engineering reports for stakeholders — Wave 1 K-05 (M013).",
  },
};

/** Organization portfolio (M010) — BFF: GET /v1/api/workspace/view/fleet */
export default function OrganizationWorkspacePanel({
  profile,
  density,
  subview,
}: OrganizationWorkspacePanelProps) {
  const isPortfolio = subview === "portfolio";
  const isProjects = subview === "projects";
  const subHeader = !isPortfolio ? SUBVIEW_HEADERS[subview] : null;

  return (
    <div style={{ display: "grid", gap: "var(--space-3)" }}>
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

      {isPortfolio ? (
        <DashboardShell viewKind="fleet" profile={profile} density={density} />
      ) : isProjects ? (
        <OrganizationProjectsPanel />
      ) : (
        <EmptyState
          title={subHeader?.title ?? "Organization"}
          description={subHeader?.description ?? ""}
        />
      )}
    </div>
  );
}
