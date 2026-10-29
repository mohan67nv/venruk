"use client";

import React, { memo } from "react";

import type { Density, ReportProfile, WidgetDTO } from "@/lib/types";
import { FACE_WIDGET_REGISTRY, resolveFaceWidgetId } from "@/lib/widget-registry";
import { isWidgetAllowedForTier } from "@/lib/widget-permissions";
import KpiWidget from "@/components/widgets/KpiWidget";
import SummaryWidget from "@/components/widgets/SummaryWidget";
import TrendWidget from "@/components/widgets/TrendWidget";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

interface WidgetRendererProps {
  widget: WidgetDTO;
  profile: ReportProfile;
  density: Density;
}

function humanizeId(id: string): string {
  return id.replace(/_/g, " ").replace(/-/g, " ");
}

function StructuredFallbackWidget({ widget }: { widget: WidgetDTO }) {
  const id = String(widget.id ?? widget.widget_id ?? widget.type ?? "widget");
  const title = humanizeId(id);
  const count =
    widget.count ??
    widget.total ??
    widget.total_repositories ??
    widget.finding_count ??
    widget.value;
  const grade = widget.grade;
  const status = widget.status ?? widget.classification ?? widget.health_status;

  return (
    <WidgetFrame title={title}>
      {count !== undefined && count !== null ? (
        <div className="text-2xl font-bold">{String(count)}</div>
      ) : null}
      {grade ? <div className="text-sm text-muted">Grade {String(grade)}</div> : null}
      {status ? <div className="text-sm" style={{ marginTop: "0.5rem" }}>{String(status)}</div> : null}
      {!count && !grade && !status ? (
        <div className="text-sm text-muted">
          Widget data available — Batch B/C React component coming in S7/S8.
        </div>
      ) : null}
    </WidgetFrame>
  );
}

function WidgetRenderer({ widget, profile, density }: WidgetRendererProps) {
  const batchId = resolveFaceWidgetId(widget);
  if (batchId && !isWidgetAllowedForTier(batchId)) {
    return null;
  }
  if (batchId) {
    const Component = FACE_WIDGET_REGISTRY[batchId];
    return (
      <Component
        dto={widget as Record<string, unknown>}
        profile={profile}
        density={density}
      />
    );
  }

  const type = String(widget.widget_type ?? widget.type ?? "summary");
  const id = String(widget.id ?? widget.type ?? type);

  if (type === "kpi" || id.includes("score") || id.includes("kpi")) {
    return (
      <WidgetFrame title={id.replace(/_/g, " ")}>
        <KpiWidget
          label={id.replace(/_/g, " ")}
          value={String(widget.score ?? widget.status ?? widget.value ?? widget.count ?? "—")}
          hint={widget.grade ? `Grade ${String(widget.grade)}` : undefined}
        />
      </WidgetFrame>
    );
  }

  if (type === "trend") {
    const points = Array.isArray(widget.points)
      ? (widget.points as Array<{ at: string; value: string | number }>)
      : [];
    return (
      <WidgetFrame title={id.replace(/_/g, " ")}>
        <TrendWidget label={id.replace(/_/g, " ")} points={points} />
      </WidgetFrame>
    );
  }

  if (type === "risk") {
    return (
      <WidgetFrame title="Risk">
        <SummaryWidget
          title="Risk"
          body={String(widget.classification ?? widget.status ?? "Unknown")}
        />
      </WidgetFrame>
    );
  }

  if (type === "chart") {
    return (
      <WidgetFrame title={id.replace(/_/g, " ")}>
        <div className="text-sm text-muted">Chart placeholder — {id}</div>
      </WidgetFrame>
    );
  }

  if (type === "table" || type === "portfolio" || type === "policy_results") {
    return <StructuredFallbackWidget widget={widget} />;
  }

  return <StructuredFallbackWidget widget={widget} />;
}

export default memo(WidgetRenderer);
