"use client";

import type { ComponentType } from "react";
import dynamic from "next/dynamic";

import type { ReportProfile, WidgetDTO, Density } from "@/lib/types";
import DecisionQueueWidget from "@/components/widgets/batch-a/DecisionQueueWidget";
import EngineeringBriefWidget from "@/components/widgets/batch-a/EngineeringBriefWidget";
import IndicatorStripWidget from "@/components/widgets/batch-a/IndicatorStripWidget";
import RiskDeltaWidget from "@/components/widgets/batch-a/RiskDeltaWidget";
import { createLazyBatchWidget } from "@/components/widgets/LazyBatchWidget";

type RegistryEntry = ComponentType<{
  dto: Record<string, unknown>;
  profile: ReportProfile;
  density: Density;
}>;

function lazyFaceWidget(loader: () => Promise<{ default: ComponentType<never> }>) {
  return dynamic(loader as () => Promise<{ default: ComponentType<unknown> }>, {
    ssr: false,
    loading: () => null,
  }) as unknown as RegistryEntry;
}

const ArchitectureHealthWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/ArchitectureHealthWidget"));
const AttackSurfaceWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/AttackSurfaceWidget"));
const BenchmarkWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/BenchmarkWidget"));
const ComplianceWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/ComplianceWidget"));
const ExecutiveDecisionsWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/ExecutiveDecisionsWidget"));
const ExecutiveKPIStripWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/ExecutiveKPIStripWidget"));
const ExecutiveRiskPostureWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/ExecutiveRiskPostureWidget"));
const ExecutiveSummaryWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/ExecutiveSummaryWidget"));
const DependencyRiskWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/DependencyRiskWidget"));
const ExploitabilityWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/ExploitabilityWidget"));
const HotspotWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/HotspotWidget"));
const RecommendationListWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/RecommendationListWidget"));
const RiskDistributionWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/RiskDistributionWidget"));
const SecretDetectionWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/SecretDetectionWidget"));
const SecurityBriefWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/SecurityBriefWidget"));
const SecurityReachabilityWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/SecurityReachabilityWidget"));
const TechnicalDebtWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/TechnicalDebtWidget"));
const EngineeringTimelineWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/EngineeringTimelineWidget"));
const TrendChartWidget = lazyFaceWidget(() => import("@/components/widgets/batch-a/TrendChartWidget"));

export const FACE_WIDGET_IDS = [
  "engineering-brief",
  "decision-queue",
  "risk-delta",
  "indicator-strip",
  "recommendation-list",
  "trend-chart",
  "technical-debt",
  "architecture-health",
  "benchmark",
  "hotspot",
  "engineering-timeline",
  "security-brief",
  "security-reachability",
  "risk-distribution",
  "dependency-risk",
  "secret-detection",
  "exploitability",
  "attack-surface",
  "compliance",
  "executive-summary",
  "executive-kpi-strip",
  "executive-risk-posture",
  "executive-decisions",
  "fleet-health",
  "pipeline-health",
  "deployment-health",
  "repository-ranking",
  "portfolio-trend",
  "benchmark-against-fleet",
  "language-distribution",
  "dependency-graph",
  "ownership",
  "status-gate",
  "milestone-progress",
  "recommendation-card",
  "trend-sparkline",
  "policy-violation",
  "license-compliance",
  "audit-trail",
  "evidence-trail",
  "vulnerability-trend",
  "confidence",
  "correlation",
  "root-cause",
  "blast-radius",
  "prediction",
  "evidence",
  "similar-issue",
  "explainability",
  "confidence-breakdown",
  "source-attribution",
  "recommendation-impact",
  "kpi-widget",
  "timeline",
  "release-readiness",
  "test-coverage",
  "circular-dependency",
  "layer-violation",
  "complexity-heatmap",
  "mutation-testing",
  "duplication",
  "code-smell",
  "maintainability",
  "reliability",
  "bug-density",
  "lead-time",
  "change-failure",
  "mttr",
  "workflow-efficiency",
  "team-health",
  "reviewer-load",
  "contributor",
  "bus-factor",
] as const;

/** WIDGETS.md canonical target (65) — excludes Face-only extension slugs. */
export const CANONICAL_WIDGET_COUNT = 65;

export type FaceWidgetId = (typeof FACE_WIDGET_IDS)[number];

/** @deprecated use FACE_WIDGET_IDS */
export const BATCH_A_WIDGET_IDS = FACE_WIDGET_IDS;
export type BatchAWidgetId = FaceWidgetId;

export const ENGINEERING_HERO_WIDGET_IDS: FaceWidgetId[] = [
  "engineering-brief",
  "decision-queue",
  "risk-delta",
  "technical-debt",
  "indicator-strip",
  "recommendation-list",
];

export const SECURITY_HERO_WIDGET_IDS: FaceWidgetId[] = [
  "security-brief",
  "security-reachability",
  "risk-distribution",
];

export const TRENDS_HERO_WIDGET_IDS: FaceWidgetId[] = [
  "trend-chart",
  "trend-sparkline",
  "vulnerability-trend",
];

export const BENCHMARKS_HERO_WIDGET_IDS: FaceWidgetId[] = [
  "benchmark",
  "benchmark-against-fleet",
  "kpi-widget",
];

export const FACE_WIDGET_REGISTRY: Record<FaceWidgetId, RegistryEntry> = {
  "engineering-brief": EngineeringBriefWidget as unknown as RegistryEntry,
  "decision-queue": DecisionQueueWidget as unknown as RegistryEntry,
  "risk-delta": RiskDeltaWidget as unknown as RegistryEntry,
  "indicator-strip": IndicatorStripWidget as unknown as RegistryEntry,
  "recommendation-list": RecommendationListWidget as unknown as RegistryEntry,
  "trend-chart": TrendChartWidget as unknown as RegistryEntry,
  "technical-debt": TechnicalDebtWidget as unknown as RegistryEntry,
  "architecture-health": ArchitectureHealthWidget as unknown as RegistryEntry,
  benchmark: BenchmarkWidget as unknown as RegistryEntry,
  hotspot: HotspotWidget as unknown as RegistryEntry,
  "engineering-timeline": EngineeringTimelineWidget as unknown as RegistryEntry,
  "security-brief": SecurityBriefWidget as unknown as RegistryEntry,
  "security-reachability": SecurityReachabilityWidget as unknown as RegistryEntry,
  "risk-distribution": RiskDistributionWidget as unknown as RegistryEntry,
  "dependency-risk": DependencyRiskWidget as unknown as RegistryEntry,
  "secret-detection": SecretDetectionWidget as unknown as RegistryEntry,
  exploitability: ExploitabilityWidget as unknown as RegistryEntry,
  "attack-surface": AttackSurfaceWidget as unknown as RegistryEntry,
  compliance: ComplianceWidget as unknown as RegistryEntry,
  "executive-summary": ExecutiveSummaryWidget as unknown as RegistryEntry,
  "executive-kpi-strip": ExecutiveKPIStripWidget as unknown as RegistryEntry,
  "executive-risk-posture": ExecutiveRiskPostureWidget as unknown as RegistryEntry,
  "executive-decisions": ExecutiveDecisionsWidget as unknown as RegistryEntry,
  "fleet-health": createLazyBatchWidget("bc", "fleet-health") as unknown as RegistryEntry,
  "pipeline-health": createLazyBatchWidget("bc", "pipeline-health") as unknown as RegistryEntry,
  "deployment-health": createLazyBatchWidget("bc", "deployment-health") as unknown as RegistryEntry,
  "repository-ranking": createLazyBatchWidget("bc", "repository-ranking") as unknown as RegistryEntry,
  "portfolio-trend": createLazyBatchWidget("bc", "portfolio-trend") as unknown as RegistryEntry,
  "benchmark-against-fleet": createLazyBatchWidget("bc", "benchmark-against-fleet") as unknown as RegistryEntry,
  "language-distribution": createLazyBatchWidget("bc", "language-distribution") as unknown as RegistryEntry,
  "dependency-graph": createLazyBatchWidget("bc", "dependency-graph") as unknown as RegistryEntry,
  ownership: createLazyBatchWidget("bc", "ownership") as unknown as RegistryEntry,
  "status-gate": createLazyBatchWidget("bc", "status-gate") as unknown as RegistryEntry,
  "milestone-progress": createLazyBatchWidget("bc", "milestone-progress") as unknown as RegistryEntry,
  "recommendation-card": createLazyBatchWidget("bc", "recommendation-card") as unknown as RegistryEntry,
  "trend-sparkline": createLazyBatchWidget("bc", "trend-sparkline") as unknown as RegistryEntry,
  "policy-violation": createLazyBatchWidget("bc", "policy-violation") as unknown as RegistryEntry,
  "license-compliance": createLazyBatchWidget("bc", "license-compliance") as unknown as RegistryEntry,
  "audit-trail": createLazyBatchWidget("bc", "audit-trail") as unknown as RegistryEntry,
  "evidence-trail": createLazyBatchWidget("bc", "evidence-trail") as unknown as RegistryEntry,
  "vulnerability-trend": createLazyBatchWidget("bc", "vulnerability-trend") as unknown as RegistryEntry,
  confidence: createLazyBatchWidget("bc", "confidence") as unknown as RegistryEntry,
  correlation: createLazyBatchWidget("d", "correlation") as unknown as RegistryEntry,
  "root-cause": createLazyBatchWidget("d", "root-cause") as unknown as RegistryEntry,
  "blast-radius": createLazyBatchWidget("d", "blast-radius") as unknown as RegistryEntry,
  prediction: createLazyBatchWidget("d", "prediction") as unknown as RegistryEntry,
  evidence: createLazyBatchWidget("d", "evidence") as unknown as RegistryEntry,
  "similar-issue": createLazyBatchWidget("d", "similar-issue") as unknown as RegistryEntry,
  explainability: createLazyBatchWidget("d", "explainability") as unknown as RegistryEntry,
  "confidence-breakdown": createLazyBatchWidget("d", "confidence-breakdown") as unknown as RegistryEntry,
  "source-attribution": createLazyBatchWidget("d", "source-attribution") as unknown as RegistryEntry,
  "recommendation-impact": createLazyBatchWidget("d", "recommendation-impact") as unknown as RegistryEntry,
  "kpi-widget": createLazyBatchWidget("d", "kpi-widget") as unknown as RegistryEntry,
  timeline: createLazyBatchWidget("d", "timeline") as unknown as RegistryEntry,
  "release-readiness": createLazyBatchWidget("d", "release-readiness") as unknown as RegistryEntry,
  "test-coverage": createLazyBatchWidget("d", "test-coverage") as unknown as RegistryEntry,
  "circular-dependency": createLazyBatchWidget("d", "circular-dependency") as unknown as RegistryEntry,
  "layer-violation": createLazyBatchWidget("d", "layer-violation") as unknown as RegistryEntry,
  "complexity-heatmap": createLazyBatchWidget("d", "complexity-heatmap") as unknown as RegistryEntry,
  "mutation-testing": createLazyBatchWidget("d", "mutation-testing") as unknown as RegistryEntry,
  duplication: createLazyBatchWidget("d", "duplication") as unknown as RegistryEntry,
  "code-smell": createLazyBatchWidget("d", "code-smell") as unknown as RegistryEntry,
  maintainability: createLazyBatchWidget("d", "maintainability") as unknown as RegistryEntry,
  reliability: createLazyBatchWidget("d", "reliability") as unknown as RegistryEntry,
  "bug-density": createLazyBatchWidget("d", "bug-density") as unknown as RegistryEntry,
  "lead-time": createLazyBatchWidget("d", "lead-time") as unknown as RegistryEntry,
  "change-failure": createLazyBatchWidget("d", "change-failure") as unknown as RegistryEntry,
  mttr: createLazyBatchWidget("d", "mttr") as unknown as RegistryEntry,
  "workflow-efficiency": createLazyBatchWidget("d", "workflow-efficiency") as unknown as RegistryEntry,
  "team-health": createLazyBatchWidget("d", "team-health") as unknown as RegistryEntry,
  "reviewer-load": createLazyBatchWidget("d", "reviewer-load") as unknown as RegistryEntry,
  contributor: createLazyBatchWidget("d", "contributor") as unknown as RegistryEntry,
  "bus-factor": createLazyBatchWidget("d", "bus-factor") as unknown as RegistryEntry,
};

/** @deprecated use FACE_WIDGET_REGISTRY */
export const BATCH_A_WIDGET_REGISTRY = FACE_WIDGET_REGISTRY;

export function resolveFaceWidgetId(widget: WidgetDTO): FaceWidgetId | null {
  const id = String(widget.widget_id ?? widget.id ?? widget.type ?? "");
  if ((FACE_WIDGET_IDS as readonly string[]).includes(id)) {
    return id as FaceWidgetId;
  }
  return null;
}

/** @deprecated use resolveFaceWidgetId */
export function resolveBatchAWidgetId(widget: WidgetDTO): FaceWidgetId | null {
  return resolveFaceWidgetId(widget);
}
