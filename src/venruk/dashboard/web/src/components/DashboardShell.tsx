"use client";

import React from "react";

import VirtualizedWidgetGrid from "@/components/VirtualizedWidgetGrid";
import PlatformOpsPanel from "@/components/platform/PlatformOpsPanel";
import EngineeringHeroLayout, {
  splitEngineeringWidgets,
} from "@/components/widgets/batch-a/EngineeringHeroLayout";
import ExecutiveHeroLayout from "@/components/widgets/batch-a/ExecutiveHeroLayout";
import TrendsHeroLayout, { splitTrendsWidgets } from "@/components/widgets/batch-a/TrendsHeroLayout";
import BenchmarksHeroLayout, {
  splitBenchmarksWidgets,
} from "@/components/widgets/batch-a/BenchmarksHeroLayout";
import SecurityHeroLayout, {
  splitSecurityWidgets,
} from "@/components/widgets/batch-a/SecurityHeroLayout";
import OrganizationPortfolioLayout, {
  splitFleetWidgets,
} from "@/components/organization/OrganizationPortfolioLayout";
import { useWorkspaceView } from "@/lib/hooks/useWorkspaceQueries";
import type { Density, ReportProfile, ViewKind } from "@/lib/types";
import { filterWidgetsByTier } from "@/lib/widget-permissions";
import EmptyState from "@/vds/primitives/EmptyState";
import ErrorState from "@/vds/primitives/ErrorState";
import Skeleton from "@/vds/primitives/Skeleton";

interface DashboardShellProps {
  viewKind: ViewKind;
  profile: ReportProfile;
  density: Density;
}

export default function DashboardShell({ viewKind, profile, density }: DashboardShellProps) {
  const { data: view, isLoading, isError, error, refetch } = useWorkspaceView(viewKind, density);

  if (isLoading) {
    return (
      <div style={{ display: "grid", gap: "1rem" }}>
        <Skeleton lines={2} />
        <div className="dashboard-widget-grid">
          <Skeleton lines={4} />
          <Skeleton lines={4} />
          <Skeleton lines={4} />
        </div>
      </div>
    );
  }

  if (isError) {
    return (
      <ErrorState
        title="Projection failed"
        message={error instanceof Error ? error.message : "Unable to load workspace view"}
        onRetry={() => void refetch()}
      />
    );
  }

  if (!view) {
    return (
      <EmptyState
        title="No projection available"
        description="Run venruk scan to populate this workspace mode."
      />
    );
  }

  if (viewKind === "fleet" && view.widgets.length === 0) {
    return (
      <EmptyState
        title="Fleet mode requires organisation scope"
        description='Run `venruk fleet init` to connect your organisation. Single-repo installs show this message instead of empty tables.'
      />
    );
  }

  const isEngineering = viewKind === "engineering";
  const isPlatform = viewKind === "platform";
  const isSecurity = viewKind === "security";
  const isExecutive = viewKind === "executive";
  const isTrends = viewKind === "trends";
  const isBenchmarks = viewKind === "benchmarks";

  const permittedWidgets = filterWidgetsByTier(view.widgets);
  const permittedView = { ...view, widgets: permittedWidgets };

  const isFleet = viewKind === "fleet";

  const { heroWidgets, bodyWidgets } = isEngineering
    ? splitEngineeringWidgets(permittedView)
    : isSecurity
      ? splitSecurityWidgets(permittedView)
      : isTrends
        ? splitTrendsWidgets(permittedView)
        : isBenchmarks
          ? splitBenchmarksWidgets(permittedView)
          : isFleet
            ? splitFleetWidgets(permittedView)
            : { heroWidgets: [], bodyWidgets: permittedWidgets };

  const gridWidgets =
    isEngineering || isSecurity || isTrends || isBenchmarks || isFleet
      ? bodyWidgets
      : isExecutive
        ? []
        : permittedWidgets;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem", width: "100%", minWidth: 0 }}>
      {isPlatform ? <PlatformOpsPanel /> : null}
      {isEngineering ? (
        <EngineeringHeroLayout widgets={heroWidgets} profile={profile} density={density} />
      ) : null}
      {isSecurity ? (
        <SecurityHeroLayout widgets={heroWidgets} profile={profile} density={density} />
      ) : null}
      {isExecutive ? (
        <ExecutiveHeroLayout widgets={permittedWidgets} profile={profile} density={density} />
      ) : null}
      {isTrends ? (
        <TrendsHeroLayout widgets={heroWidgets} profile={profile} density={density} />
      ) : null}
      {isBenchmarks ? (
        <BenchmarksHeroLayout widgets={heroWidgets} profile={profile} density={density} />
      ) : null}
      {isFleet ? (
        <OrganizationPortfolioLayout widgets={heroWidgets} profile={profile} density={density} />
      ) : null}
      {gridWidgets.length > 0 ? (
        <VirtualizedWidgetGrid widgets={gridWidgets} profile={profile} density={density} />
      ) : null}
    </div>
  );
}
