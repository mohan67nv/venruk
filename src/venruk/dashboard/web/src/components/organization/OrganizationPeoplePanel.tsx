"use client";

import React, { useMemo } from "react";

import {
  teamAvatarStyle,
  useOrganizationPeople,
  type OrganizationTeamRow,
} from "@/lib/hooks/useOrganizationPeople";
import Badge from "@/vds/primitives/Badge";
import EmptyState from "@/vds/primitives/EmptyState";
import ErrorState from "@/vds/primitives/ErrorState";
import Skeleton from "@/vds/primitives/Skeleton";
import Table, { type TableColumn } from "@/vds/primitives/Table";
import SeverityBadge from "@/vds/components/SeverityBadge";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function teamInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) {
    return "?";
  }
  if (parts.length === 1) {
    return parts[0].slice(0, 2).toUpperCase();
  }
  return `${parts[0][0] ?? ""}${parts[1][0] ?? ""}`.toUpperCase();
}

function trendBadge(trend: string): React.ReactNode {
  if (trend === "improving" || trend === "reducing") {
    return <Badge tone="primary">{trend}</Badge>;
  }
  if (trend === "degrading" || trend === "growing") {
    return <Badge tone="danger">{trend}</Badge>;
  }
  return <Badge tone="neutral">{trend}</Badge>;
}

/** M011 — People & teams. BFF: /v1/api/organization/{teams,health,ownership,anomalies}. */
export default function OrganizationPeoplePanel() {
  const { teams, health, ownership, anomalies, isLoading, isError, error, refetch } =
    useOrganizationPeople();

  const columns: TableColumn<OrganizationTeamRow>[] = useMemo(
    () => [
      {
        key: "team",
        header: "Team",
        render: (row) => (
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.5rem" }}>
            <span style={teamAvatarStyle(row.team_id)} aria-hidden="true">
              {teamInitials(row.team_name)}
            </span>
            <span style={{ fontWeight: 600 }}>{row.team_name}</span>
          </span>
        ),
      },
      {
        key: "repos",
        header: "Repos",
        render: (row) => row.repos.length,
      },
      {
        key: "health",
        header: "Health",
        render: (row) => Math.round(row.health_score),
      },
      {
        key: "health_trend",
        header: "Health trend",
        render: (row) => trendBadge(row.health_trend),
      },
      {
        key: "risk_trend",
        header: "Risk trend",
        render: (row) => trendBadge(row.risk_trend),
      },
      {
        key: "mttf",
        header: "MTTF (h)",
        render: (row) => row.mean_time_to_fix_hours.toFixed(1),
      },
      {
        key: "fix_rate",
        header: "Fix rate",
        render: (row) => `${Math.round(row.recommendation_acceptance_rate * 100)}%`,
      },
    ],
    [],
  );

  if (isLoading) {
    return (
      <div style={{ display: "grid", gap: "var(--space-2)" }}>
        <Skeleton lines={2} />
        <Skeleton lines={8} />
      </div>
    );
  }

  if (isError) {
    return (
      <ErrorState
        title="People & teams unavailable"
        message={error instanceof Error ? error.message : "Failed to load organization teams"}
        onRetry={() => void refetch()}
      />
    );
  }

  const queueDepth = health?.open_anomalies ?? anomalies.length;
  const busFactor = health?.degrading_teams ?? 0;
  const capacityPct = health ? Math.round((health.fleet_fix_rate || 0) * 100) : 0;

  return (
    <div style={{ display: "grid", gap: "var(--space-3)" }}>
      <div
        className="glass-panel"
        style={{
          padding: "var(--space-2) var(--space-3)",
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))",
          gap: "1rem",
        }}
      >
        <div>
          <div className="text-xs text-muted">Teams</div>
          <strong>{health?.total_teams ?? teams.length}</strong>
        </div>
        <div>
          <div className="text-xs text-muted">Healthy</div>
          <strong>{health?.healthy_teams ?? 0}</strong>
        </div>
        <div>
          <div className="text-xs text-muted">Bus factor risk</div>
          <strong>{busFactor}</strong>
        </div>
        <div>
          <div className="text-xs text-muted">Queue depth</div>
          <strong>{queueDepth}</strong>
        </div>
        <div>
          <div className="text-xs text-muted">Capacity</div>
          <strong>{capacityPct}%</strong>
        </div>
        <div>
          <div className="text-xs text-muted">Fleet MTTF</div>
          <strong>{health?.fleet_mean_time_to_fix_hours?.toFixed(1) ?? "—"}h</strong>
        </div>
      </div>

      <div
        style={{
          display: "grid",
          gap: "var(--space-3)",
          gridTemplateColumns: "minmax(0, 1.4fr) minmax(260px, 0.8fr)",
        }}
      >
        <div style={{ minWidth: 0 }}>
          {teams.length === 0 ? (
            <EmptyState
              title="No teams yet"
              description="Fleet materialization will populate team health once repos are connected."
            />
          ) : (
            <Table caption="Team health" columns={columns} rows={teams} getRowKey={(row) => row.team_id} />
          )}
        </div>

        <div style={{ display: "grid", gap: "var(--space-2)", alignContent: "start" }}>
          <WidgetFrame
            title="Ownership map"
            subtitle={`${ownership.filter((item) => item.finding_count > 0).length} hotspots`}
          >
            {ownership.length === 0 ? (
              <EmptyState title="No ownership data" description="Run fleet scans to map repo ownership." />
            ) : (
              <ul style={{ listStyle: "none", margin: 0, padding: 0, display: "grid", gap: "0.65rem" }}>
                {ownership.map((item) => (
                  <li key={`${item.team}-${item.path}`}>
                    <div className="text-sm font-semibold">{item.team}</div>
                    <div className="text-xs text-muted vds-truncate-path">{item.path}</div>
                    {item.finding_count > 0 ? (
                      <SeverityBadge severity="high" label={`${item.finding_count} critical`} />
                    ) : (
                      <Badge tone="neutral">Clear</Badge>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </WidgetFrame>

          {anomalies.length > 0 ? (
            <WidgetFrame title="Early warnings" subtitle={`${anomalies.length} signals`}>
              <ul style={{ listStyle: "none", margin: 0, padding: 0, display: "grid", gap: "0.65rem" }}>
                {anomalies.map((row) => (
                  <li key={row.anomaly_id}>
                    <SeverityBadge severity={row.severity} label={row.signal} />
                    <div className="text-xs text-muted" style={{ marginTop: "0.35rem" }}>
                      {row.description}
                    </div>
                  </li>
                ))}
              </ul>
            </WidgetFrame>
          ) : null}
        </div>
      </div>
    </div>
  );
}
