"use client";

import Link from "next/link";
import React, { useMemo, useState } from "react";

import {
  organizationProjectOverviewHref,
} from "@/lib/organization-project-routes";
import { useOrganizationProjects, type OrganizationProjectRow } from "@/lib/hooks/useOrganizationProjects";
import Badge from "@/vds/primitives/Badge";
import EmptyState from "@/vds/primitives/EmptyState";
import ErrorState from "@/vds/primitives/ErrorState";
import Skeleton from "@/vds/primitives/Skeleton";
import Table, { type TableColumn } from "@/vds/primitives/Table";

type ProjectTab = "all" | "organization" | "solo" | "archived";

const TABS: Array<{ id: ProjectTab; label: string }> = [
  { id: "all", label: "All" },
  { id: "organization", label: "Organization" },
  { id: "solo", label: "Solo" },
  { id: "archived", label: "Archived" },
];

function filterByTab(rows: OrganizationProjectRow[], tab: ProjectTab): OrganizationProjectRow[] {
  if (tab === "all") {
    return rows;
  }
  if (tab === "archived") {
    return rows.filter((row) => row.archived);
  }
  return rows.filter((row) => row.segment === tab);
}

function projectHref(repoId: string): string {
  return organizationProjectOverviewHref(repoId);
}

/** M014 — Organization projects list. BFF: GET /api/workspace/repos (+ fleet/portfolio summary). */
export default function OrganizationProjectsPanel() {
  const [activeTab, setActiveTab] = useState<ProjectTab>("all");
  const { projects, orgCount, soloCount, summary, isLoading, isError, error, refetch } =
    useOrganizationProjects();

  const filtered = useMemo(() => filterByTab(projects, activeTab), [activeTab, projects]);

  const columns: TableColumn<OrganizationProjectRow>[] = useMemo(
    () => [
      {
        key: "name",
        header: "Project",
        render: (row) => (
          <Link href={projectHref(row.repo_id)} style={{ fontWeight: 600 }}>
            {row.display_name || row.repo_id}
          </Link>
        ),
      },
      {
        key: "segment",
        header: "Segment",
        render: (row) => (
          <Badge tone={row.segment === "solo" ? "primary" : "neutral"}>
            {row.segment === "solo" ? "SOLO" : "ORG"}
          </Badge>
        ),
      },
      {
        key: "health",
        header: "Health",
        render: (row) =>
          row.health_score != null ? `${Math.round(row.health_score)}` : "—",
      },
      {
        key: "last_scan",
        header: "Last scan",
        render: (row) => row.last_scan_at ?? "—",
      },
      {
        key: "source",
        header: "Source",
        render: (row) => row.source ?? "—",
      },
    ],
    [],
  );

  if (isLoading) {
    return (
      <div style={{ display: "grid", gap: "var(--space-2)" }}>
        <Skeleton lines={2} />
        <Skeleton lines={6} />
      </div>
    );
  }

  if (isError) {
    return (
      <ErrorState
        title="Projects unavailable"
        message={error instanceof Error ? error.message : "Failed to load /api/workspace/repos"}
        onRetry={() => void refetch()}
      />
    );
  }

  const heroOrg = summary?.repo_count ?? orgCount;
  const heroSolo = soloCount;

  return (
    <div style={{ display: "grid", gap: "var(--space-3)" }}>
      <div
        className="glass-panel"
        style={{
          padding: "var(--space-2) var(--space-3)",
          display: "flex",
          flexWrap: "wrap",
          gap: "1rem",
          alignItems: "center",
        }}
      >
        <strong>{heroOrg}</strong>
        <span className="text-muted">org</span>
        <span aria-hidden="true">·</span>
        <strong>{heroSolo}</strong>
        <span className="text-muted">solo</span>
        {summary ? (
          <>
            <span aria-hidden="true">·</span>
            <span className="text-muted">
              Fleet health {Math.round(summary.health_score)} · {summary.critical_count} critical
            </span>
          </>
        ) : null}
      </div>

      <nav
        aria-label="Project filters"
        style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem" }}
      >
        {TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            className="workspace-topbar-meta-action"
            aria-current={activeTab === tab.id ? "true" : undefined}
            onClick={() => setActiveTab(tab.id)}
            style={{
              fontWeight: activeTab === tab.id ? 600 : 400,
              borderBottom:
                activeTab === tab.id ? "2px solid var(--primary-default)" : "2px solid transparent",
              borderRadius: 0,
              padding: "0.25rem 0.5rem",
            }}
          >
            {tab.label}
          </button>
        ))}
      </nav>

      {filtered.length === 0 ? (
        <EmptyState
          title="No projects in this view"
          description={
            activeTab === "archived"
              ? "No repositories with scans older than 30 days."
              : "Connect a repository or run venruk fleet init to populate the project list."
          }
        />
      ) : (
        <Table
          caption="Organization projects"
          columns={columns}
          rows={filtered}
          getRowKey={(row) => row.repo_id}
        />
      )}
    </div>
  );
}
