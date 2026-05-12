"use client";

import React from "react";

import WidgetRenderer from "@/components/widgets/WidgetRenderer";
import { useWorkspaceView } from "@/lib/hooks/useWorkspaceQueries";
import type { Density, ReportProfile, ViewKind } from "@/lib/types";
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
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
            gap: "1rem",
          }}
        >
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

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem", width: "100%" }}>
      <h2 className="text-xl font-semibold">{view.title}</h2>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
          gap: "1rem",
        }}
      >
        {view.widgets.map((widget, index) => (
          <WidgetRenderer
            key={`${widget.id ?? widget.type}-${index}`}
            widget={widget}
            profile={profile}
            density={density}
          />
        ))}
      </div>
    </div>
  );
}
