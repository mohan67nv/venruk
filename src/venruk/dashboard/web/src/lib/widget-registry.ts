"use client";

import type { ComponentType } from "react";

import type { ReportProfile, WidgetDTO, Density } from "@/lib/types";
import ArchitectureHealthWidget from "@/components/widgets/batch-a/ArchitectureHealthWidget";
import AttackSurfaceWidget from "@/components/widgets/batch-a/AttackSurfaceWidget";
import BenchmarkWidget from "@/components/widgets/batch-a/BenchmarkWidget";
import ComplianceWidget from "@/components/widgets/batch-a/ComplianceWidget";
import DecisionQueueWidget from "@/components/widgets/batch-a/DecisionQueueWidget";
import ExecutiveDecisionsWidget from "@/components/widgets/batch-a/ExecutiveDecisionsWidget";
import ExecutiveKPIStripWidget from "@/components/widgets/batch-a/ExecutiveKPIStripWidget";
import ExecutiveRiskPostureWidget from "@/components/widgets/batch-a/ExecutiveRiskPostureWidget";
import ExecutiveSummaryWidget from "@/components/widgets/batch-a/ExecutiveSummaryWidget";
import DependencyRiskWidget from "@/components/widgets/batch-a/DependencyRiskWidget";
import EngineeringBriefWidget from "@/components/widgets/batch-a/EngineeringBriefWidget";
import ExploitabilityWidget from "@/components/widgets/batch-a/ExploitabilityWidget";
import HotspotWidget from "@/components/widgets/batch-a/HotspotWidget";
import IndicatorStripWidget from "@/components/widgets/batch-a/IndicatorStripWidget";
import RecommendationListWidget from "@/components/widgets/batch-a/RecommendationListWidget";
import RiskDeltaWidget from "@/components/widgets/batch-a/RiskDeltaWidget";
import RiskDistributionWidget from "@/components/widgets/batch-a/RiskDistributionWidget";
import SecretDetectionWidget from "@/components/widgets/batch-a/SecretDetectionWidget";
import SecurityBriefWidget from "@/components/widgets/batch-a/SecurityBriefWidget";
import SecurityReachabilityWidget from "@/components/widgets/batch-a/SecurityReachabilityWidget";
import TechnicalDebtWidget from "@/components/widgets/batch-a/TechnicalDebtWidget";
import TrendChartWidget from "@/components/widgets/batch-a/TrendChartWidget";
import {
  AuditTrailWidget,
  BenchmarkAgainstFleetWidget,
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
} from "@/components/widgets/batch-bc/BatchBCWidgets";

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
] as const;

export type FaceWidgetId = (typeof FACE_WIDGET_IDS)[number];

/** @deprecated use FACE_WIDGET_IDS */
export const BATCH_A_WIDGET_IDS = FACE_WIDGET_IDS;
export type BatchAWidgetId = FaceWidgetId;

export const ENGINEERING_HERO_WIDGET_IDS: FaceWidgetId[] = [
  "engineering-brief",
  "decision-queue",
  "risk-delta",
  "indicator-strip",
];

export const SECURITY_HERO_WIDGET_IDS: FaceWidgetId[] = [
  "security-brief",
  "security-reachability",
  "risk-distribution",
];

type RegistryEntry = ComponentType<{
  dto: Record<string, unknown>;
  profile: ReportProfile;
  density: Density;
}>;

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
  "fleet-health": FleetHealthWidget as unknown as RegistryEntry,
  "pipeline-health": PipelineHealthWidget as unknown as RegistryEntry,
  "deployment-health": DeploymentHealthWidget as unknown as RegistryEntry,
  "repository-ranking": RepositoryRankingWidget as unknown as RegistryEntry,
  "portfolio-trend": PortfolioTrendWidget as unknown as RegistryEntry,
  "benchmark-against-fleet": BenchmarkAgainstFleetWidget as unknown as RegistryEntry,
  "language-distribution": LanguageDistributionWidget as unknown as RegistryEntry,
  "dependency-graph": DependencyGraphWidget as unknown as RegistryEntry,
  ownership: OwnershipWidget as unknown as RegistryEntry,
  "status-gate": StatusGateWidget as unknown as RegistryEntry,
  "milestone-progress": MilestoneProgressWidget as unknown as RegistryEntry,
  "recommendation-card": RecommendationCardWidget as unknown as RegistryEntry,
  "trend-sparkline": TrendSparklineWidget as unknown as RegistryEntry,
  "policy-violation": PolicyViolationWidget as unknown as RegistryEntry,
  "license-compliance": LicenseComplianceWidget as unknown as RegistryEntry,
  "audit-trail": AuditTrailWidget as unknown as RegistryEntry,
  "evidence-trail": EvidenceTrailWidget as unknown as RegistryEntry,
  "vulnerability-trend": VulnerabilityTrendWidget as unknown as RegistryEntry,
  confidence: ConfidenceWidget as unknown as RegistryEntry,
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
