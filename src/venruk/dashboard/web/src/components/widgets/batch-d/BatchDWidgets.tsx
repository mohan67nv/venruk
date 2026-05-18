"use client";

import React, { memo } from "react";

import TrendChartWidget from "@/components/widgets/batch-a/TrendChartWidget";
import type { BatchAWidgetProps, TrendSeriesDTO } from "@/lib/dtos/batch-a";
import type { WorkspaceWidgetProps } from "@/lib/types";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

import { PanelList, StatGrid, displayTitle } from "../batch-a/shared";

type Props = WorkspaceWidgetProps<Record<string, unknown>>;

function makeMetricWidget(title: string, fields: string[]) {
  function MetricWidget({ dto }: Props) {
    return (
      <WidgetFrame title={title}>
        <StatGrid
          items={fields.map((field) => ({
            label: field.replace(/_/g, " "),
            value: String(dto[field] ?? "—"),
          }))}
        />
      </WidgetFrame>
    );
  }
  return memo(MetricWidget);
}

function CorrelationWidget({ dto }: Props) {
  return (
    <WidgetFrame title="Correlation Summary">
      <StatGrid
        items={[
          { label: "Native findings", value: Number(dto.native_findings ?? 0) },
          { label: "Deduplicated", value: Number(dto.deduplicated ?? 0) },
          { label: "Confidence", value: Number(dto.confidence ?? 0).toFixed(2) },
        ]}
      />
    </WidgetFrame>
  );
}

function RootCauseWidget({ dto }: Props) {
  const items = Array.isArray(dto.items) ? dto.items : [];
  return (
    <WidgetFrame title="Root Cause" subtitle={String(dto.classification ?? "")}>
      <PanelList
        items={items}
        emptyTitle="No root causes inferred"
        renderItem={(item) => (
          <div className="text-sm vds-clamp-title">{displayTitle(item.title)}</div>
        )}
      />
    </WidgetFrame>
  );
}

function BlastRadiusWidget({ dto }: Props) {
  return (
    <WidgetFrame title="Blast Radius">
      <StatGrid
        items={[
          { label: "Affected components", value: Number(dto.affected_components ?? 0) },
          { label: "Critical paths", value: Number(dto.critical_paths ?? 0) },
          { label: "High paths", value: Number(dto.high_paths ?? 0) },
        ]}
      />
    </WidgetFrame>
  );
}

function PredictionWidget({ dto }: Props) {
  const available = Boolean(dto.available);
  return (
    <WidgetFrame title="Prediction" subtitle={available ? "Forecast available" : "Unavailable"}>
      {available ? (
        <>
          <div className="text-sm font-semibold">{String(dto.forecast ?? "")}</div>
          <div className="text-xs text-muted" style={{ marginTop: "0.5rem" }}>
            Horizon {Number(dto.horizon_days ?? 0)} days · confidence {String(dto.confidence ?? "—")}
          </div>
        </>
      ) : (
        <div className="text-sm text-muted">
          Insufficient scan history — run additional scans to enable forecasting.
        </div>
      )}
    </WidgetFrame>
  );
}

function EvidenceWidget({ dto }: Props) {
  const items = Array.isArray(dto.items) ? dto.items : [];
  return (
    <WidgetFrame title="Evidence" subtitle={`${items.length} items`}>
      <PanelList
        items={items}
        emptyTitle="No evidence items"
        renderItem={(item) => (
          <div>
            <div className="text-xs text-muted">{String(item.ref)}</div>
            <div className="text-sm vds-clamp-title">{displayTitle(item.detail, 120)}</div>
          </div>
        )}
      />
    </WidgetFrame>
  );
}

function SimilarIssueWidget({ dto }: Props) {
  const items = Array.isArray(dto.items) ? dto.items : [];
  return (
    <WidgetFrame title="Similar Issues">
      <PanelList
        items={items}
        emptyTitle="No similar issues"
        renderItem={(item) => (
          <div className="text-sm vds-truncate-path">{String(item.path ?? item.title ?? "—")}</div>
        )}
      />
    </WidgetFrame>
  );
}

function ExplainabilityWidget({ dto }: Props) {
  return (
    <WidgetFrame title="Explainability" subtitle={`Source: ${String(dto.source ?? "—")}`}>
      <p className="text-sm">{String(dto.reasoning ?? "")}</p>
      <div className="text-xs text-muted" style={{ marginTop: "0.5rem" }}>
        Confidence: {String(dto.confidence ?? "—")}
      </div>
    </WidgetFrame>
  );
}

function ConfidenceBreakdownWidget({ dto }: Props) {
  return (
    <WidgetFrame title="Confidence Breakdown">
      <StatGrid
        items={[
          { label: "Average", value: Number(dto.average ?? 0).toFixed(2) },
          { label: "High", value: Number(dto.high ?? 0) },
          { label: "Medium", value: Number(dto.medium ?? 0) },
          { label: "Low", value: Number(dto.low ?? 0) },
        ]}
        columns={2}
      />
    </WidgetFrame>
  );
}

function SourceAttributionWidget({ dto }: Props) {
  return (
    <WidgetFrame title="Source Attribution">
      <StatGrid
        items={[
          { label: "Scan", value: String(dto.scan_id ?? "—") },
          { label: "Repository", value: String(dto.repo_id ?? "—") },
          { label: "Findings", value: Number(dto.finding_count ?? 0) },
        ]}
      />
    </WidgetFrame>
  );
}

function RecommendationImpactWidget({ dto }: Props) {
  return (
    <WidgetFrame title="Recommendation Impact">
      <div className="text-sm font-semibold vds-clamp-title">{displayTitle(dto.title)}</div>
      <div className="text-xs text-muted" style={{ marginTop: "0.5rem" }}>
        Effort {String(dto.effort_band ?? "—")} · {String(dto.severity ?? "medium")}
      </div>
    </WidgetFrame>
  );
}

function KPIWidget({ dto }: Props) {
  return (
    <WidgetFrame title="Engineering KPIs">
      <StatGrid
        items={[
          { label: "Grade", value: String(dto.grade ?? "—") },
          { label: "Score", value: Number(dto.score ?? 0).toFixed(1) },
          { label: "Status", value: String(dto.health_status ?? "—") },
        ]}
      />
    </WidgetFrame>
  );
}

function TimelineWidget({ dto }: Props) {
  const events = Array.isArray(dto.events) ? dto.events : [];
  return (
    <WidgetFrame title="Timeline" subtitle={`${Number(dto.count ?? events.length)} events`}>
      <TrendChartWidget
        dto={{ label: "Timeline", points: events as TrendSeriesDTO["points"] }}
        profile="developer"
        density="standard"
      />
    </WidgetFrame>
  );
}

function ReleaseReadinessWidget({ dto }: Props) {
  return (
    <WidgetFrame title="Release Readiness" subtitle={dto.ready ? "Ready" : "Not ready"}>
      <StatGrid
        items={[
          { label: "Blocked", value: Number(dto.blocked ?? 0) },
          { label: "Critical", value: Number(dto.critical ?? 0) },
        ]}
      />
    </WidgetFrame>
  );
}

const TestCoverageWidget = makeMetricWidget("Test Coverage", ["coverage_pct", "grade"]);
const CircularDependencyWidget = makeMetricWidget("Circular Dependencies", ["count"]);
const LayerViolationWidget = makeMetricWidget("Layer Violations", ["count"]);
const DuplicationWidget = makeMetricWidget("Duplication", ["duplicate_blocks"]);
const CodeSmellWidget = makeMetricWidget("Code Smells", ["count"]);
const MaintainabilityWidget = makeMetricWidget("Maintainability", ["score", "grade"]);
const ReliabilityWidget = makeMetricWidget("Reliability", ["score", "status"]);
const BugDensityWidget = makeMetricWidget("Bug Density", ["bugs_per_kloc"]);
const LeadTimeWidget = makeMetricWidget("Lead Time", ["days"]);
const ChangeFailureWidget = makeMetricWidget("Change Failure Rate", ["rate_pct"]);
const MTTRWidget = makeMetricWidget("MTTR", ["hours"]);
const WorkflowEfficiencyWidget = makeMetricWidget("Workflow Efficiency", ["cycle_time_hours"]);
const TeamHealthWidget = makeMetricWidget("Team Health", ["score", "blocked"]);
const ReviewerLoadWidget = makeMetricWidget("Reviewer Load", ["pending_reviews"]);
const BusFactorWidget = makeMetricWidget("Bus Factor", ["concentration_risk"]);
const MutationTestingWidget = makeMetricWidget("Mutation Testing", ["mutation_score"]);

function ComplexityHeatmapWidget({ dto }: Props) {
  const hotspots = Array.isArray(dto.hotspots) ? dto.hotspots : [];
  return (
    <WidgetFrame title="Complexity Heatmap">
      <PanelList
        items={hotspots}
        emptyTitle="No complexity hotspots"
        renderItem={(item) => (
          <div className="text-sm vds-truncate-path">{String(item.path)} · {String(item.finding_count)}</div>
        )}
      />
    </WidgetFrame>
  );
}

function ContributorWidget({ dto }: Props) {
  return (
    <WidgetFrame title="Contributors">
      <div className="text-sm text-muted">Contributor activity — fleet scope required for full breakdown.</div>
    </WidgetFrame>
  );
}

export {
  BlastRadiusWidget,
  BugDensityWidget,
  BusFactorWidget,
  ChangeFailureWidget,
  CircularDependencyWidget,
  CodeSmellWidget,
  ComplexityHeatmapWidget,
  ConfidenceBreakdownWidget,
  ContributorWidget,
  CorrelationWidget,
  DuplicationWidget,
  EvidenceWidget,
  ExplainabilityWidget,
  KPIWidget,
  LayerViolationWidget,
  LeadTimeWidget,
  MTTRWidget,
  MaintainabilityWidget,
  MutationTestingWidget,
  PredictionWidget,
  RecommendationImpactWidget,
  ReleaseReadinessWidget,
  ReliabilityWidget,
  ReviewerLoadWidget,
  RootCauseWidget,
  SimilarIssueWidget,
  SourceAttributionWidget,
  TeamHealthWidget,
  TestCoverageWidget,
  TimelineWidget,
  WorkflowEfficiencyWidget,
};

export default memo(CorrelationWidget);
