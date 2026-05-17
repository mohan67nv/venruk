"use client";

import React from "react";

import WidgetRenderer from "@/components/widgets/WidgetRenderer";
import EngineeringHeroLayout, {
  splitEngineeringWidgets,
} from "@/components/widgets/batch-a/EngineeringHeroLayout";
import ExecutiveHeroLayout from "@/components/widgets/batch-a/ExecutiveHeroLayout";
import SecurityHeroLayout, {
  splitSecurityWidgets,
} from "@/components/widgets/batch-a/SecurityHeroLayout";
import { useWorkspaceView } from "@/lib/hooks/useWorkspaceQueries";
import type { Density, ReportProfile, ViewKind, WidgetDTO } from "@/lib/types";
import EmptyState from "@/vds/primitives/EmptyState";
import ErrorState from "@/vds/primitives/ErrorState";
import Skeleton from "@/vds/primitives/Skeleton";

interface DashboardShellProps {
  viewKind: ViewKind;
  profile: ReportProfile;
  density: Density;
}

function WidgetCell({
  widget,
  profile,
  density,
  index,
}: {
  widget: WidgetDTO;
  profile: ReportProfile;
  density: Density;
  index: number;
}) {
  return (
    <div className="dashboard-widget-cell">
      <WidgetRenderer
        key={`${String(widget.id ?? widget.type)}-${index}`}
        widget={widget}
        profile={profile}
        density={density}
      />
    </div>
  );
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
  const isSecurity = viewKind === "security";
  const isExecutive = viewKind === "executive";

  const { heroWidgets, bodyWidgets } = isEngineering
    ? splitEngineeringWidgets(view)
    : isSecurity
      ? splitSecurityWidgets(view)
      : { heroWidgets: [], bodyWidgets: view.widgets };

  const gridWidgets = isEngineering || isSecurity ? bodyWidgets : isExecutive ? [] : view.widgets;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem", width: "100%", minWidth: 0 }}>
      <h2 className="text-xl font-semibold">{view.title}</h2>
      {isEngineering ? (
        <EngineeringHeroLayout widgets={heroWidgets} profile={profile} density={density} />
      ) : null}
      {isSecurity ? (
        <SecurityHeroLayout widgets={heroWidgets} profile={profile} density={density} />
      ) : null}
      {isExecutive ? (
        <ExecutiveHeroLayout widgets={view.widgets} profile={profile} density={density} />
      ) : null}
      {gridWidgets.length > 0 ? (
        <div className="dashboard-widget-grid">
          {gridWidgets.map((widget, index) => (
            <WidgetCell
              key={`${widget.id ?? widget.type}-${index}`}
              widget={widget}
              profile={profile}
              density={density}
              index={index}
            />
          ))}
        </div>
      ) : null}
    </div>
  );
}
