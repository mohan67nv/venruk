"use client";

import React, { memo } from "react";

import TrendChartWidget from "@/components/widgets/batch-a/TrendChartWidget";
import DependencyGraphCanvas from "@/components/widgets/batch-bc/DependencyGraphCanvas";
import type { BatchAWidgetProps, TrendSeriesDTO } from "@/lib/dtos/batch-a";
import type { WorkspaceWidgetProps } from "@/lib/types";
import WidgetFrame from "@/vds/primitives/WidgetFrame";
import EmptyState from "@/vds/primitives/EmptyState";
import ProgressRing from "@/vds/primitives/ProgressRing";
import GradeMark from "@/vds/primitives/GradeMark";
import Sparkline from "@/vds/primitives/Sparkline";
import Link from "next/link";

import { PanelList, StatGrid, displayTitle } from "../batch-a/shared";

type Props<T> = WorkspaceWidgetProps<T>;

function FleetHealthWidget({ dto }: Props<Record<string, unknown>>) {
  const repos = Number(dto.repository_count ?? 0);
  const avg = Number(dto.average_score ?? 0);
  const critical = Number(dto.critical_findings ?? dto.critical_count ?? 0);
  const deploy = Number(dto.deploy_frequency ?? dto.deploys_per_day ?? 0);
  const grade = String(dto.fleet_grade ?? dto.grade ?? (avg >= 80 ? "A" : avg >= 60 ? "B" : avg >= 40 ? "C" : "D"));
  return (
    <WidgetFrame title="Fleet health" className="org-fleet-stats mock-fidelity-enter">
      <div className="org-kpi-row">
        <div className="org-kpi glass-panel">
          <span className="org-kpi__label">Total repos</span>
          <strong>{repos}</strong>
          <span className="text-muted text-sm">All systems</span>
        </div>
        <div className="org-kpi glass-panel">
          <span className="org-kpi__label">Avg health</span>
          <div className="org-kpi__ring">
            <ProgressRing value={avg} size={72} stroke={8} tone={avg >= 70 ? "success" : "warning"} label={Math.round(avg)} />
            <div>
              <strong>{Math.round(avg)}/100</strong>
              <span className="text-sm" style={{ color: "var(--success, #30d158)" }}>↑ vs 30 days</span>
            </div>
          </div>
        </div>
        <div className="org-kpi glass-panel">
          <span className="org-kpi__label">Critical findings</span>
          <div className="org-kpi__ring">
            <ProgressRing value={Math.min(100, critical)} size={72} stroke={8} tone="danger" label={critical} />
            <div>
              <strong>{critical}</strong>
              <span className="text-sm" style={{ color: "var(--danger, #ff453a)" }}>Needs attention</span>
            </div>
          </div>
        </div>
        <div className="org-kpi glass-panel">
          <span className="org-kpi__label">Deploy frequency</span>
          <strong>{deploy ? `${deploy}/day` : "—"}</strong>
          <span className="org-kpi__bars" aria-hidden="true">
            <i /><i /><i /><i /><i />
          </span>
        </div>
        <div className="org-kpi glass-panel">
          <span className="org-kpi__label">Fleet score</span>
          <div className="org-kpi__ring">
            <GradeMark grade={grade} size={56} />
            <div>
              <strong>{Math.round(avg)}/100</strong>
              <span className="text-muted text-sm">Portfolio grade</span>
            </div>
          </div>
        </div>
      </div>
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
  const mapItems = items.length ? items : Array.isArray(dto.repos) ? dto.repos : [];
  return (
    <WidgetFrame title="Portfolio map" subtitle={`${mapItems.length} repos`} className="org-portfolio mock-fidelity-enter">
      {mapItems.length === 0 ? (
        <EmptyState title="No repositories in your fleet yet." description="Add a repository to start portfolio intelligence." />
      ) : (
        <>
          <div className="org-portfolio__grid">
            {mapItems.slice(0, 11).map((item: Record<string, unknown>, index: number) => {
              const score = Number(item.score ?? item.health_score ?? 0);
              const grade = String(item.grade ?? (score >= 80 ? "A" : score >= 60 ? "B" : score >= 40 ? "C" : "D"));
              const repo = String(item.repo_id ?? item.name ?? `repo-${index}`);
              const findings = Number(item.findings_count ?? item.findings ?? 0);
              return (
                <Link
                  key={repo}
                  href={`/organization/projects?repo_id=${encodeURIComponent(repo)}`}
                  className="org-portfolio__tile glass-panel"
                >
                  <GradeMark grade={grade} size={36} />
                  <div className="org-portfolio__tile-body">
                    <strong className="vds-truncate-path">{displayTitle(repo, 48)}</strong>
                    <div className="org-portfolio__chips">
                      <span>♥ {Math.round(score)}</span>
                      <span>○ {findings}</span>
                    </div>
                  </div>
                </Link>
              );
            })}
            <Link href="/organization/projects" className="org-portfolio__tile org-portfolio__tile--add">
              + Add repository
            </Link>
          </div>
          <div className="org-portfolio__legend text-sm text-muted">
            <span>A 80–100</span>
            <span>B 60–79</span>
            <span>C 40–59</span>
            <span>D 0–39</span>
          </div>
          <aside className="org-attention">
            <h4>Repos needing attention</h4>
            <ol>
              {mapItems
                .slice()
                .sort((a: Record<string, unknown>, b: Record<string, unknown>) => Number(a.score ?? 0) - Number(b.score ?? 0))
                .slice(0, 6)
                .map((item: Record<string, unknown>, index: number) => {
                  const score = Number(item.score ?? 0);
                  const grade = String(item.grade ?? "C");
                  const repo = String(item.repo_id ?? item.name ?? index);
                  const series = [score + 8, score + 3, score + 5, score - 2, score];
                  return (
                    <li key={repo}>
                      <span className="org-attention__rank">#{index + 1}</span>
                      <GradeMark grade={grade} size={28} />
                      <span className="vds-truncate-path">{displayTitle(repo, 40)}</span>
                      <strong>{Math.round(score)}/100</strong>
                      <Sparkline values={series} tone={score < 60 ? "down" : "up"} />
                    </li>
                  );
                })}
            </ol>
            <Link href="/organization/projects" className="mission-control-card__footer">
              View all repositories →
            </Link>
          </aside>
        </>
      )}
    </WidgetFrame>
  );
}

function PortfolioTrendWidget({ dto }: BatchAWidgetProps<TrendSeriesDTO>) {
  return <TrendChartWidget dto={dto} profile="developer" density="standard" />;
}

function BenchmarkAgainstFleetWidget({ dto }: Props<Record<string, unknown>>) {
  const fleet = Number(dto.fleet_average ?? dto.repo_score ?? 0);
  const top = Number(dto.top_quartile ?? Math.min(100, fleet + 12));
  const industry = Number(dto.industry_benchmark ?? Math.max(0, fleet - 2));
  const median = Number(dto.median_fleet ?? Math.max(0, fleet - 8));
  const bottom = Number(dto.bottom_quartile ?? Math.max(0, fleet - 28));
  const percentile = Number(dto.percentile ?? dto.better_than_pct ?? 68);
  return (
    <WidgetFrame title="Benchmark against fleet" className="org-benchmark mock-fidelity-enter">
      <div className="org-benchmark__layout">
        <ProgressRing
          value={fleet}
          size={120}
          stroke={12}
          tone="primary"
          label={Math.round(fleet)}
          sublabel="Your Fleet"
        />
        <div className="org-benchmark__bars">
          {[
            ["Top 25% of fleets", top, "var(--primary-default, #5ac8fa)"],
            ["Industry benchmark", industry, "var(--success, #30d158)"],
            ["Median fleet", median, "color-mix(in srgb, var(--primary-default, #5ac8fa) 55%, transparent)"],
            ["Bottom 25%", bottom, "var(--text-muted, #98989d)"],
          ].map(([label, value, color]) => (
            <div key={String(label)} className="org-benchmark__bar-row">
              <span>{label}</span>
              <span className="org-benchmark__track">
                <i style={{ width: `${Math.min(100, Number(value))}%`, background: String(color) }} />
              </span>
              <strong>{Math.round(Number(value))}</strong>
            </div>
          ))}
          <div className="org-benchmark__callout glass-panel">
            🏆 Your fleet is performing better than {Math.round(percentile)}% of comparable fleets
          </div>
        </div>
      </div>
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
