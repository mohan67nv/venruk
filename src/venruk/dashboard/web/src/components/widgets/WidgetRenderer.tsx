"use client";

import React, { memo } from "react";

import type { Density, ReportProfile, WidgetDTO } from "@/lib/types";
import { BATCH_A_WIDGET_REGISTRY, resolveBatchAWidgetId } from "@/lib/widget-registry";
import KpiWidget from "@/components/widgets/KpiWidget";
import SummaryWidget from "@/components/widgets/SummaryWidget";
import TrendWidget from "@/components/widgets/TrendWidget";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

interface WidgetRendererProps {
  widget: WidgetDTO;
  profile: ReportProfile;
  density: Density;
}

function WidgetRenderer({ widget, profile, density }: WidgetRendererProps) {
  const batchId = resolveBatchAWidgetId(widget);
  if (batchId) {
    const Component = BATCH_A_WIDGET_REGISTRY[batchId];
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

  return (
    <WidgetFrame title={id.replace(/_/g, " ")}>
      <SummaryWidget
        title={id.replace(/_/g, " ")}
        body={
          <pre style={{ whiteSpace: "pre-wrap", fontSize: "0.75rem" }}>
            {JSON.stringify({ ...widget, profile, density }, null, 2)}
          </pre>
        }
      />
    </WidgetFrame>
  );
}

export default memo(WidgetRenderer);
