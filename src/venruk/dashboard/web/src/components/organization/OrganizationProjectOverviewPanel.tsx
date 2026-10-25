"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import React, { useEffect, useMemo } from "react";

import WidgetRenderer from "@/components/widgets/WidgetRenderer";
import { widgetId } from "@/components/widgets/batch-a/shared";
import { useOrganizationProjectOverview } from "@/lib/hooks/useOrganizationProjectOverview";
import {
  organizationProjectListHref,
  organizationProjectOverviewHref,
  organizationProjectScansHref,
  organizationProjectSettingsHref,
  urlWithRepoScope,
  type OrganizationProjectTab,
} from "@/lib/organization-project-routes";
import type { Density, ReportProfile } from "@/lib/types";
import { useWorkspaceRepo } from "@/lib/workspace-repo-context";
import { v1Headers } from "@/lib/v1-api";
import Badge from "@/vds/primitives/Badge";
import Button from "@/vds/primitives/Button";
import EmptyState from "@/vds/primitives/EmptyState";
import ErrorState from "@/vds/primitives/ErrorState";
import Skeleton from "@/vds/primitives/Skeleton";
import SeverityBadge from "@/vds/components/SeverityBadge";

interface OrganizationProjectOverviewPanelProps {
  repoId: string;
  profile: ReportProfile;
  density: Density;
  activeTab?: OrganizationProjectTab;
}

const TAB_LINKS: Array<{ id: OrganizationProjectTab; label: string; href: (repoId: string) => string }> = [
  { id: "overview", label: "Overview", href: organizationProjectOverviewHref },
  { id: "scans", label: "Scan history", href: organizationProjectScansHref },
  { id: "settings", label: "Settings", href: organizationProjectSettingsHref },
];

/** M015 — Project overview. BFF: engineering view scoped by repo_id + repos list. */
export default function OrganizationProjectOverviewPanel({
  repoId,
  profile,
  density,
  activeTab = "overview",
}: OrganizationProjectOverviewPanelProps) {
  const router = useRouter();
  const { setActiveRepo } = useWorkspaceRepo();
  const { project, view, isLoading, isError, error, refetch, unknownProject } =
    useOrganizationProjectOverview(repoId, density);

  useEffect(() => {
    if (project) {
      setActiveRepo(project);
    }
  }, [project, setActiveRepo]);

  const briefWidget = useMemo(
    () => view?.widgets.find((widget) => widgetId(widget as Record<string, unknown>) === "engineering-brief"),
    [view],
  );

  const supportingWidgets = useMemo(
    () =>
      (view?.widgets ?? []).filter((widget) => {
        const id = widgetId(widget as Record<string, unknown>);
        return id === "risk-delta" || id === "architecture-health" || id === "technical-debt";
      }),
    [view],
  );

  const displayName = project?.display_name || repoId;
  const healthScore = project?.health_score;

  async function handleRunScan() {
    const url = urlWithRepoScope("/api/workspace/scan", repoId, project?.project_root ?? null);
    await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...v1Headers(density) },
      body: JSON.stringify({ scan_mode: "quick" }),
    });
  }

  function handleOpenEngineering() {
    if (project) {
      setActiveRepo(project);
    }
    router.push("/engineering");
  }

  async function handleExport() {
    const url = urlWithRepoScope("/api/workspace/report", repoId, project?.project_root ?? null);
    const res = await fetch(url, {
      headers: { "X-Venruk-Profile": profile, ...v1Headers(density) },
    });
    if (res.ok) {
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `${repoId}-report.json`;
      anchor.click();
      URL.revokeObjectURL(url);
    }
  }

  if (isLoading) {
    return (
      <div style={{ display: "grid", gap: "var(--space-2)" }}>
        <Skeleton lines={2} />
        <Skeleton lines={5} />
      </div>
    );
  }

  if (unknownProject) {
    return (
      <div style={{ display: "grid", gap: "var(--space-2)" }}>
        <EmptyState
          title="Project not found"
          description={`No repository matches "${repoId}".`}
        />
        <Link href={organizationProjectListHref()} className="vds-btn vds-btn--secondary">
          Back to projects
        </Link>
      </div>
    );
  }

  if (isError) {
    return (
      <ErrorState
        title="Project overview unavailable"
        message={error instanceof Error ? error.message : "Failed to load engineering view"}
        onRetry={() => void refetch()}
      />
    );
  }

  return (
    <div style={{ display: "grid", gap: "var(--space-3)" }}>
      <nav aria-label="Breadcrumb" className="text-xs text-muted">
        <ol
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: "0.35rem",
            listStyle: "none",
            margin: 0,
            padding: 0,
          }}
        >
          <li>
            <Link href="/organization">Organization</Link>
          </li>
          <li aria-hidden="true">›</li>
          <li>
            <Link href={organizationProjectListHref()}>Projects</Link>
          </li>
          <li aria-hidden="true">›</li>
          <li>
            <span aria-current="page">{displayName}</span>
          </li>
        </ol>
      </nav>

      <div
        className="glass-panel"
        style={{
          padding: "var(--space-2) var(--space-3)",
          display: "flex",
          flexWrap: "wrap",
          gap: "1rem",
          alignItems: "center",
          justifyContent: "space-between",
        }}
      >
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.75rem", alignItems: "center" }}>
          <strong style={{ fontSize: "1.125rem" }}>{displayName}</strong>
          <Badge tone="neutral">{repoId}</Badge>
          {healthScore != null ? (
            <span>
              Health <strong>{Math.round(healthScore)}</strong>
            </span>
          ) : (
            <SeverityBadge severity="medium" label="No score" />
          )}
          {project?.last_scan_at ? (
            <span className="text-muted">Last scan {project.last_scan_at}</span>
          ) : null}
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
          <Button variant="secondary" size="sm" onClick={() => void handleRunScan()}>
            Run scan
          </Button>
          <Button variant="secondary" size="sm" onClick={handleOpenEngineering}>
            Open engineering
          </Button>
          <Button variant="ghost" size="sm" onClick={() => void handleExport()}>
            Export
          </Button>
          <Button variant="ghost" size="sm" onClick={() => router.push("/knowledge")}>
            Passport
          </Button>
        </div>
      </div>

      <nav
        aria-label="Project sections"
        style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem", borderBottom: "1px solid var(--border-default)" }}
      >
        {TAB_LINKS.map((tab) => {
          const isActive = tab.id === activeTab;
          const href = tab.href(repoId);
          return (
            <Link
              key={tab.id}
              href={href}
              className="workspace-topbar-meta-action"
              aria-current={isActive ? "page" : undefined}
              style={{
                fontWeight: isActive ? 600 : 400,
                borderBottom: isActive ? "2px solid var(--primary-default)" : "2px solid transparent",
                borderRadius: 0,
                padding: "0.35rem 0.65rem",
                textDecoration: "none",
                color: "inherit",
              }}
            >
              {tab.label}
            </Link>
          );
        })}
      </nav>

      {activeTab !== "overview" ? null : briefWidget ? (
        <WidgetRenderer widget={briefWidget} profile={profile} density={density} />
      ) : (
        <EmptyState
          title="No engineering brief yet"
          description="Run a scan on this project to populate the overview."
        />
      )}

      {activeTab === "overview" && supportingWidgets.length > 0 ? (
        <div
          className="dashboard-widget-grid"
          style={{ display: "grid", gap: "var(--space-2)", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))" }}
        >
          {supportingWidgets.map((widget) => (
            <WidgetRenderer
              key={widgetId(widget as Record<string, unknown>)}
              widget={widget}
              profile={profile}
              density={density}
            />
          ))}
        </div>
      ) : null}
    </div>
  );
}
