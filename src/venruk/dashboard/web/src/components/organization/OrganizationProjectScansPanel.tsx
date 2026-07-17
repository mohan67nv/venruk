"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import React, { useEffect, useMemo, useState } from "react";

import {
  organizationProjectListHref,
  organizationProjectOverviewHref,
  organizationProjectScansHref,
  organizationProjectSettingsHref,
  urlWithRepoScope,
  type OrganizationProjectTab,
} from "@/lib/organization-project-routes";
import {
  formatScanWhen,
  scanTimestamp,
  useOrganizationProjectScans,
  type ProjectScanRow,
} from "@/lib/hooks/useOrganizationProjectScans";
import type { Density, ReportProfile } from "@/lib/types";
import { useWorkspaceRepo } from "@/lib/workspace-repo-context";
import { v1Headers } from "@/lib/v1-api";
import Badge from "@/vds/primitives/Badge";
import Button from "@/vds/primitives/Button";
import EmptyState from "@/vds/primitives/EmptyState";
import ErrorState from "@/vds/primitives/ErrorState";
import Input from "@/vds/primitives/Input";
import Skeleton from "@/vds/primitives/Skeleton";
import Table, { type TableColumn } from "@/vds/primitives/Table";
import SeverityBadge from "@/vds/components/SeverityBadge";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

const TAB_LINKS: Array<{ id: OrganizationProjectTab; label: string; href: (repoId: string) => string }> = [
  { id: "overview", label: "Overview", href: organizationProjectOverviewHref },
  { id: "scans", label: "Scan history", href: organizationProjectScansHref },
  { id: "settings", label: "Settings", href: organizationProjectSettingsHref },
];

const STATUS_FILTERS = ["", "completed", "running", "failed", "pending", "cancelled"] as const;

function statusBadge(status: string | undefined): React.ReactNode {
  const normalized = (status ?? "unknown").toLowerCase();
  if (normalized === "completed") {
    return <Badge tone="primary">completed</Badge>;
  }
  if (normalized === "running" || normalized === "pending") {
    return <Badge tone="neutral">{normalized}</Badge>;
  }
  if (normalized === "failed" || normalized === "cancelled") {
    return <Badge tone="danger">{normalized}</Badge>;
  }
  return <Badge tone="neutral">{normalized}</Badge>;
}

function deltaLabel(value: number): string {
  if (value > 0) {
    return `+${value}`;
  }
  return String(value);
}

/** M016 — Scan history. BFF: /v1/api/workspace/scans + /v1/api/workspace/scans/compare */
export default function OrganizationProjectScansPanel({
  repoId,
  profile,
  density,
}: {
  repoId: string;
  profile: ReportProfile;
  density: Density;
}) {
  const router = useRouter();
  const { setActiveRepo } = useWorkspaceRepo();
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [compareA, setCompareA] = useState<string | null>(null);
  const [compareB, setCompareB] = useState<string | null>(null);
  const [search, setSearch] = useState("");

  const { project, scans, compare, isLoading, isCompareLoading, isError, error, refetch, unknownProject } =
    useOrganizationProjectScans(repoId, {
      statusFilter,
      compareA,
      compareB,
    });

  useEffect(() => {
    if (project) {
      setActiveRepo(project);
    }
  }, [project, setActiveRepo]);

  const displayName = project?.display_name || repoId;

  const filteredScans = useMemo(() => {
    const needle = search.trim().toLowerCase();
    if (!needle) {
      return scans;
    }
    return scans.filter((row) => {
      const haystack = [
        row.scan_id,
        row.scan_mode,
        row.grade,
        row.git_commit,
        row.git_branch,
        row.status,
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      return haystack.includes(needle);
    });
  }, [scans, search]);

  const latestScan = filteredScans[0];

  useEffect(() => {
    if (!compareA && filteredScans[0]?.scan_id) {
      setCompareA(filteredScans[0].scan_id);
    }
    if (!compareB && filteredScans[1]?.scan_id) {
      setCompareB(filteredScans[1].scan_id);
    }
  }, [compareA, compareB, filteredScans]);

  const columns: TableColumn<ProjectScanRow>[] = useMemo(
    () => [
      {
        key: "when",
        header: "When",
        render: (row) => formatScanWhen(scanTimestamp(row)),
      },
      {
        key: "grade",
        header: "Grade",
        render: (row) =>
          row.grade ? (
            <Badge tone="primary">{row.grade}</Badge>
          ) : (
            <span className="text-muted">—</span>
          ),
      },
      {
        key: "findings",
        header: "Findings",
        render: (row) => row.findings_count ?? "—",
      },
      {
        key: "critical",
        header: "Critical",
        render: (row) =>
          row.critical_count != null && row.critical_count > 0 ? (
            <SeverityBadge severity="critical" label={String(row.critical_count)} />
          ) : (
            row.critical_count ?? "—"
          ),
      },
      {
        key: "mode",
        header: "Mode",
        render: (row) => row.scan_mode ?? "—",
      },
      {
        key: "status",
        header: "Status",
        render: (row) => statusBadge(row.status),
      },
      {
        key: "actions",
        header: "Compare",
        render: (row) => (
          <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap" }}>
            <Button
              variant={compareA === row.scan_id ? "primary" : "ghost"}
              size="sm"
              onClick={() => setCompareA(row.scan_id)}
            >
              A
            </Button>
            <Button
              variant={compareB === row.scan_id ? "primary" : "ghost"}
              size="sm"
              onClick={() => setCompareB(row.scan_id)}
            >
              B
            </Button>
          </div>
        ),
      },
    ],
    [compareA, compareB],
  );

  async function handleRunScan() {
    const url = urlWithRepoScope("/api/workspace/scan", repoId, project?.project_root ?? null);
    await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...v1Headers(density) },
      body: JSON.stringify({ scan_mode: "quick" }),
    });
    void refetch();
  }

  if (isLoading) {
    return (
      <div style={{ display: "grid", gap: "var(--space-2)" }}>
        <Skeleton lines={2} />
        <Skeleton lines={6} />
      </div>
    );
  }

  if (unknownProject) {
    return (
      <div style={{ display: "grid", gap: "var(--space-2)" }}>
        <EmptyState title="Project not found" description={`No repository matches "${repoId}".`} />
        <Link href={organizationProjectListHref()} className="vds-btn vds-btn--secondary">
          Back to projects
        </Link>
      </div>
    );
  }

  if (isError) {
    return (
      <ErrorState
        title="Scan history unavailable"
        message={error instanceof Error ? error.message : "Failed to load scans"}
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
            <Link href={organizationProjectOverviewHref(repoId)}>{displayName}</Link>
          </li>
          <li aria-hidden="true">›</li>
          <li>
            <span aria-current="page">Scan history</span>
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
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
          <Button variant="secondary" size="sm" onClick={() => void handleRunScan()}>
            Run scan
          </Button>
          <Button variant="ghost" size="sm" onClick={() => router.push(organizationProjectOverviewHref(repoId))}>
            Overview
          </Button>
          <Button variant="ghost" size="sm" onClick={() => router.push("/engineering")}>
            Open engineering
          </Button>
        </div>
      </div>

      <nav
        aria-label="Project sections"
        style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem", borderBottom: "1px solid var(--border-default)" }}
      >
        {TAB_LINKS.map((tab) => {
          const isActive = tab.id === "scans";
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

      {latestScan ? (
        <WidgetFrame
          title="Latest scan"
          subtitle={formatScanWhen(scanTimestamp(latestScan))}
          className="executive-paper-card"
        >
          <div style={{ display: "flex", flexWrap: "wrap", gap: "1.25rem", alignItems: "center" }}>
            {latestScan.grade ? (
              <span style={{ fontSize: "1.125rem" }}>
                <Badge tone="primary">{latestScan.grade}</Badge>
              </span>
            ) : null}
            <div style={{ display: "grid", gap: "0.25rem" }}>
              <span>
                Findings <strong>{latestScan.findings_count ?? "—"}</strong>
              </span>
              <span className="text-muted">
                Critical {latestScan.critical_count ?? 0} · High {latestScan.high_count ?? 0}
              </span>
            </div>
            {statusBadge(latestScan.status)}
            {latestScan.git_commit ? (
              <Badge tone="neutral">{latestScan.git_commit.slice(0, 8)}</Badge>
            ) : null}
          </div>
        </WidgetFrame>
      ) : null}

      <div
        style={{
          display: "grid",
          gap: "var(--space-3)",
          gridTemplateColumns: "minmax(0, 1.5fr) minmax(280px, 1fr)",
        }}
      >
        <WidgetFrame title="Scan timeline" subtitle={`${filteredScans.length} runs`}>
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              gap: "0.75rem",
              marginBottom: "var(--space-2)",
              alignItems: "flex-end",
            }}
          >
            <label className="text-xs text-muted" style={{ flex: "1 1 180px" }}>
              Search
              <Input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Scan id, grade, commit…"
                style={{ marginTop: "0.35rem", width: "100%" }}
              />
            </label>
            <label className="text-xs text-muted">
              Status
              <select
                className="btn btn-secondary"
                style={{ display: "block", marginTop: "0.35rem", minWidth: "140px" }}
                value={statusFilter}
                onChange={(event) => setStatusFilter(event.target.value)}
              >
                {STATUS_FILTERS.map((value) => (
                  <option key={value || "all"} value={value}>
                    {value ? value : "All statuses"}
                  </option>
                ))}
              </select>
            </label>
          </div>

          {filteredScans.length === 0 ? (
            <EmptyState
              title="No scans yet"
              description="Run a scan on this project to populate the timeline."
            />
          ) : (
            <Table<ProjectScanRow>
              columns={columns}
              rows={filteredScans}
              getRowKey={(row) => row.scan_id}
            />
          )}
        </WidgetFrame>

        <WidgetFrame title="Compare scans" subtitle="Pick A and B from the timeline">
          {compareA && compareB && compareA !== compareB ? (
            isCompareLoading ? (
              <Skeleton lines={4} />
            ) : compare ? (
              <div style={{ display: "grid", gap: "0.75rem" }}>
                <div className="text-xs text-muted">
                  {compare.scan_a.scan_id} → {compare.scan_b.scan_id}
                </div>
                <div style={{ display: "grid", gap: "0.35rem" }}>
                  <span>
                    Grade{" "}
                    <strong>
                      {compare.delta.grade_from ?? "—"} → {compare.delta.grade_to ?? "—"}
                    </strong>
                  </span>
                  <span>
                    Findings <strong>{deltaLabel(compare.delta.findings_count)}</strong>
                  </span>
                  <span>
                    Critical <strong>{deltaLabel(compare.delta.critical_count)}</strong>
                  </span>
                  <span>
                    High <strong>{deltaLabel(compare.delta.high_count)}</strong>
                  </span>
                </div>
              </div>
            ) : (
              <EmptyState title="Comparison unavailable" description="Select two completed scans." />
            )
          ) : (
            <EmptyState
              title="Select two scans"
              description="Use the A / B buttons in the timeline to compare grade and finding deltas."
            />
          )}
        </WidgetFrame>
      </div>
    </div>
  );
}
