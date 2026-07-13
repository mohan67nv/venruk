"use client";

import React, { memo, Suspense, useEffect, useState } from "react";

import type { Density, ReportProfile } from "@/lib/types";
import Skeleton from "@/vds/primitives/Skeleton";

type BatchModule = "bc" | "d";

type WidgetProps = {
  dto: Record<string, unknown>;
  profile: ReportProfile;
  density: Density;
};

type ModuleLoader = () => Promise<Record<string, React.ComponentType<WidgetProps>>>;

const loaders: Record<BatchModule, ModuleLoader> = {
  bc: () => import("@/components/widgets/batch-bc/BatchBCWidgets") as unknown as Promise<
    Record<string, React.ComponentType<WidgetProps>>
  >,
  d: () => import("@/components/widgets/batch-d/BatchDWidgets") as unknown as Promise<
    Record<string, React.ComponentType<WidgetProps>>
  >,
};

const BC_EXPORTS: Record<string, string> = {
  "fleet-health": "FleetHealthWidget",
  "pipeline-health": "PipelineHealthWidget",
  "deployment-health": "DeploymentHealthWidget",
  "repository-ranking": "RepositoryRankingWidget",
  "portfolio-trend": "PortfolioTrendWidget",
  "benchmark-against-fleet": "BenchmarkAgainstFleetWidget",
  "outcome-peer-benchmark": "OutcomePeerBenchmarkWidget",
  "language-distribution": "LanguageDistributionWidget",
  "dependency-graph": "DependencyGraphWidget",
  ownership: "OwnershipWidget",
  "status-gate": "StatusGateWidget",
  "milestone-progress": "MilestoneProgressWidget",
  "recommendation-card": "RecommendationCardWidget",
  "trend-sparkline": "TrendSparklineWidget",
  "policy-violation": "PolicyViolationWidget",
  "license-compliance": "LicenseComplianceWidget",
  "audit-trail": "AuditTrailWidget",
  "evidence-trail": "EvidenceTrailWidget",
  "vulnerability-trend": "VulnerabilityTrendWidget",
  confidence: "ConfidenceWidget",
};

const D_EXPORTS: Record<string, string> = {
  correlation: "CorrelationWidget",
  "root-cause": "RootCauseWidget",
  "blast-radius": "BlastRadiusWidget",
  prediction: "PredictionWidget",
  evidence: "EvidenceWidget",
  "similar-issue": "SimilarIssueWidget",
  explainability: "ExplainabilityWidget",
  "confidence-breakdown": "ConfidenceBreakdownWidget",
  "source-attribution": "SourceAttributionWidget",
  "recommendation-impact": "RecommendationImpactWidget",
  "kpi-widget": "KPIWidget",
  timeline: "TimelineWidget",
  "release-readiness": "ReleaseReadinessWidget",
  "test-coverage": "TestCoverageWidget",
  "circular-dependency": "CircularDependencyWidget",
  "layer-violation": "LayerViolationWidget",
  "complexity-heatmap": "ComplexityHeatmapWidget",
  "mutation-testing": "MutationTestingWidget",
  duplication: "DuplicationWidget",
  "code-smell": "CodeSmellWidget",
  maintainability: "MaintainabilityWidget",
  reliability: "ReliabilityWidget",
  "bug-density": "BugDensityWidget",
  "lead-time": "LeadTimeWidget",
  "change-failure": "ChangeFailureWidget",
  mttr: "MTTRWidget",
  "workflow-efficiency": "WorkflowEfficiencyWidget",
  "team-health": "TeamHealthWidget",
  "reviewer-load": "ReviewerLoadWidget",
  contributor: "ContributorWidget",
  "bus-factor": "BusFactorWidget",
};

export const LAZY_BATCH_BC_IDS = new Set(Object.keys(BC_EXPORTS));
export const LAZY_BATCH_D_IDS = new Set(Object.keys(D_EXPORTS));

function resolveExport(batch: BatchModule, widgetId: string): string | undefined {
  return batch === "bc" ? BC_EXPORTS[widgetId] : D_EXPORTS[widgetId];
}

function LazyBatchWidgetInner({
  batch,
  widgetId,
  dto,
  profile,
  density,
}: {
  batch: BatchModule;
  widgetId: string;
} & WidgetProps) {
  const [Component, setComponent] = useState<React.ComponentType<WidgetProps> | null>(null);

  useEffect(() => {
    let active = true;
    const exportName = resolveExport(batch, widgetId);
    if (!exportName) {
      return undefined;
    }
    loaders[batch]().then((mod) => {
      if (active) {
        setComponent(() => mod[exportName] ?? null);
      }
    });
    return () => {
      active = false;
    };
  }, [batch, widgetId]);

  if (!Component) {
    return <Skeleton lines={3} />;
  }
  return <Component dto={dto} profile={profile} density={density} />;
}

const LazyBatchWidget = memo(LazyBatchWidgetInner);

export function createLazyBatchWidget(batch: BatchModule, widgetId: string) {
  const Lazy = memo(function LazyWidget(props: WidgetProps) {
    return (
      <Suspense fallback={<Skeleton lines={3} />}>
        <LazyBatchWidget batch={batch} widgetId={widgetId} {...props} />
      </Suspense>
    );
  });
  Lazy.displayName = `Lazy${widgetId}`;
  return Lazy;
}

export function lazyBatchForWidgetId(widgetId: string): BatchModule | null {
  if (LAZY_BATCH_BC_IDS.has(widgetId)) {
    return "bc";
  }
  if (LAZY_BATCH_D_IDS.has(widgetId)) {
    return "d";
  }
  return null;
}
