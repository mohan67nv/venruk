"use client";

import React, { memo } from "react";

import TrendChartWidget from "@/components/widgets/batch-a/TrendChartWidget";
import DependencyGraphCanvas from "@/components/widgets/batch-bc/DependencyGraphCanvas";
import type { BatchAWidgetProps, TrendSeriesDTO } from "@/lib/dtos/batch-a";
import type { WorkspaceWidgetProps } from "@/lib/types";
import WidgetFrame from "@/vds/primitives/WidgetFrame";
import EmptyState from "@/vds/primitives/EmptyState";

import { PanelList, StatGrid, displayTitle } from "../batch-a/shared";

type Props<T> = WorkspaceWidgetProps<T>;

function FleetHealthWidget({ dto }: Props<Record<string, unknown>>) {
  return (
    <WidgetFrame title="Fleet Health">
      <StatGrid
        items={[
          { label: "Repositories", value: Number(dto.repository_count ?? 0) },
          { label: "Active", value: Number(dto.active_repositories ?? 0) },
          { label: "Stale", value: Number(dto.stale_repositories ?? 0) },
          { label: "Avg score", value: Number(dto.average_score ?? 0).toFixed(1) },
        ]}
      />
    </WidgetFrame>
  );
}

function PipelineHealthWidget({ dto }: Props<Record<string, unknown>>) {
  return (
    <WidgetFrame title="Pipeline Health">
      <StatGrid
        items={[
          { label: "Specialist runs", value: Number(dto.specialist_runs ?? 0) },
          { label: "Policy evaluations", value: Number(dto.policy_evaluations ?? 0) },
          { label: "Success rate", value: `${Number(dto.success_rate_pct ?? 0)}%` },
        ]}
      />
    </WidgetFrame>
  );
}

function DeploymentHealthWidget({ dto }: Props<Record<string, unknown>>) {
  return (
    <WidgetFrame title="Deployment Health" subtitle={String(dto.status ?? "")}>
      <StatGrid
        items={[
          { label: "Blocked", value: Number(dto.blocked_deployments ?? 0) },
          { label: "Approval pending", value: Number(dto.approval_pending ?? 0) },
        ]}
      />
    </WidgetFrame>
  );
}

function RepositoryRankingWidget({ dto }: Props<Record<string, unknown>>) {
  const items = Array.isArray(dto.items) ? dto.items : [];
  return (
    <WidgetFrame title="Repository Ranking" subtitle={`${items.length} repos`}>
      <PanelList
        items={items}
        emptyTitle="No fleet ranking data"
        renderItem={(item) => (
          <div style={{ display: "flex", justifyContent: "space-between", gap: "0.75rem" }}>
            <span className="text-sm vds-truncate-path">{displayTitle(item.repo_id, 80)}</span>
            <span className="text-sm font-semibold">
              {String(item.grade)} · {Number(item.score ?? 0).toFixed(0)}
            </span>
          </div>
        )}
      />
    </WidgetFrame>
  );
}

function PortfolioTrendWidget({ dto }: BatchAWidgetProps<TrendSeriesDTO>) {
  return <TrendChartWidget dto={dto} profile="developer" density="standard" />;
}

function BenchmarkAgainstFleetWidget({ dto }: Props<Record<string, unknown>>) {
  const delta = Number(dto.delta ?? 0);
  return (
    <WidgetFrame title="Benchmark vs Fleet" subtitle={`Grade ${String(dto.grade ?? "—")}`}>
      <StatGrid
        items={[
          { label: "Repo score", value: Number(dto.repo_score ?? 0).toFixed(1) },
          { label: "Fleet average", value: Number(dto.fleet_average ?? 0).toFixed(1) },
          { label: "Delta", value: delta >= 0 ? `+${delta}` : String(delta) },
        ]}
      />
    </WidgetFrame>
  );
}

function OutcomePeerBenchmarkWidget({ dto }: Props<Record<string, unknown>>) {
  const available = Boolean(dto.available);
  const headline = String(dto.headline ?? "");
  return (
    <WidgetFrame title="Peer Outcome Benchmark" subtitle={available ? headline : "Opt in to unlock cohort insights"}>
      <StatGrid
        items={[
          { label: "Your score", value: Number(dto.your_value ?? 0).toFixed(1) },
          { label: "Peer improvement", value: `${Number(dto.improvement_pct ?? 0).toFixed(1)}%` },
          { label: "Peer repos", value: String(dto.peer_count ?? 0) },
        ]}
      />
    </WidgetFrame>
  );
}

function LanguageDistributionWidget({ dto }: Props<Record<string, unknown>>) {
  const items = Array.isArray(dto.items) ? dto.items : [];
  return (
    <WidgetFrame title="Language Distribution">
      <PanelList
        items={items}
        emptyTitle="No language breakdown"
        renderItem={(item) => (
          <div style={{ display: "flex", justifyContent: "space-between" }}>
            <span className="text-sm">{String(item.language)}</span>
            <span className="text-sm font-semibold">{String(item.share_pct)}</span>
          </div>
        )}
      />
    </WidgetFrame>
  );
}

function DependencyGraphWidget({ dto }: Props<Record<string, unknown>>) {
  const nodes = Array.isArray(dto.nodes) ? dto.nodes : [];
  const lenses = Array.isArray(dto.lenses) ? dto.lenses : [];
  const subtitle =
    lenses.length > 0
      ? `${lenses.length} lenses · ${nodes.length} nodes`
      : `${nodes.length} nodes`;
  return (
    <WidgetFrame title="Dependency Graph" subtitle={subtitle}>
      {nodes.length || lenses.length ? (
        <DependencyGraphCanvas dto={dto} />
      ) : (
        <EmptyState title="No dependency graph" description="Run a workspace scan first." />
      )}
    </WidgetFrame>
  );
}

function OwnershipWidget({ dto }: Props<Record<string, unknown>>) {
  const items = Array.isArray(dto.items) ? dto.items : [];
  return (
    <WidgetFrame title="Ownership" subtitle={`${Number(dto.unowned_hotspots ?? 0)} hotspots`}>
      <PanelList
        items={items}
        emptyTitle="No ownership mapping"
        renderItem={(item) => (
          <div>
            <div className="text-sm font-semibold">{String(item.team)}</div>
            <div className="text-xs text-muted vds-truncate-path">{String(item.path)}</div>
          </div>
        )}
      />
    </WidgetFrame>
  );
}

function StatusGateWidget({ dto }: Props<Record<string, unknown>>) {
  return (
    <WidgetFrame title="Release Gates" subtitle={dto.ready ? "Ready" : "Blocked"}>
      <StatGrid
        items={[
          { label: "Status", value: String(dto.status ?? "—") },
          { label: "Blocked", value: Number(dto.blocked ?? 0) },
          { label: "Approval required", value: Number(dto.approval_required ?? 0) },
        ]}
      />
    </WidgetFrame>
  );
}

function MilestoneProgressWidget({ dto }: Props<Record<string, unknown>>) {
  return (
    <WidgetFrame title="Milestone Progress" subtitle={String(dto.projected_status ?? "")}>
      <StatGrid
        items={[
          { label: "Completion", value: `${Number(dto.completion_pct ?? 0)}%` },
          { label: "Blocked items", value: Number(dto.blocked_items ?? 0) },
        ]}
      />
    </WidgetFrame>
  );
}

function RecommendationCardWidget({ dto }: Props<Record<string, unknown>>) {
  const item = (dto.item ?? {}) as Record<string, unknown>;
  return (
    <WidgetFrame title="Top Recommendation">
      <div className="text-sm font-semibold">{displayTitle(item.title)}</div>
      <div className="text-xs text-muted" style={{ marginTop: "0.5rem" }}>
        Priority {String(item.priority ?? "—")} · {String(item.severity ?? "medium")}
      </div>
    </WidgetFrame>
  );
}

function PolicyViolationWidget({ dto }: Props<Record<string, unknown>>) {
  return (
    <WidgetFrame title="Policy Violations">
      <StatGrid
        items={[
          { label: "Results", value: Number(dto.count ?? 0) },
          { label: "Blocked", value: Number(dto.blocked ?? 0) },
        ]}
      />
    </WidgetFrame>
  );
}

function LicenseComplianceWidget({ dto }: Props<Record<string, unknown>>) {
  return (
    <WidgetFrame title="License Compliance">
      <StatGrid
        items={[
          { label: "Dependency findings", value: Number(dto.dependency_findings ?? 0) },
          { label: "Blocked policies", value: Number(dto.blocked ?? 0) },
        ]}
      />
    </WidgetFrame>
  );
}

function AuditTrailWidget({ dto }: Props<Record<string, unknown>>) {
  return (
    <WidgetFrame title="Audit Trail">
      <StatGrid
        items={[
          { label: "Policy results", value: Number(dto.policy_results ?? 0) },
          { label: "Approval required", value: Number(dto.approval_required ?? 0) },
        ]}
      />
    </WidgetFrame>
  );
}

function EvidenceTrailWidget({ dto }: Props<Record<string, unknown>>) {
  return (
    <WidgetFrame title="Evidence Trail" subtitle={`Scan ${String(dto.scan_id ?? "—")}`}>
      <StatGrid items={[{ label: "Findings traced", value: Number(dto.finding_count ?? 0) }]} columns={1} />
    </WidgetFrame>
  );
}

function TrendSparklineWidget({ dto }: BatchAWidgetProps<TrendSeriesDTO>) {
  return <TrendChartWidget dto={{ ...dto, label: dto.label ?? "Trend sparkline" }} profile="developer" density="summary" />;
}

function VulnerabilityTrendWidget({ dto }: Props<Record<string, unknown>>) {
  const points = Array.isArray(dto.points) ? dto.points : [];
  return (
    <WidgetFrame
      title="Vulnerability Trend"
      subtitle={`${Number(dto.critical ?? 0)} critical · ${Number(dto.high ?? 0)} high`}
    >
      <TrendSparklineWidget
        dto={{ label: "Vulnerabilities", points: points as TrendSeriesDTO["points"] }}
        profile="developer"
        density="standard"
      />
    </WidgetFrame>
  );
}

function ConfidenceWidget({ dto }: Props<Record<string, unknown>>) {
  return (
    <WidgetFrame title="Confidence">
      <StatGrid
        items={[
          { label: "Score", value: Number(dto.score ?? 0).toFixed(2) },
          { label: "Grade", value: String(dto.grade ?? "—") },
        ]}
      />
    </WidgetFrame>
  );
}

export {
  AuditTrailWidget,
  BenchmarkAgainstFleetWidget,
  OutcomePeerBenchmarkWidget,
  ConfidenceWidget,
  DependencyGraphWidget,
  DeploymentHealthWidget,
  EvidenceTrailWidget,
  FleetHealthWidget,
  LanguageDistributionWidget,
  LicenseComplianceWidget,
  MilestoneProgressWidget,
  OwnershipWidget,
  PipelineHealthWidget,
  PolicyViolationWidget,
  PortfolioTrendWidget,
  RecommendationCardWidget,
  RepositoryRankingWidget,
  StatusGateWidget,
  TrendSparklineWidget,
  VulnerabilityTrendWidget,
};

export default memo(FleetHealthWidget);
