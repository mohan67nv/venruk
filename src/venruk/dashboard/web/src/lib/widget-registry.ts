"use client";

import type { ComponentType } from "react";

import type { ReportProfile, WidgetDTO, Density } from "@/lib/types";
import ArchitectureHealthWidget from "@/components/widgets/batch-a/ArchitectureHealthWidget";
import AttackSurfaceWidget from "@/components/widgets/batch-a/AttackSurfaceWidget";
import BenchmarkWidget from "@/components/widgets/batch-a/BenchmarkWidget";
import ComplianceWidget from "@/components/widgets/batch-a/ComplianceWidget";
import DecisionQueueWidget from "@/components/widgets/batch-a/DecisionQueueWidget";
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

export const BATCH_A_WIDGET_IDS = [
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
] as const;

export type BatchAWidgetId = (typeof BATCH_A_WIDGET_IDS)[number];

export const ENGINEERING_HERO_WIDGET_IDS: BatchAWidgetId[] = [
  "engineering-brief",
  "decision-queue",
  "risk-delta",
  "indicator-strip",
];

type RegistryEntry = ComponentType<{
  dto: Record<string, unknown>;
  profile: ReportProfile;
  density: Density;
}>;

export const BATCH_A_WIDGET_REGISTRY: Record<BatchAWidgetId, RegistryEntry> = {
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
};

export function resolveBatchAWidgetId(widget: WidgetDTO): BatchAWidgetId | null {
  const id = String(widget.widget_id ?? widget.id ?? widget.type ?? "");
  if ((BATCH_A_WIDGET_IDS as readonly string[]).includes(id)) {
    return id as BatchAWidgetId;
  }
  return null;
}
